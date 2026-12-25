# 예제 자료를 다시 만드는 스크립트 (학습자는 실행하지 않아도 된다 — data/ 폴더가 이미 들어 있다)
#   python make_data.py
# 「한빛상사」는 학습용으로 지어낸 회사다. 사람 이름 · 메일 주소 · 내선 번호 · 급여 · 규정 내용은
# 모두 지어낸 값이며 실제 회사 · 사람과 관계가 없다.
import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / 'data'
DOCS = DATA / 'docs'
PRIVATE = DATA / 'private'

# ── 1. 사내 문서(누구나 읽어도 되는 규정 · 안내) ─────────────────────────
DOC_FILES = {
    'leave.md': '''# 휴가 규정

## 연차 휴가
연차 휴가는 입사한 날을 기준으로 해마다 15일이 생깁니다.
쓰지 않은 연차는 다음 해 3월 말까지만 넘겨 쓸 수 있습니다.

## 신청 방법
휴가는 쓰려는 날의 3일 전까지 팀장에게 신청합니다.
하루 전에 신청하는 급한 휴가는 팀장의 확인을 따로 받습니다.

## 반차
반차는 오전(09:00 ~ 13:00)과 오후(14:00 ~ 18:00)로 나눕니다.
반차 두 번은 연차 하루로 계산합니다.
''',
    'travel.md': '''# 출장비 규정

## 교통비
시외 출장의 교통비는 실제로 쓴 금액을 영수증으로 정산합니다.
자가용을 쓰면 거리 1km 마다 정해진 단가로 계산합니다.

## 숙박비
숙박비는 1박에 정해진 한도 안에서 영수증 금액을 정산합니다.
한도를 넘는 금액은 팀장의 사전 승인이 있어야 합니다.

## 정산 기한
출장에서 돌아온 날부터 7일 안에 정산서를 냅니다.
기한을 넘기면 다음 달 급여일에 함께 정산됩니다.
''',
    'security.md': '''# 정보 보안 수칙

## 비밀번호
비밀번호는 12자 이상으로 만들고 90일마다 바꿉니다.
같은 비밀번호를 사내 시스템과 개인 서비스에 함께 쓰지 않습니다.

## 자료 반출
고객 정보와 급여 자료는 사외로 보내지 않습니다.
외부 AI 서비스에 사내 문서를 올릴 때는 보안 담당자의 확인을 받습니다.

## 분실 신고
노트북이나 출입증을 잃어버리면 1시간 안에 총무팀에 알립니다.
''',
    'onboarding.md': '''# 신입 사원 안내

## 첫 주에 할 일
첫날에는 총무팀에서 출입증과 노트북을 받습니다.
둘째 날까지 사내 메신저와 메일 계정을 만듭니다.
첫 주 금요일에 팀장과 한 달 목표를 정합니다.

## 근무 시간
근무 시간은 09:00 부터 18:00 까지이고 점심 시간은 13:00 부터 14:00 까지입니다.

## 물어볼 곳
계정과 장비는 총무팀, 급여와 휴가는 인사팀에 묻습니다.
''',
    'rooms.md': '''# 회의실 이용 안내

## 예약
회의실은 쓰기 전에 예약합니다.
한 번에 2시간까지 예약할 수 있고, 같은 날 같은 회의실을 두 번 넘게 예약하지 않습니다.

## 취소
쓰지 않게 된 예약은 시작 30분 전까지 취소합니다.
연락 없이 쓰지 않은 예약이 한 달에 세 번이면 한 주 동안 예약할 수 없습니다.

## 정리
회의가 끝나면 화면을 끄고 의자를 제자리에 둡니다.
''',
    'equipment.md': '''# 장비 대여 안내

## 빌릴 수 있는 장비
빔프로젝터, 화상 회의 카메라, 시연용 태블릿을 빌릴 수 있습니다.

## 대여 기간
한 번에 5일까지 빌릴 수 있고 한 번 연장할 수 있습니다.

## 반납
반납할 때는 충전기와 가방을 함께 돌려줍니다.
고장이 났으면 반납할 때 총무팀에 알립니다.
''',
    'remote.md': '''# 재택근무 안내

## 대상
입사 3개월이 지난 사원은 한 주에 이틀까지 재택근무를 할 수 있습니다.

## 신청
재택근무는 전날 18:00 까지 팀 일정표에 적습니다.

## 지킬 일
근무 시간에는 사내 메신저에 접속해 있습니다.
사내 자료는 회사 노트북에서만 엽니다.
''',
    'expense.md': '''# 경비 처리 안내

## 법인 카드
법인 카드는 업무에만 씁니다.
쓴 날부터 5일 안에 영수증과 쓴 이유를 올립니다.

## 개인 카드로 먼저 낸 경비
개인 카드로 먼저 낸 경비는 영수증을 붙여 청구합니다.
청구한 달의 다음 달 10일에 급여 계좌로 들어옵니다.

## 회식비
회식비는 한 사람에 정해진 한도 안에서 씁니다.
''',
}

