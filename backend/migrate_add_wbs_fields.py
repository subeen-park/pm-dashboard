"""
tasks 테이블에 WBS 관련 컬럼 추가
- wbs_code    : 사용자가 지정한 WBS 번호 (예: 1.1.1)
- partname    : 파트 (예: 설계/구매/기구/전장 등 유진 회사 스타일)
- priority    : 등급 (예: 특급/고급/중급)
- status_label: 엑셀에서 들여온 상태 원문 (완료/진행중/대기 등)

실행:
    cd backend
    python migrate_add_wbs_fields.py
"""
import os, sys
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.environ.get('DATABASE_URL', '')
if not DATABASE_URL:
    print('DATABASE_URL 이 .env 에 설정되어 있지 않습니다.')
    sys.exit(1)

import psycopg2
print(f'연결: {DATABASE_URL.split("@")[-1].split("/")[0]}')
conn = psycopg2.connect(DATABASE_URL)
cur = conn.cursor()

ADD = [
    ("wbs_code",     "TEXT DEFAULT ''"),
    ("partname",     "TEXT DEFAULT ''"),
    ("priority",     "TEXT DEFAULT ''"),
    ("status_label", "TEXT DEFAULT ''"),
]
for col, ddl in ADD:
    try:
        cur.execute(f"ALTER TABLE tasks ADD COLUMN IF NOT EXISTS {col} {ddl}")
        print(f'  [+] {col}')
    except Exception as e:
        print(f'  [!] {col}: {e}')
conn.commit()
cur.close()
conn.close()
print('완료: tasks.wbs_code / partname / priority / status_label 컬럼 준비됨')
