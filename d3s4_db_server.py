# 사내 DB 조회 서버 — 정해진 질의만, 읽기 전용으로
import sqlite3
from contextlib import closing
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

import labkit

# 기록은 WARNING 부터 stderr 로 나간다
mcp = MCPServer("hanbit-db", log_level="WARNING")

# 이 서버가 읽어도 되는 표. 여기 없는 표(salaries)는 연결 단계에서 막는다
ALLOWED_TABLES = {"employees", "rooms", "reservations"}
# 읽기만 한다는 표시. 알림일 뿐이고, 막는 일은 아래 연결이 한다
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


def only_allowed(action, table, column, db_name, source) -> int:
    """SQLite 가 질의를 준비할 때마다 묻는 함수. 허용한 표를 읽는 일만 통과시킨다."""
    if action == sqlite3.SQLITE_READ:
        return sqlite3.SQLITE_OK if table in ALLOWED_TABLES else sqlite3.SQLITE_DENY
    # SELECT 문 자체와 instr 같은 함수는 허용한다
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_FUNCTION):
        return sqlite3.SQLITE_OK
    # 그 밖의 일(넣기 · 고치기 · 지우기 · 표 만들기)은 모두 거절한다
    return sqlite3.SQLITE_DENY


def open_db() -> sqlite3.Connection:
    # mode=ro — 파일을 읽기 전용으로 연다. 쓰기는 SQLite 가 거절한다
    con = sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)
    # 칸 이름으로 꺼낼 수 있게 한다
    con.row_factory = sqlite3.Row
    con.set_authorizer(only_allowed)
    return con


def rows(sql: str, args: tuple) -> list[dict]:
    # 요청마다 열고 닫는다. 값은 언제나 args 로 따로 건넨다
    with closing(open_db()) as con:
        return [dict(r) for r in con.execute(sql, args)]


# 돌려줄 칸을 모델로 못 박는다
class Employee(BaseModel):
    name: str
    team: str
    title: str
    # 내선 번호. 메일 주소는 이 일에 필요하지 않아 넣지 않는다
    ext: str


class Booking(BaseModel):
    id: int
    room: str
    start: str
    end: str
    purpose: str


@mcp.tool(annotations=READ_ONLY)
def find_employees(
    name: Annotated[str, Field(max_length=20, description="이름의 일부. 비우면 팀 전체")] = "",
    team: Annotated[Literal["총무팀", "인사팀", "개발팀", "영업팀"] | None, Field(description="팀 이름")] = None,
) -> list[Employee]:
    """사원의 이름 · 팀 · 직함 · 내선 번호를 찾는다. 이름과 팀 가운데 하나는 있어야 한다."""
    # 조건 없이 부르면 명단 전체가 나가므로 되돌려 보낸다
    if not name and team is None:
        raise ToolError("이름이나 팀 가운데 하나를 넣어 주세요. 전체 명단은 돌려주지 않습니다.")
    # 칸 이름을 하나하나 적는다(별표로 모든 칸을 고르지 않는다)
    sql = ("SELECT name, team, title, ext FROM employees "
           "WHERE instr(name, ?) > 0 AND (? IS NULL OR team = ?) ORDER BY id LIMIT 10")
    # 물음표 자리에 값이 들어간다. 글자를 SQL 에 이어 붙이지 않는다
    return [Employee(**r) for r in rows(sql, (name, team, team))]


@mcp.tool(annotations=READ_ONLY)
def room_bookings(
    day: Annotated[str, Field(pattern=r"^\d{4}-\d{2}-\d{2}$", description="날짜. 예: 2026-12-15")],
) -> list[Booking]:
    """그 날짜의 회의실 예약(회의실 · 시작 · 끝 · 목적)을 시간 순서로 돌려준다."""
    sql = ("SELECT v.id, r.name AS room, v.start, v.end, v.purpose FROM reservations v "
           "JOIN rooms r ON r.id = v.room_id WHERE v.day = ? ORDER BY v.start LIMIT 20")
    # 예약한 사람의 이름은 묻지 않았으므로 내보내지 않는다
    return [Booking(**r) for r in rows(sql, (day,))]


# stdio 로 띄운다. 나만 쓰는 자리라 토큰 검사는 없다
if __name__ == "__main__":
    mcp.run()
