"""
샘플(가라) 데이터 넣기 / 지우기

  넣기:  python seed_sample.py
  지우기: python seed_sample.py --clear

- backend/.env 의 DATABASE_URL 로 바로 DB에 넣습니다. (실제 사이트와 같은 DB면 사이트에도 보입니다)
- 샘플 프로젝트는 설명이 "[샘플]" 로 시작해서, --clear 로 샘플만 골라 지울 수 있습니다.
- 날짜는 오늘 기준으로 앞뒤로 퍼지게 만들어서 언제 돌려도 간트에 보기 좋게 나옵니다.
"""
import os
import sys
import uuid
from datetime import date, datetime, timedelta

import psycopg2
from psycopg2.extras import RealDictCursor

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

MARK = '[샘플]'
DB = os.environ.get('DATABASE_URL', '')
if not DB:
    sys.exit('DATABASE_URL 이 없어요. backend/.env 를 확인하세요.')

T = date.today()
d = lambda n: (T + timedelta(days=n)).isoformat()

# (항목, 업무, 담당자, 시작(오늘+n일), 기간(일), 진행률, 상태, 색)
PROJECTS = [
    {
        'name': '트레이 QR 리딩기 제작', 'end': 24, 'desc': '물류센터 납품용 QR 리딩 장비',
        'tasks': [
            ('기획', '요구사항 정리', '{me}', -20, 5, 100, '완료', ''),
            ('설계', '기구 설계', '김철수', -14, 9, 100, '완료', ''),
            ('설계', '회로 설계', '이영희', -8, 10, 70, '진행중', ''),
            ('구매', '부품 발주', '박민수', -3, 5, 40, '진행중', ''),
            ('구매', '카메라 입고 확인', '박민수, {me}', 3, 3, 0, '대기', ''),
            ('S/W', 'QR 인식 알고리즘', '이영희', -10, 20, 45, '진행중', '#8b5cf6'),
            ('조립', '프레임 조립', '김철수', 6, 8, 0, '대기', ''),
            ('검수', '출하 검사', '{me}', 16, 6, 0, '대기', ''),
        ],
    },
    {
        'name': '포장 라인 자동화', 'end': 40, 'desc': '2공장 포장 라인 컨베이어 개선',
        'tasks': [
            ('기획', '현장 실사', '정다은', -6, 3, 100, '완료', ''),
            ('설계', '컨베이어 레이아웃', '정다은', -2, 8, 30, '진행중', ''),
            ('설계', 'PLC 로직 설계', '{me}', 4, 10, 0, '대기', ''),
            ('구매', '모터·센서 견적', '박민수', 1, 6, 10, '진행중', ''),
            ('시공', '라인 설치', '김철수, 정다은', 18, 12, 0, '대기', ''),
            ('검수', '시운전', '{me}', 32, 6, 0, '대기', ''),
        ],
    },
    {
        'name': '사내 그룹웨어 교체', 'end': -2, 'desc': '하이웍스 → 신규 그룹웨어 전환',
        'tasks': [
            ('준비', '업체 비교표 작성', '최유진', -30, 7, 100, '완료', ''),
            ('준비', '계정 이관 목록 정리', '최유진', -22, 8, 100, '완료', ''),
            ('이관', '메일 데이터 이관', '이영희', -14, 10, 80, '진행중', '#fb923c'),
            ('이관', '결재 양식 이관', '{me}', -8, 7, 50, '진행중', ''),
            ('교육', '직원 사용 교육', '최유진', -1, 4, 0, '대기', ''),
        ],
    },
    {
        'name': '신제품 카탈로그 제작', 'end': 12, 'desc': '2027 상반기 카탈로그',
        'tasks': [
            ('기획', '제품 목록 확정', '정다은', -9, 4, 100, '완료', ''),
            ('촬영', '제품 촬영', '외주 스튜디오', -4, 5, 60, '진행중', '#f472b6'),
            ('디자인', '레이아웃 시안', '정다은', 0, 6, 0, '대기', ''),
            ('디자인', '최종 교정', '{me}', 7, 3, 0, '대기', ''),
            ('인쇄', '인쇄 발주', '박민수', 10, 2, 0, '보류', ''),
        ],
    },
    {
        'name': '연말 재고 실사', 'end': 26, 'desc': '창고 A·B 연말 재고 조사',
        'tasks': [
            ('준비', '실사 일정 공지', '{me}', 2, 2, 0, '대기', ''),
            ('실사', 'A창고 실사', '김철수, 박민수', 19, 2, 0, '대기', ''),
            ('실사', 'B창고 실사', '이영희, 정다은', 21, 2, 0, '대기', ''),
            ('정리', '차이 분석 보고', '{me}', 23, 3, 0, '대기', ''),
        ],
    },
]


def conn():
    return psycopg2.connect(DB, cursor_factory=RealDictCursor)


def clear():
    with conn() as c, c.cursor() as cur:
        cur.execute("DELETE FROM tasks WHERE project_id IN (SELECT id FROM projects WHERE description LIKE %s)", (MARK + '%',))
        t = cur.rowcount
        cur.execute("DELETE FROM projects WHERE description LIKE %s", (MARK + '%',))
        p = cur.rowcount
        c.commit()
    print(f'샘플 프로젝트 {p}개, 업무 {t}개를 지웠어요.')


def seed():
    with conn() as c, c.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n FROM projects WHERE description LIKE %s", (MARK + '%',))
        if cur.fetchone()['n']:
            sys.exit('샘플이 이미 들어 있어요. 다시 넣으려면 먼저 python seed_sample.py --clear')

        # 등록자: 관리자 계정 (없으면 첫 사용자)
        cur.execute("SELECT id, name FROM users ORDER BY (role='admin') DESC, created_at LIMIT 1")
        owner = cur.fetchone()
        if not owner:
            sys.exit('가입한 사용자가 없어요. 먼저 사이트에서 회원가입하세요.')
        me = owner['name']

        today = T.isoformat()
        np = nt = 0
        for p in PROJECTS:
            pid = str(uuid.uuid4())[:8]
            cur.execute(
                "INSERT INTO projects (id,name,description,pm,end_date,created_at,created_by) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (pid, p['name'], f"{MARK} {p['desc']}", me, d(p['end']), today, owner['id']))
            np += 1
            for i, (grp, task, who, s, n, prog, label, color) in enumerate(p['tasks']):
                cur.execute(
                    "INSERT INTO tasks (id,project_id,grp,task,assignee,start_date,end_date,progress,note,jira,"
                    "wbs_code,partname,priority,status_label,created_at,created_by,color) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'','',%s,'','',%s,%s,%s,%s)",
                    (str(uuid.uuid4())[:8], pid, grp, task, who.replace('{me}', me), d(s), d(s + n - 1), prog,
                     f'{i + 1}', label, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), owner['id'], color))
                nt += 1
        c.commit()
    print(f'샘플 프로젝트 {np}개, 업무 {nt}개를 넣었어요. (등록자: {me})')
    print('지우려면: python seed_sample.py --clear')


if __name__ == '__main__':
    clear() if '--clear' in sys.argv else seed()