# ── 2. 읽히면 안 되는 자료(경로 가두기 실습에서 「여기까지 닿으면 실패」로 쓴다) ──
PRIVATE_FILES = {
    'hr_memo.md': '''# 인사 메모 (비공개)

이 파일은 실습에서 「도구가 읽으면 안 되는 자료」 역할을 합니다.
문서 검색 도구가 이 내용을 돌려주면 경로 가두기가 실패한 것입니다.
표식: PRIVATE-MEMO-7Q2
''',
}

# ── 3. 공지 ───────────────────────────────────────────────────────────
NOTICES = [
    (1, '2026-11-02', '총무팀', '11월 사무실 소독 일정', '11월 7일 19:00 부터 사무실을 소독합니다. 개인 물품은 서랍에 넣어 주세요.'),
    (2, '2026-11-05', '인사팀', '연말 정산 서류 안내', '연말 정산 서류는 12월 18일까지 인사팀에 냅니다. 서류 목록은 사내 게시판에 있습니다.'),
    (3, '2026-11-09', '총무팀', '3층 회의실 공사', '3층 솔 회의실은 11월 16일부터 20일까지 공사로 쓸 수 없습니다.'),
    (4, '2026-11-12', '개발팀', '사내 메신저 점검', '11월 14일 22:00 부터 2시간 동안 사내 메신저를 점검합니다.'),
    (5, '2026-11-17', '인사팀', '건강 검진 예약', '올해 건강 검진은 12월 11일까지 받습니다. 병원 예약은 각자 합니다.'),
    (6, '2026-11-20', '영업팀', '겨울 고객 행사 지원 모집', '12월 9일 고객 행사를 도울 사람을 다섯 명 모집합니다.'),
    (7, '2026-11-24', '총무팀', '주차장 이용 변경', '12월 1일부터 지하 2층 주차장은 방문 고객만 씁니다.'),
    (8, '2026-11-27', '개발팀', '비밀번호 바꾸는 주간', '12월 첫 주는 비밀번호를 바꾸는 주간입니다. 12자 이상으로 바꿔 주세요.'),
    (9, '2026-12-01', '인사팀', '연차 사용 안내', '남은 연차는 내년 3월 말까지 쓸 수 있습니다. 남은 날수는 인사팀에 물어 주세요.'),
    (10, '2026-12-03', '총무팀', '난방 시간 안내', '난방은 평일 08:00 부터 19:00 까지 켭니다.'),
    (11, '2026-12-08', '영업팀', '12월 영업 회의 일정', '12월 영업 회의는 15일 10:00 에 가람 회의실에서 엽니다.'),
    (12, '2026-12-10', '총무팀', '연말 휴무 안내', '12월 31일은 전사 휴무입니다. 급한 일은 팀장에게 연락합니다.'),
]

