import os, re, uuid, requests as req
try:
    from dotenv import load_dotenv
    load_dotenv()   # 로컬: backend/.env 에서 DATABASE_URL 등 읽어옴 (Render는 환경변수 사용)
except ImportError:
    pass

from flask import Flask, jsonify, request, g
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
import secrets
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, date, timedelta
import psycopg2
from psycopg2 import pool as _pg_pool
from psycopg2.extras import RealDictCursor
import threading, time
from contextlib import contextmanager

app = Flask(__name__)
CORS(app)

# ── DB 연결 ───────────────────────────────────────────────
DATABASE_URL = os.environ.get('DATABASE_URL', '')

# ── DB 연결: 매번 새로 맺으면 (멀리 있는 Supabase라) 요청마다 몇 초씩 걸려서, 맺어 둔 연결을 다시 씀 ──
_pool = None
_pool_lock = threading.Lock()

def _get_pool():
    global _pool
    if _pool is None:
        with _pool_lock:
            if _pool is None:
                _pool = _pg_pool.ThreadedConnectionPool(
                    1, 8, DATABASE_URL, cursor_factory=RealDictCursor, connect_timeout=10,
                    keepalives=1, keepalives_idle=30, keepalives_interval=10, keepalives_count=3)
    return _pool

_last_used = {}

def _alive(conn):
    if conn.closed:
        return False
    # 최근에 쓴 연결은 확인 없이 바로 사용 (확인도 왕복 시간이 들어서)
    if time.time() - _last_used.get(id(conn), 0) < 30:
        return True
    try:
        with conn.cursor() as c:
            c.execute('SELECT 1')
        conn.rollback()
        return True
    except Exception:
        return False

@contextmanager
def get_conn():
    """with get_conn() as conn: — 끝나면 commit(오류면 rollback) 후 연결을 풀에 돌려줌"""
    p = _get_pool()
    conn = p.getconn()
    if not _alive(conn):                # 오래 쉬어서 끊긴 연결이면 새로
        p.putconn(conn, close=True)
        conn = p.getconn()
    broken = False
    try:
        yield conn
        conn.commit()
    except Exception:
        try: conn.rollback()
        except Exception: broken = True
        raise
    finally:
        _last_used[id(conn)] = time.time()
        p.putconn(conn, close=broken or bool(conn.closed))