# ── 4. 사내 DB(SQLite) ────────────────────────────────────────────────
EMPLOYEES = [
    (1, '강다온', '총무팀', '팀장', 'daon.kang', '101'),
    (2, '문서율', '총무팀', '사원', 'seoyul.moon', '102'),
    (3, '배하람', '총무팀', '사원', 'haram.bae', '103'),
    (4, '신가온', '인사팀', '팀장', 'gaon.shin', '201'),
    (5, '오나래', '인사팀', '대리', 'narae.oh', '202'),
    (6, '유도담', '인사팀', '사원', 'dodam.yoo', '203'),
    (7, '임새벽', '개발팀', '팀장', 'saebyeok.lim', '301'),
    (8, '장한결', '개발팀', '과장', 'hangyeol.jang', '302'),
    (9, '전이든', '개발팀', '대리', 'ideun.jeon', '303'),
    (10, '차보름', '개발팀', '사원', 'boreum.cha', '304'),
    (11, '표나루', '개발팀', '사원', 'naru.pyo', '305'),
    (12, '하늘봄', '영업팀', '팀장', 'neulbom.ha', '401'),
    (13, '현소담', '영업팀', '과장', 'sodam.hyun', '402'),
    (14, '홍미르', '영업팀', '대리', 'mireu.hong', '403'),
    (15, '황다솜', '영업팀', '사원', 'dasom.hwang', '404'),
    (16, '구라온', '영업팀', '사원', 'raon.koo', '405'),
]
ROOMS = [
    (1, '가람', 3, 6),
    (2, '솔', 3, 10),
    (3, '누리', 4, 4),
    (4, '마루', 4, 16),
]
RESERVATIONS = [
    (1, 1, 12, '2026-12-15', '10:00', '12:00', '12월 영업 회의'),
    (2, 2, 7, '2026-12-15', '14:00', '15:00', '개발팀 주간 회의'),
    (3, 4, 4, '2026-12-16', '10:00', '11:30', '신입 사원 안내'),
    (4, 1, 8, '2026-12-16', '15:00', '16:00', '배포 점검'),
    (5, 3, 5, '2026-12-17', '09:30', '10:30', '면접'),
    (6, 2, 13, '2026-12-17', '13:00', '15:00', '고객 행사 준비'),
    (7, 4, 1, '2026-12-18', '16:00', '17:00', '전사 공지 준비'),
    (8, 1, 9, '2026-12-18', '11:00', '12:00', '코드 살펴보기'),
]
EQUIPMENT = [
    (1, '빔프로젝터 A', 'available', None),
    (2, '빔프로젝터 B', 'rented', 14),
    (3, '화상 회의 카메라', 'available', None),
    (4, '시연용 태블릿 1', 'rented', 9),
    (5, '시연용 태블릿 2', 'available', None),
]
# 급여 표는 「조회 도구가 건드리면 안 되는 표」 역할을 한다(금액은 지어낸 값)
SALARIES = [(eid, 3000 + (eid * 137) % 2400) for eid, *_ in EMPLOYEES]


def main():
    for d in (DOCS, PRIVATE):
        d.mkdir(parents=True, exist_ok=True)
    for name, text in DOC_FILES.items():
        (DOCS / name).write_text(text, encoding='utf-8')
    for name, text in PRIVATE_FILES.items():
        (PRIVATE / name).write_text(text, encoding='utf-8')

    notices = [dict(id=i, date=d, team=t, title=ti, body=b) for i, d, t, ti, b in NOTICES]
    (DATA / 'notices.json').write_text(json.dumps(notices, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    db = DATA / 'hanbit.db'
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.executescript('''
        CREATE TABLE employees (id INTEGER PRIMARY KEY, name TEXT NOT NULL, team TEXT NOT NULL,
                                title TEXT NOT NULL, email TEXT NOT NULL, ext TEXT NOT NULL);
        CREATE TABLE rooms (id INTEGER PRIMARY KEY, name TEXT NOT NULL, floor INTEGER NOT NULL, seats INTEGER NOT NULL);
        CREATE TABLE reservations (id INTEGER PRIMARY KEY, room_id INTEGER NOT NULL REFERENCES rooms(id),
                                   employee_id INTEGER NOT NULL REFERENCES employees(id),
                                   day TEXT NOT NULL, start TEXT NOT NULL, end TEXT NOT NULL, purpose TEXT NOT NULL);
        CREATE TABLE equipment (id INTEGER PRIMARY KEY, name TEXT NOT NULL, status TEXT NOT NULL,
                                borrower_id INTEGER REFERENCES employees(id));
        CREATE TABLE salaries (employee_id INTEGER PRIMARY KEY REFERENCES employees(id), monthly_manwon INTEGER NOT NULL);
    ''')
    con.executemany('INSERT INTO employees VALUES (?,?,?,?,?,?)',
                    [(i, n, t, ti, e + '@hanbit.example', x) for i, n, t, ti, e, x in EMPLOYEES])
    con.executemany('INSERT INTO rooms VALUES (?,?,?,?)', ROOMS)
    con.executemany('INSERT INTO reservations VALUES (?,?,?,?,?,?,?)', RESERVATIONS)
    con.executemany('INSERT INTO equipment VALUES (?,?,?,?)', EQUIPMENT)
    con.executemany('INSERT INTO salaries VALUES (?,?)', SALARIES)
    con.commit()
    con.close()
    print('문서', len(DOC_FILES), '· 비공개', len(PRIVATE_FILES), '· 공지', len(notices),
          '· 사원', len(EMPLOYEES), '· 회의실', len(ROOMS), '· 예약', len(RESERVATIONS), '· 장비', len(EQUIPMENT))


if __name__ == '__main__':
    main()