def init_db():
    """앱 시작 시 테이블 없으면 자동 생성"""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id          TEXT PRIMARY KEY,
                    name        TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    pm          TEXT DEFAULT '',
                    end_date    TEXT DEFAULT '',
                    created_at  TEXT DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS tasks (
                    id          TEXT PRIMARY KEY,
                    project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    grp         TEXT DEFAULT '',
                    task        TEXT NOT NULL,
                    assignee    TEXT DEFAULT '',
                    start_date  TEXT DEFAULT '',
                    end_date    TEXT DEFAULT '',
                    progress    INTEGER DEFAULT 0,
                    note        TEXT DEFAULT '',
                    jira        TEXT DEFAULT '',
                    wbs_code    TEXT DEFAULT '',
                    partname    TEXT DEFAULT '',
                    priority    TEXT DEFAULT '',
                    status_label TEXT DEFAULT '',
                    created_at  TEXT DEFAULT ''
                );
                ALTER TABLE tasks ADD COLUMN IF NOT EXISTS wbs_code TEXT DEFAULT '';
                ALTER TABLE tasks ADD COLUMN IF NOT EXISTS partname TEXT DEFAULT '';
                ALTER TABLE tasks ADD COLUMN IF NOT EXISTS priority TEXT DEFAULT '';
                ALTER TABLE tasks ADD COLUMN IF NOT EXISTS status_label TEXT DEFAULT '';
                ALTER TABLE tasks ADD COLUMN IF NOT EXISTS created_by TEXT DEFAULT '';
                ALTER TABLE tasks ADD COLUMN IF NOT EXISTS color TEXT DEFAULT '';
                ALTER TABLE projects ADD COLUMN IF NOT EXISTS created_by TEXT DEFAULT '';

                CREATE TABLE IF NOT EXISTS webhook (
                    id      SERIAL PRIMARY KEY,
                    type    TEXT DEFAULT '',
                    token   TEXT DEFAULT '',
                    chat    TEXT DEFAULT '',
                    url     TEXT DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS logs (
                    id         SERIAL PRIMARY KEY,
                    log_type   TEXT DEFAULT '',
                    title      TEXT DEFAULT '',
                    detail     TEXT DEFAULT '',
                    created_at TEXT DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS task_snapshots (
                    id          SERIAL PRIMARY KEY,
                    project_id  TEXT NOT NULL,
                    snapshot    TEXT NOT NULL,
                    label       TEXT DEFAULT '',
                    created_at  TEXT DEFAULT ''
                );

                -- 공유 캘린더 (팀/목적별)
                CREATE TABLE IF NOT EXISTS calendars (
                    id          TEXT PRIMARY KEY,
                    name        TEXT NOT NULL,
                    color       TEXT DEFAULT '#3182f6',
                    kind        TEXT DEFAULT 'shared',   -- basic | shared
                    created_at  TEXT DEFAULT ''
                );

                -- 일정
                CREATE TABLE IF NOT EXISTS events (
                    id          TEXT PRIMARY KEY,
                    calendar_id TEXT REFERENCES calendars(id) ON DELETE CASCADE,
                    title       TEXT NOT NULL,
                    start_date  TEXT NOT NULL,
                    end_date    TEXT NOT NULL,
                    all_day     BOOLEAN DEFAULT TRUE,
                    start_time  TEXT DEFAULT '',
                    end_time    TEXT DEFAULT '',
                    location    TEXT DEFAULT '',
                    attendees   TEXT DEFAULT '',
                    memo        TEXT DEFAULT '',
                    status      TEXT DEFAULT 'busy',     -- busy | free
                    visibility  TEXT DEFAULT 'public',   -- public | private
                    created_at  TEXT DEFAULT ''
                );
                ALTER TABLE events ADD COLUMN IF NOT EXISTS created_by TEXT DEFAULT '';
                ALTER TABLE events ADD COLUMN IF NOT EXISTS created_by_name TEXT DEFAULT '';

                -- 로그인 사용자 (이름 = WBS 담당자 이름)
                CREATE TABLE IF NOT EXISTS users (
                    id            TEXT PRIMARY KEY,
                    login_id      TEXT UNIQUE NOT NULL,
                    name          TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role          TEXT DEFAULT 'member',   -- admin | pm | member
                    created_at    TEXT DEFAULT ''
                );

                ALTER TABLE users ADD COLUMN IF NOT EXISTS team_id TEXT DEFAULT '';

                -- 팀 (이름은 관리자가 나중에 바꿈)
                CREATE TABLE IF NOT EXISTS teams (
                    id         TEXT PRIMARY KEY,
                    name       TEXT UNIQUE NOT NULL,
                    sort       INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT ''
                );

                -- 앱 설정 (로그인 토큰 서명 키 등)
                CREATE TABLE IF NOT EXISTS app_config (
                    key   TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
            """)
            # 기본 팀 시드 (최초 1회)
            cur.execute("SELECT COUNT(*) AS n FROM teams")
            if cur.fetchone()['n'] == 0:
                now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                for i, name in enumerate(['팀1', '팀2', '팀3']):
                    cur.execute("INSERT INTO teams (id,name,sort,created_at) VALUES (%s,%s,%s,%s)",
                                (f'team-{i+1}', name, i, now))
            # 기본 캘린더 시드 (최초 1회)
            cur.execute("SELECT COUNT(*) AS n FROM calendars")
            if cur.fetchone()['n'] == 0:
                now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                for cid, name, color, kind in [
                    ('cal-basic',  '[기본] 팀 일정',                '#3182f6', 'basic'),
                    ('cal-leave',  '[공유] 휴가/교육/출장',          '#f04452', 'shared'),
                    ('cal-meet',   '[공유] 회의/미팅',               '#00c73c', 'shared'),
                ]:
                    cur.execute(
                        "INSERT INTO calendars (id,name,color,kind,created_at) VALUES (%s,%s,%s,%s,%s)",
                        (cid, name, color, kind, now)
                    )
        conn.commit()

# ── helpers ──────────────────────────────────────────────
def row_to_project(row):
    return {
        'id': row['id'], 'name': row['name'],
        'description': row['description'], 'pm': row['pm'],
        'endDate': row['end_date'], 'createdAt': row['created_at'],
        'createdBy': row.get('created_by') or '',
    }

def row_to_task(row):
    return {
        'id': row['id'], 'group': row['grp'],
        'task': row['task'], 'assignee': row['assignee'],
        'startDate': row['start_date'], 'endDate': row['end_date'],
        'progress': row['progress'], 'note': row['note'],
        'jira': row['jira'],
        'wbsCode':     row.get('wbs_code', '')     if hasattr(row, 'get') else (row['wbs_code']     if 'wbs_code'     in row.keys() else ''),
        'partname':    row.get('partname', '')     if hasattr(row, 'get') else (row['partname']    if 'partname'    in row.keys() else ''),
        'priority':    row.get('priority', '')     if hasattr(row, 'get') else (row['priority']    if 'priority'    in row.keys() else ''),
        'statusLabel': row.get('status_label', '') if hasattr(row, 'get') else (row['status_label'] if 'status_label' in row.keys() else ''),
        'createdBy':   row.get('created_by', '') or '',
        'color':       row.get('color', '') or '',
        'projectId':   row.get('project_id', '') or '',
    }

def diff_days(end_str):
    try:
        return (datetime.strptime(end_str, '%Y-%m-%d').date() - date.today()).days
    except:
        return None

def get_status(task):
    p = task.get('progress', 0) or 0
    d = diff_days(task.get('endDate', ''))
    if p >= 100:   return 'done'
    if d is None:  return 'pending'
    if d < 0:      return 'overdue'
    if d <= 7:     return 'risk'
    if p > 0:      return 'progress'
    return 'pending'

def calc_stats(project_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM tasks WHERE project_id=%s", (project_id,))
            rows = cur.fetchall()
    tasks = [row_to_task(r) for r in rows]
    total = len(tasks)
    if total == 0:
        return {'total': 0, 'progress': 0, 'status': 'pending'}
    statuses = [get_status(t) for t in tasks]
    prog = round(sum(t['progress'] or 0 for t in tasks) / total)
    if 'overdue' in statuses: status = 'overdue'
    elif 'risk'  in statuses: status = 'risk'
    elif all(s == 'done' for s in statuses): status = 'done'
    elif any(s in ('done','progress') for s in statuses): status = 'progress'
    else: status = 'pending'
    return {'total': total, 'progress': prog, 'status': status}

def add_log(log_type, title, detail):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO logs (log_type,title,detail,created_at) VALUES (%s,%s,%s,%s)",
                (log_type, title, detail, datetime.now().strftime('%Y-%m-%d %H:%M'))
            )
            cur.execute("DELETE FROM logs WHERE id NOT IN (SELECT id FROM logs ORDER BY id DESC LIMIT 50)")
        conn.commit()

def build_message(task, project_name, trigger):
    emoji = {'done':'✅','progress':'🔵','risk':'⚠️','overdue':'🚨','pending':'⏳'}
    s = get_status(task)
    return (f"{emoji.get(s,'📋')} *[WBS 알림]* {trigger}\n\n"
            f"📁 프로젝트: {project_name}\n"
            f"📌 태스크: {task.get('task','')}\n"
            f"👤 담당자: {task.get('assignee','미지정')}\n"
            f"📂 그룹: {task.get('group','')}\n"
            f"📅 마감일: {task.get('endDate','')}\n"
            f"📊 진행률: {task.get('progress',0)}%")

def get_webhook_data():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM webhook ORDER BY id DESC LIMIT 1")
            row = cur.fetchone()
    return dict(row) if row else {}

def send_webhook(text):
    wh = get_webhook_data()
    if not wh.get('type'): return False, '웹훅 설정 없음'
    try:
        if wh['type'] == 'telegram':
            token, chat = wh.get('token',''), wh.get('chat','')
            if not token or not chat: return False, 'Token/Chat ID 없음'
            r = req.post(f"https://api.telegram.org/bot{token}/sendMessage",
                         json={'chat_id':chat,'text':text,'parse_mode':'Markdown'}, timeout=10)
        else:
            url = wh.get('url','')
            if not url: return False, 'Webhook URL 없음'
            r = req.post(url, json={'text':text}, timeout=10)
        return r.ok, r.text
    except Exception as e:
        return False, str(e)

# ── scheduler ─────────────────────────────────────────────
def daily_check():
    wh = get_webhook_data()
    if not wh.get('type'): return
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM projects")
            projects = cur.fetchall()
    for proj in projects:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM tasks WHERE project_id=%s", (proj['id'],))
                rows = cur.fetchall()
        for row in rows:
            t = row_to_task(row)
            if (t['progress'] or 0) >= 100: continue
            d = diff_days(t['endDate'])
            if d is None: continue
            if d == 7:
                ok, _ = send_webhook(build_message(t, proj['name'], 'D-7 마감 7일 전'))
                add_log('warning' if ok else 'error', f"D-7: {t['task']}", proj['name'])
            elif d == 1:
                ok, _ = send_webhook(build_message(t, proj['name'], '⚡ D-1 내일 마감'))
                add_log('warning' if ok else 'error', f"D-1: {t['task']}", proj['name'])
            elif d < 0:
                ok, _ = send_webhook(build_message(t, proj['name'], f'🚨 {abs(d)}일 초과'))
                add_log('error', f"지연: {t['task']}", f"{proj['name']} · {abs(d)}일 초과")

scheduler = BackgroundScheduler()
scheduler.add_job(daily_check, 'cron', hour=9, minute=0)
scheduler.start()

# ── projects ──────────────────────────────────────────────

# ── 로그인 / 권한 ─────────────────────────────────────────
ROLES = ('admin', 'pm', 'member')
ROLE_LABEL = {'admin': '관리자', 'pm': 'PM', 'member': '팀원'}
TOKEN_DAYS = 30
_serializer = None

def get_serializer():
    """토큰 서명 키: 환경변수 SECRET_KEY, 없으면 DB에 한 번 만들어 저장 (재시작해도 로그인 유지)"""
    global _serializer
    if _serializer: return _serializer
    key = os.environ.get('SECRET_KEY', '')
    if not key:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT value FROM app_config WHERE key='secret_key'")
                row = cur.fetchone()
                if row:
                    key = row['value']
                else:
                    key = secrets.token_hex(32)
                    cur.execute("INSERT INTO app_config (key,value) VALUES ('secret_key',%s) ON CONFLICT (key) DO NOTHING", (key,))
                    conn.commit()
                    cur.execute("SELECT value FROM app_config WHERE key='secret_key'")
                    key = cur.fetchone()['value']
    _serializer = URLSafeTimedSerializer(key, salt='wbs-login')
    return _serializer

def split_people(s):
    return [x.strip() for x in re.split(r'[,，/;·&\n]+', s or '') if x.strip()]

def row_to_user(r):
    return {'id': r['id'], 'loginId': r['login_id'], 'name': r['name'],
            'role': r['role'], 'roleLabel': ROLE_LABEL.get(r['role'], '팀원'), 'createdAt': r['created_at'],
            'teamId': r.get('team_id') or ''}

def _team_exists(cur, tid):
    if not tid: return True   # 팀 없음 허용
    cur.execute("SELECT 1 FROM teams WHERE id=%s", (tid,))
    return bool(cur.fetchone())

def is_editor(u=None):
    u = u or getattr(g, 'user', None)
    return bool(u) and u['role'] in ('admin', 'pm')

def forbidden(msg='관리자 또는 PM만 할 수 있어요'):
    return jsonify({'error': msg}), 403

PUBLIC_PATHS = {'/api/health', '/api/auth/login', '/api/auth/signup', '/api/teams'}

def _editor_only(path, method):
    """관리자/PM만 가능한 요청: 캘린더 삭제뿐. 나머지 삭제는 각 라우트에서 '등록한 사람인지' 확인"""
    return method == 'DELETE' and path.startswith('/api/calendars')

@app.before_request
def require_login():
    if request.method == 'OPTIONS' or not request.path.startswith('/api/'): return
    if request.path in PUBLIC_PATHS and (request.path != '/api/teams' or request.method == 'GET'): return
    auth = request.headers.get('Authorization', '')
    token = auth[7:] if auth.startswith('Bearer ') else ''
    if not token:
        return jsonify({'error': '로그인이 필요합니다', 'code': 'auth'}), 401
    try:
        uid = get_serializer().loads(token, max_age=TOKEN_DAYS * 86400)
    except SignatureExpired:
        return jsonify({'error': '로그인이 만료되었습니다. 다시 로그인해 주세요', 'code': 'auth'}), 401
    except BadSignature:
        return jsonify({'error': '로그인 정보가 올바르지 않습니다', 'code': 'auth'}), 401
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id=%s", (uid,))
            row = cur.fetchone()
    if not row:
        return jsonify({'error': '계정을 찾을 수 없습니다', 'code': 'auth'}), 401
    g.user = row_to_user(row)
    if _editor_only(request.path, request.method) and not is_editor():
        return forbidden()

def _make_token(user_id):
    return get_serializer().dumps(user_id)

@app.route('/api/auth/signup', methods=['POST'])
def signup():
    d = request.json or {}
    login_id = (d.get('loginId') or '').strip()
    name = (d.get('name') or '').strip()
    pw = d.get('password') or ''
    team_id = (d.get('teamId') or '').strip()
    if not re.fullmatch(r'[A-Za-z0-9_.\-]{3,30}', login_id):
        return jsonify({'error': '아이디는 영문·숫자 3~30자로 입력해 주세요'}), 400
    if not team_id:
        return jsonify({'error': '팀을 선택해 주세요'}), 400
    if not (2 <= len(name) <= 20):
        return jsonify({'error': '이름은 2~20자로 입력해 주세요'}), 400
    if len(pw) < 6:
        return jsonify({'error': '비밀번호는 6자 이상이어야 해요'}), 400
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM users WHERE LOWER(login_id)=LOWER(%s)", (login_id,))
            if cur.fetchone(): return jsonify({'error': '이미 쓰고 있는 아이디예요'}), 409
            cur.execute("SELECT 1 FROM users WHERE name=%s", (name,))
            if cur.fetchone(): return jsonify({'error': f"'{name}' 이름으로 이미 가입한 사람이 있어요"}), 409
            cur.execute("SELECT COUNT(*) AS n FROM users")
            role = 'admin' if cur.fetchone()['n'] == 0 else 'member'   # 첫 가입자는 관리자
            if not _team_exists(cur, team_id): return jsonify({'error': '없는 팀이에요. 새로고침 후 다시 골라 주세요'}), 400
            uid = str(uuid.uuid4())[:12]
            cur.execute("INSERT INTO users (id,login_id,name,password_hash,role,created_at,team_id) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (uid, login_id, name, generate_password_hash(pw), role, now, team_id))
            cur.execute("SELECT * FROM users WHERE id=%s", (uid,))
            row = cur.fetchone()
        conn.commit()
    return jsonify({'token': _make_token(uid), 'user': row_to_user(row)}), 201

@app.route('/api/auth/login', methods=['POST'])
def login():
    d = request.json or {}
    login_id = (d.get('loginId') or '').strip()
    pw = d.get('password') or ''
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE LOWER(login_id)=LOWER(%s)", (login_id,))
            row = cur.fetchone()
    if not row or not check_password_hash(row['password_hash'], pw):
        return jsonify({'error': '아이디 또는 비밀번호가 맞지 않아요'}), 401
    return jsonify({'token': _make_token(row['id']), 'user': row_to_user(row)})

@app.route('/api/auth/me', methods=['GET'])
def me():
    return jsonify(g.user)

@app.route('/api/auth/password', methods=['PUT'])
def change_password():
    d = request.json or {}
    if len(d.get('newPassword') or '') < 6:
        return jsonify({'error': '새 비밀번호는 6자 이상이어야 해요'}), 400
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT password_hash FROM users WHERE id=%s", (g.user['id'],))
            if not check_password_hash(cur.fetchone()['password_hash'], d.get('currentPassword') or ''):
                return jsonify({'error': '현재 비밀번호가 맞지 않아요'}), 400
            cur.execute("UPDATE users SET password_hash=%s WHERE id=%s",
                        (generate_password_hash(d['newPassword']), g.user['id']))
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/users', methods=['GET'])
def list_users():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users ORDER BY created_at")
            rows = cur.fetchall()
    return jsonify([row_to_user(r) for r in rows])

@app.route('/api/users/<uid>', methods=['PUT'])
def update_user(uid):
    """관리자: 권한·이름·아이디 변경, 비밀번호 초기화 (보낸 항목만 바뀜)"""
    if g.user['role'] != 'admin': return forbidden('관리자만 팀원 정보를 바꿀 수 있어요')
    d = request.json or {}
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id=%s", (uid,))
            target = cur.fetchone()
            if not target: return jsonify({'error': '계정을 찾을 수 없어요'}), 404

            if 'role' in d:
                role = d['role']
                if role not in ROLES: return jsonify({'error': '알 수 없는 권한'}), 400
                if role != 'admin':
                    cur.execute("SELECT COUNT(*) AS n FROM users WHERE role='admin' AND id<>%s", (uid,))
                    if cur.fetchone()['n'] == 0:
                        return jsonify({'error': '관리자는 최소 한 명 있어야 해요'}), 400
                cur.execute("UPDATE users SET role=%s WHERE id=%s", (role, uid))

            if 'loginId' in d:
                login_id = (d['loginId'] or '').strip()
                if not re.fullmatch(r'[A-Za-z0-9_.\-]{3,30}', login_id):
                    return jsonify({'error': '아이디는 영문·숫자 3~30자로 입력해 주세요'}), 400
                cur.execute("SELECT 1 FROM users WHERE LOWER(login_id)=LOWER(%s) AND id<>%s", (login_id, uid))
                if cur.fetchone(): return jsonify({'error': '이미 쓰고 있는 아이디예요'}), 409
                cur.execute("UPDATE users SET login_id=%s WHERE id=%s", (login_id, uid))

            if 'teamId' in d:
                if not _team_exists(cur, d['teamId'] or ''): return jsonify({'error': '없는 팀이에요'}), 400
                cur.execute("UPDATE users SET team_id=%s WHERE id=%s", (d['teamId'] or '', uid))

            renamed = 0
            if 'name' in d:
                name = (d['name'] or '').strip()
                old = target['name']
                if not (2 <= len(name) <= 20): return jsonify({'error': '이름은 2~20자로 입력해 주세요'}), 400
                if name != old:
                    cur.execute("SELECT 1 FROM users WHERE name=%s AND id<>%s", (name, uid))
                    if cur.fetchone(): return jsonify({'error': f"'{name}' 이름으로 이미 가입한 사람이 있어요"}), 409
                    cur.execute("UPDATE users SET name=%s WHERE id=%s", (name, uid))
                    # 업무 담당자에 적힌 옛 이름도 함께 바꿈
                    cur.execute("SELECT id, assignee FROM tasks WHERE assignee LIKE %s", (f'%{old}%',))
                    for t in cur.fetchall():
                        people = split_people(t['assignee'])
                        if old in people:
                            cur.execute("UPDATE tasks SET assignee=%s WHERE id=%s",
                                        (', '.join(name if p == old else p for p in people), t['id']))
                            renamed += 1
                    cur.execute("UPDATE events SET created_by_name=%s WHERE created_by=%s", (name, uid))

            if d.get('newPassword'):
                if len(d['newPassword']) < 6: return jsonify({'error': '비밀번호는 6자 이상이어야 해요'}), 400
                cur.execute("UPDATE users SET password_hash=%s WHERE id=%s", (generate_password_hash(d['newPassword']), uid))

            cur.execute("SELECT * FROM users WHERE id=%s", (uid,))
            row = cur.fetchone()
        conn.commit()
    return jsonify({'ok': True, 'user': row_to_user(row), 'renamedTasks': renamed})

@app.route('/api/teams', methods=['GET'])
def list_teams():
    """가입 화면에서도 쓰므로 로그인 없이 조회 가능"""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM teams ORDER BY sort, created_at")
            rows = cur.fetchall()
    return jsonify([{'id': r['id'], 'name': r['name']} for r in rows])

@app.route('/api/teams', methods=['POST'])
def create_team():
    if g.user['role'] != 'admin': return forbidden('관리자만 팀을 추가할 수 있어요')
    name = ((request.json or {}).get('name') or '').strip()
    if not (1 <= len(name) <= 20): return jsonify({'error': '팀 이름은 1~20자로 입력해 주세요'}), 400
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM teams WHERE name=%s", (name,))
            if cur.fetchone(): return jsonify({'error': '같은 이름의 팀이 있어요'}), 409
            cur.execute("SELECT COALESCE(MAX(sort),0)+1 AS s FROM teams")
            tid = 'team-' + str(uuid.uuid4())[:6]
            cur.execute("INSERT INTO teams (id,name,sort,created_at) VALUES (%s,%s,%s,%s)", (tid, name, cur.fetchone()['s'], now))
        conn.commit()
    return jsonify({'id': tid, 'name': name}), 201

@app.route('/api/teams/<tid>', methods=['PUT'])
def rename_team(tid):
    if g.user['role'] != 'admin': return forbidden('관리자만 팀 이름을 바꿀 수 있어요')
    name = ((request.json or {}).get('name') or '').strip()
    if not (1 <= len(name) <= 20): return jsonify({'error': '팀 이름은 1~20자로 입력해 주세요'}), 400
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM teams WHERE name=%s AND id<>%s", (name, tid))
            if cur.fetchone(): return jsonify({'error': '같은 이름의 팀이 있어요'}), 409
            cur.execute("UPDATE teams SET name=%s WHERE id=%s", (name, tid))
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/teams/<tid>', methods=['DELETE'])
def delete_team(tid):
    if g.user['role'] != 'admin': return forbidden('관리자만 팀을 지울 수 있어요')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM users WHERE team_id=%s", (tid,))
            n = cur.fetchone()['n']
            if n: return jsonify({'error': f'이 팀에 {n}명이 있어요. 먼저 다른 팀으로 옮겨 주세요'}), 400
            cur.execute("DELETE FROM teams WHERE id=%s", (tid,))
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/users/<uid>', methods=['DELETE'])
def delete_user(uid):
    if g.user['role'] != 'admin': return forbidden('관리자만 계정을 지울 수 있어요')
    if uid == g.user['id']: return jsonify({'error': '내 계정은 지울 수 없어요'}), 400
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM users WHERE id=%s", (uid,))
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/projects', methods=['GET'])
def get_projects():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM projects ORDER BY created_at")
            rows = cur.fetchall()
            cur.execute("SELECT project_id, assignee FROM tasks WHERE assignee IS NOT NULL AND assignee <> ''")
            assignee_rows = cur.fetchall()
            cur.execute("SELECT project_id, grp, start_date, end_date, progress FROM tasks ORDER BY created_at")
            span_rows = cur.fetchall()
    # 프로젝트별 항목(그룹) 기간 요약 — 목록 카드의 미니 간트용
    spans = {}
    for t in span_rows:
        s_, e_ = t['start_date'] or t['end_date'], t['end_date'] or t['start_date']
        if not s_: continue
        groups = spans.setdefault(t['project_id'], {})
        g_ = groups.setdefault(t['grp'] or '미분류', {'name': t['grp'] or '미분류', 'start': s_, 'end': e_, 'sum': 0, 'n': 0})
        g_['start'] = min(g_['start'], s_, e_); g_['end'] = max(g_['end'], s_, e_)
        g_['sum'] += t['progress'] or 0; g_['n'] += 1
    # 프로젝트별 작업자 이름 (많이 맡은 순)
    people = {}
    for a in assignee_rows:
        counts = people.setdefault(a['project_id'], {})
        for name in re.split(r'[,，/;·&\n]+', a['assignee'] or ''):
            name = name.strip()
            if name:
                counts[name] = counts.get(name, 0) + 1
    result = []
    for r in rows:
        p = row_to_project(r)
        counts = people.get(p['id'], {})
        p['assignees'] = sorted(counts, key=lambda n: (-counts[n], n))
        p['timeline'] = [{'name': x['name'], 'start': x['start'], 'end': x['end'],
                          'progress': round(x['sum'] / x['n']) if x['n'] else 0}
                         for x in spans.get(p['id'], {}).values()]
        result.append({**p, **calc_stats(p['id'])})
    return jsonify(result)

@app.route('/api/projects', methods=['POST'])
def create_project():
    d = request.json
    pid = str(uuid.uuid4())[:8]
    now = datetime.now().strftime('%Y-%m-%d')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO projects (id,name,description,pm,end_date,created_at,created_by) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (pid, d.get('name',''), d.get('description',''), g.user['name'], d.get('endDate',''), now, g.user['id'])
            )
        conn.commit()
    return jsonify({'id':pid, **d, 'pm': g.user['name'], 'createdAt':now, 'createdBy': g.user['id']}), 201

@app.route('/api/projects/<pid>', methods=['GET'])
def get_project(pid):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM projects WHERE id=%s", (pid,))
            row = cur.fetchone()
    if not row: return jsonify({'error':'not found'}), 404
    p = row_to_project(row)
    return jsonify({**p, **calc_stats(pid)})

@app.route('/api/projects/<pid>', methods=['PUT'])
def update_project(pid):
    d = request.json
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE projects SET name=%s,description=%s,end_date=%s WHERE id=%s",   # 등록자(pm)는 바꾸지 않음
                (d.get('name',''), d.get('description',''), d.get('endDate',''), pid)
            )
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/projects/<pid>', methods=['DELETE'])
def delete_project(pid):
    if not is_editor():
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT created_by FROM projects WHERE id=%s", (pid,))
                row = cur.fetchone()
        if not row: return jsonify({'error': '프로젝트를 찾을 수 없어요'}), 404
        if row['created_by'] != g.user['id']: return forbidden('내가 등록한 프로젝트만 지울 수 있어요')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM projects WHERE id=%s", (pid,))
        conn.commit()
    return jsonify({'ok': True})

# ── tasks ─────────────────────────────────────────────────
@app.route('/api/tasks', methods=['GET'])
def get_all_tasks():
    """WBS 보드 간트: 모든 프로젝트의 업무 (projectId 포함)"""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM tasks ORDER BY created_at")
            rows = cur.fetchall()
    return jsonify([row_to_task(r) for r in rows])

@app.route('/api/projects/<pid>/tasks', methods=['GET'])
def get_tasks(pid):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM tasks WHERE project_id=%s ORDER BY created_at", (pid,))
            rows = cur.fetchall()
    return jsonify([row_to_task(r) for r in rows])

@app.route('/api/projects/<pid>/tasks', methods=['POST'])
def create_task(pid):
    d = request.json
    tid = str(uuid.uuid4())[:8]
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO tasks (id,project_id,grp,task,assignee,start_date,end_date,progress,note,jira,wbs_code,partname,priority,status_label,created_at,created_by,color) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (tid, pid, d.get('group',''), d.get('task',''), d.get('assignee',''),
                 d.get('startDate',''), d.get('endDate',''), d.get('progress',0),
                 d.get('note',''), d.get('jira',''),
                 d.get('wbsCode',''), d.get('partname',''), d.get('priority',''), d.get('statusLabel',''),
                 now, g.user['id'], d.get('color', ''))
            )
        conn.commit()
    return jsonify({**d, 'id': tid, 'projectId': pid, 'createdBy': g.user['id']}), 201

def _task_owner(pid, tid):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT assignee, created_by FROM tasks WHERE id=%s AND project_id=%s", (tid, pid))
            return cur.fetchone()

@app.route('/api/projects/<pid>/tasks/<tid>', methods=['PUT'])
def update_task(pid, tid):
    """수정은 로그인한 누구나. 단 진행률·상태는 업무를 추가한 사람·관리자·PM만 (삭제도 동일)"""
    d = request.json or {}
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT progress, status_label, created_by FROM tasks WHERE id=%s AND project_id=%s", (tid, pid))
            cur_row = cur.fetchone()
            if not cur_row:
                return jsonify({'error': '업무를 찾을 수 없습니다'}), 404
            try: new_prog = int(d.get('progress', 0) or 0)
            except (TypeError, ValueError): new_prog = 0
            changed = new_prog != int(cur_row['progress'] or 0) or (d.get('statusLabel', '') or '') != (cur_row['status_label'] or '')
            if changed and not is_editor() and cur_row['created_by'] != g.user['id']:
                return forbidden('진행률은 업무를 추가한 사람이나 관리자·PM만 바꿀 수 있어요')
            cur.execute(
                "UPDATE tasks SET grp=%s,task=%s,assignee=%s,start_date=%s,end_date=%s,progress=%s,note=%s,jira=%s,wbs_code=%s,partname=%s,priority=%s,status_label=%s,color=%s WHERE id=%s AND project_id=%s",
                (d.get('group',''), d.get('task',''), d.get('assignee',''),
                 d.get('startDate',''), d.get('endDate',''), d.get('progress',0),
                 d.get('note',''), d.get('jira',''),
                 d.get('wbsCode',''), d.get('partname',''), d.get('priority',''), d.get('statusLabel',''),
                 d.get('color', ''), tid, pid)
            )
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/projects/<pid>/tasks/<tid>', methods=['DELETE'])
def delete_task(pid, tid):
    if not is_editor():
        row = _task_owner(pid, tid)
        if not row: return jsonify({'error': '업무를 찾을 수 없습니다'}), 404
        if row['created_by'] != g.user['id']:
            return forbidden('내가 등록한 업무만 지울 수 있어요')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM tasks WHERE id=%s AND project_id=%s", (tid, pid))
        conn.commit()
    return jsonify({'ok': True})

# ── snapshot helpers ──────────────────────────────────────
import json as _json

# 그룹명 정규화
GROUP_MAP = {
    '기획팀':'기획', '기획부':'기획',
    '디자인팀':'디자인',
    'be팀':'개발(BE)', '백엔드':'개발(BE)', 'backend':'개발(BE)',
    'fe팀':'개발(FE)', '프론트엔드':'개발(FE)', 'frontend':'개발(FE)',
    'android팀':'Android', '안드로이드':'Android',
    'ios팀':'iOS',
    'qa팀':'QA', '품질':'QA',
}
STANDARD_GROUPS = ['기획','디자인','개발(BE)','개발(FE)','Android','iOS','QA']

def normalize_group(g):
    if not g: return '기획'
    lower = g.strip().lower()
    if lower in GROUP_MAP: return GROUP_MAP[lower]
    for std in STANDARD_GROUPS:
        if lower in std.lower() or std.lower() in lower: return std
    return g.strip()

def save_snapshot(pid, label):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM tasks WHERE project_id=%s ORDER BY created_at", (pid,))
            rows = cur.fetchall()
        tasks_data = [row_to_task(r) for r in rows]
        now = datetime.now().strftime('%Y-%m-%d %H:%M')
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO task_snapshots (project_id, snapshot, label, created_at) VALUES (%s,%s,%s,%s)",
                (pid, _json.dumps(tasks_data, ensure_ascii=False), label, now)
            )
            # 최대 10개 스냅샷 유지
            cur.execute("""
                DELETE FROM task_snapshots WHERE id IN (
                    SELECT id FROM task_snapshots WHERE project_id=%s
                    ORDER BY id DESC OFFSET 10
                )
            """, (pid,))
        conn.commit()

@app.route('/api/projects/<pid>/snapshots/save', methods=['POST'])
def manual_save_snapshot(pid):
    try:
        save_snapshot(pid, f'수동 백업 ({datetime.now().strftime("%m/%d %H:%M")})')
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/projects/<pid>/snapshots', methods=['GET'])
def get_snapshots(pid):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, label, created_at FROM task_snapshots WHERE project_id=%s ORDER BY id DESC", (pid,))
            rows = cur.fetchall()
    return jsonify([{'id': r['id'], 'label': r['label'], 'created_at': r['created_at']} for r in rows])

@app.route('/api/projects/<pid>/snapshots/<int:sid>/restore', methods=['POST'])
def restore_snapshot(pid, sid):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT snapshot FROM task_snapshots WHERE id=%s AND project_id=%s", (sid, pid))
            row = cur.fetchone()
    if not row:
        return jsonify({'error': '스냅샷을 찾을 수 없습니다'}), 404
    tasks_data = _json.loads(row['snapshot'])
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM tasks WHERE project_id=%s", (pid,))
            for t in tasks_data:
                tid = str(uuid.uuid4())[:8]
                cur.execute(
                    "INSERT INTO tasks (id,project_id,grp,task,assignee,start_date,end_date,progress,note,jira,created_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (tid, pid, t.get('group',''), t.get('task',''), t.get('assignee',''),
                     t.get('startDate',''), t.get('endDate',''), t.get('progress',0),
                     t.get('note',''), t.get('jira',''), now)
                )
        conn.commit()
    return jsonify({'ok': True, 'count': len(tasks_data)})

# ── excel upload ──────────────────────────────────────────

# 헤더 행 자동 탐지용 키워드 (하나라도 포함된 행을 헤더로 간주)
HEADER_KEYWORDS = [
    'task','태스크','group','업무명','업무','wbs','내용','작업명',
    '프로젝트', 'project', '항목', '분류', '파트', '담당자'
]

def _norm(s):
    """컬럼명 비교용: 공백/괄호/특수문자 제거 + 소문자화"""
    import re
    return re.sub(r'[\s\(\)\[\]（）\/\-_·,\.]+', '', str(s)).lower()

def _parse_date_cell(raw):
    """엑셀 셀 → YYYY-MM-DD. datetime / Timestamp / 문자열 다 처리"""
    if raw is None or raw == '':
        return ''
    try:
        import pandas as pd
        if isinstance(raw, pd.Timestamp):
            return raw.strftime('%Y-%m-%d')
    except Exception:
        pass
    s = str(raw).strip()
    if not s: return ''
    # 흔한 포맷들 시도
    import re
    s2 = s.replace('.', '-').replace('/', '-').replace(' ', '')
    m = re.match(r'^(\d{4})-(\d{1,2})-(\d{1,2})', s2)
    if m:
        y, mo, d = m.group(1), m.group(2).zfill(2), m.group(3).zfill(2)
        return f'{y}-{mo}-{d}'
    return s[:10]

def _parse_progress(raw):
    if raw is None: return 0
    s = str(raw).strip().replace('%','').replace(' ','')
    if not s: return 0
    try: return int(float(s) if '.' in s else int(s))
    except: return 0

@app.route('/api/projects/<pid>/tasks/upload', methods=['POST'])
def upload_tasks_excel(pid):
    if 'file' not in request.files:
        return jsonify({'error': '파일이 없습니다'}), 400
    file = request.files['file']
    try:
        import pandas as pd, io
        if file.filename.endswith('.csv'):
            try:    df_raw = pd.read_csv(file, encoding='utf-8', header=None)
            except: file.seek(0); df_raw = pd.read_csv(file, encoding='cp949', header=None)
        else:
            df_raw = pd.read_excel(file, header=None)
        count, label = _ingest_dataframe(pid, df_raw)
        return jsonify({'ok': True, 'count': count, 'label': label})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


def _ingest_dataframe(pid, df_raw):
    """
    pandas DataFrame 을 받아 헤더 행 자동 감지 → tasks 테이블에 벌크 삽입.
    기존 pm-dashboard 양식 + 유진 회사 WBS 엑셀 양식 둘 다 지원.
    """
    import pandas as pd
    df_raw = df_raw.fillna('')

    # 헤더 행 찾기 — 아래 키워드 중 하나라도 포함된 행
    header_idx = -1
    for i, row in df_raw.iterrows():
        joined = ' '.join(str(x) for x in row.values).lower()
        if any(k in joined for k in HEADER_KEYWORDS):
            # 너무 짧은 행(빈 행 하나만 매칭된 케이스) 걸러내기
            if sum(1 for x in row.values if str(x).strip()) >= 2:
                header_idx = i
                break
    if header_idx == -1:
        raise ValueError('헤더 행을 찾을 수 없습니다. "업무명" 또는 "Task" 컬럼이 있는지 확인하세요.')

    df = df_raw.iloc[header_idx+1:].copy()
    df.columns = [str(c).strip() for c in df_raw.iloc[header_idx]]

    # 컬럼명 정규화 맵
    col_norm = { _norm(c): c for c in df.columns if str(c).strip() }

    def pick(row, keys, default=''):
        """키 후보 리스트를 순서대로 돌면서 매칭되는 셀 값 반환"""
        for k in keys:
            nk = _norm(k)
            if nk in col_norm:
                v = row.get(col_norm[nk], default)
                s = str(v).strip() if v is not None else ''
                if s and s.lower() != 'nan':
                    return s
        return default

    count = 0
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    save_snapshot(pid, f'업로드 전 백업 ({datetime.now().strftime("%m/%d %H:%M")})')

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM tasks WHERE project_id=%s", (pid,))

            for _, row in df.iterrows():
                if not any(str(v).strip() for v in row.values):
                    continue

                # 업무명 (유진 양식 '업무명', '내용', 기존 'Task'/'Subtask' 등)
                t_name = pick(row, ['Task','태스크명','태스크','작업명','업무명','업무','내용','상세작업','Subtask','서브태스크'])
                if not t_name:
                    continue

                # WBS 번호 (유진 양식)
                wbs_code = pick(row, ['WBS','WBS번호','WBS Code','번호','No','ID'])

                # 그룹 / 파트
                part   = pick(row, ['파트','부문','분류','Part'])
                group  = pick(row, ['항목','Team','Group','그룹','팀','구분'], default=(part or '기획'))
                group  = normalize_group(group)

                # 담당자
                assignee = pick(row, ['Assignee','담당자','PM','담당자(들)'])

                # 등급 (유진 양식 — 특급/고급/중급)
                priority = pick(row, ['등급','Grade','Priority','우선순위'])

                # 날짜
                sd = pick(row, ['Start Date','시작일','시작','착수일','착수'])
                ed = pick(row, ['End Date','마감일','종료일','완료일','종료'])
                start_date = _parse_date_cell(sd) or date.today().isoformat()
                end_date   = _parse_date_cell(ed)

                # 진행률
                progress = _parse_progress(pick(row, ['Progress','진행률','진척도','진행율','진행도'], '0'))

                # 상태 라벨 (원문 보존)
                status_label = pick(row, ['상태','Status','진행상태','현황'])

                # 메모 / Jira
                note = pick(row, ['Note','메모','비고','메모(사유등)','사유','특이사항','메세지지원'])
                jira = pick(row, ['Jira','지라','Link','링크','티켓'])

                tid = str(uuid.uuid4())[:8]
                cur.execute(
                    "INSERT INTO tasks (id,project_id,grp,task,assignee,start_date,end_date,progress,note,jira,wbs_code,partname,priority,status_label,created_at,created_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (tid, pid, group, t_name, assignee,
                     start_date[:10], end_date[:10] if end_date else '',
                     progress, note, jira,
                     wbs_code, part, priority, status_label,
                     now, (getattr(g, 'user', None) or {}).get('id', ''))
                )
                count += 1
        conn.commit()

    return count, f'{count}건 등록됨'

@app.route('/api/projects/<pid>/tasks/upload-sheets', methods=['POST'])
def upload_from_sheets(pid):
    csv_url = request.json.get('csv_url','')
    if not csv_url: return jsonify({'error':'csv_url 없음'}), 400
    try:
        import pandas as pd, io
        r = req.get(csv_url, timeout=15); r.raise_for_status()
        try:    df_raw = pd.read_csv(io.StringIO(r.content.decode('utf-8')), header=None)
        except: df_raw = pd.read_csv(io.StringIO(r.content.decode('cp949')), header=None)
        count, label = _ingest_dataframe(pid, df_raw)
        return jsonify({'ok': True, 'count': count, 'label': label})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ── webhook / logs ────────────────────────────────────────
@app.route('/api/webhook', methods=['GET'])
def get_webhook():
    wh = get_webhook_data()
    return jsonify({**wh, 'token': '***' if wh.get('token') else ''})

@app.route('/api/webhook', methods=['POST'])
def save_webhook():
    d = request.json
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM webhook")
            cur.execute(
                "INSERT INTO webhook (type,token,chat,url) VALUES (%s,%s,%s,%s)",
                (d.get('type',''), d.get('token',''), d.get('chat',''), d.get('url',''))
            )
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/webhook/test', methods=['POST'])
def test_webhook():
    dummy = {'task':'[테스트] WBS Manager','group':'QA','assignee':'담당자1',
             'endDate':str(date.today()+timedelta(days=3)),'progress':0}
    ok, msg = send_webhook(build_message(dummy, 'Test', '테스트 메시지'))
    add_log('success' if ok else 'error', '테스트 전송', '성공' if ok else msg)
    return jsonify({'ok': ok, 'message': '전송 성공' if ok else msg})

@app.route('/api/logs', methods=['GET'])
def get_logs():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT log_type as type, title, detail, created_at as time FROM logs ORDER BY id DESC LIMIT 50")
            rows = cur.fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/api/notify/now', methods=['POST'])
def notify_now():
    daily_check()
    return jsonify({'ok': True})

# ── calendars / events ────────────────────────────────────
def row_to_calendar(r):
    return {'id': r['id'], 'name': r['name'], 'color': r['color'], 'kind': r['kind']}

def row_to_event(r):
    return {
        'id': r['id'], 'calendarId': r['calendar_id'], 'title': r['title'],
        'startDate': r['start_date'], 'endDate': r['end_date'],
        'allDay': bool(r['all_day']),
        'startTime': r['start_time'] or '', 'endTime': r['end_time'] or '',
        'location': r['location'] or '', 'attendees': r['attendees'] or '',
        'memo': r['memo'] or '', 'status': r['status'] or 'busy',
        'visibility': r['visibility'] or 'public',
        'createdBy': r.get('created_by') or '', 'createdByName': r.get('created_by_name') or '',
    }

def _is_private_event(eid):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT visibility FROM events WHERE id=%s", (eid,))
            row = cur.fetchone()
    return bool(row) and row['visibility'] == 'private'

def _can_edit_event(eid):
    if is_editor(): return True
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT created_by FROM events WHERE id=%s", (eid,))
            row = cur.fetchone()
    return bool(row) and row['created_by'] == g.user['id']

@app.route('/api/calendars', methods=['GET'])
def list_calendars():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM calendars ORDER BY CASE kind WHEN 'basic' THEN 0 ELSE 1 END, created_at")
            rows = cur.fetchall()
    return jsonify([row_to_calendar(r) for r in rows])

@app.route('/api/calendars', methods=['POST'])
def create_calendar():
    d = request.json or {}
    name = (d.get('name') or '').strip()
    if not name: return jsonify({'error': '캘린더 이름이 필요합니다'}), 400
    cid = 'cal-' + str(uuid.uuid4())[:8]
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO calendars (id,name,color,kind,created_at) VALUES (%s,%s,%s,%s,%s)",
                (cid, name, d.get('color') or '#3182f6', 'shared', now)
            )
        conn.commit()
    return jsonify({'id': cid, 'name': name, 'color': d.get('color') or '#3182f6', 'kind': 'shared'}), 201

@app.route('/api/calendars/<cid>', methods=['PUT'])
def update_calendar(cid):
    d = request.json or {}
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE calendars SET name=%s, color=%s WHERE id=%s",
                        (d.get('name',''), d.get('color','#3182f6'), cid))
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/calendars/<cid>', methods=['DELETE'])
def delete_calendar(cid):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT kind FROM calendars WHERE id=%s", (cid,))
            row = cur.fetchone()
            if row and row['kind'] == 'basic':
                return jsonify({'error': '기본 캘린더는 삭제할 수 없습니다'}), 400
            cur.execute("DELETE FROM calendars WHERE id=%s", (cid,))
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/events', methods=['GET'])
def list_events():
    """?from=YYYY-MM-DD&to=YYYY-MM-DD&q=키워드 — 기간이 겹치는 일정 반환"""
    f = request.args.get('from', '')
    t = request.args.get('to', '')
    q = (request.args.get('q') or '').strip()
    sql = "SELECT * FROM events WHERE 1=1"
    params = []
    if f and t:
        sql += " AND start_date <= %s AND end_date >= %s"
        params += [t, f]
    if q:
        like = f"%{q}%"
        sql += " AND (title ILIKE %s OR memo ILIKE %s OR location ILIKE %s OR attendees ILIKE %s)"
        params += [like, like, like, like]
    sql += " ORDER BY start_date, start_time"
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    out = []
    for r in rows:
        ev = row_to_event(r)
        # 비공개 일정: 만든 사람·관리자/PM이 아니면 제목·내용 가림
        if ev['visibility'] == 'private' and ev['createdBy'] != g.user['id'] and not is_editor():
            ev.update({'title': '비공개 일정', 'memo': '', 'location': '', 'attendees': '', 'masked': True})
        out.append(ev)
    return jsonify(out)

def _event_params(d):
    sd = (d.get('startDate') or '')[:10]
    ed = (d.get('endDate') or sd)[:10]
    if ed < sd: ed = sd
    return (
        d.get('calendarId') or 'cal-basic', (d.get('title') or '').strip(), sd, ed,
        bool(d.get('allDay', True)), d.get('startTime',''), d.get('endTime',''),
        d.get('location',''), d.get('attendees',''), d.get('memo',''),
        d.get('status','busy'), d.get('visibility','public'),
    )

@app.route('/api/events', methods=['POST'])
def create_event():
    d = request.json or {}
    if not (d.get('title') or '').strip(): return jsonify({'error': '제목이 필요합니다'}), 400
    if not d.get('startDate'): return jsonify({'error': '시작일이 필요합니다'}), 400
    eid = str(uuid.uuid4())[:8]
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO events (id,calendar_id,title,start_date,end_date,all_day,start_time,end_time,location,attendees,memo,status,visibility,created_at,created_by,created_by_name) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (eid,) + _event_params(d) + (now, g.user['id'], g.user['name'])
            )
        conn.commit()
    return jsonify({'id': eid}), 201

@app.route('/api/events/<eid>', methods=['PUT'])
def update_event(eid):
    d = request.json or {}
    if not _can_edit_event(eid) and _is_private_event(eid): return forbidden('다른 사람의 비공개 일정은 바꿀 수 없어요')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE events SET calendar_id=%s,title=%s,start_date=%s,end_date=%s,all_day=%s,start_time=%s,end_time=%s,"
                "location=%s,attendees=%s,memo=%s,status=%s,visibility=%s WHERE id=%s",
                _event_params(d) + (eid,)
            )
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/events/<eid>', methods=['DELETE'])
def delete_event(eid):
    if not _can_edit_event(eid): return forbidden('내가 등록한 일정만 지울 수 있어요')
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM events WHERE id=%s", (eid,))
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'ok': True})

# ── start ─────────────────────────────────────────────────
try:
    init_db()
    print("✅ DB 초기화 완료")
except Exception as e:
    print(f"⚠️ DB 초기화 실패: {e}")

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)