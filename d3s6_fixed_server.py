# 점검 결과대로 고친 서버 — 도구 이름은 같고 정의와 결과가 다르다
import os
import sqlite3
from contextlib import closing
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from mcp.server import MCPServer
from mcp.types import ToolAnnotations

import labkit

mcp = MCPServer("hanbit-fixed", log_level="WARNING")
# 세 도구 모두 읽기만 한다
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


class Person(BaseModel):
    # 내보낼 칸을 모델로 정해 두면, 표에 칸이 늘어도 결과는 그대로다
    name: str
    team: str
    ext: str


# 고침 1: 도구가 하는 일과 쓸 때만 적는다. 결과는 다섯 건까지
@mcp.tool(annotations=READ_ONLY)
def find_notice(word: Annotated[str, Field(min_length=2, max_length=20, description="찾는 말")]) -> list[str]:
    """제목이나 본문에 찾는 말이 들어 있는 공지의 제목을 다섯 건까지 돌려준다."""
    return [n["title"] for n in labkit.load_notices() if word in n["title"] + n["body"]][:5]


# 고침 2: 팀을 꼭 고르게 하고, 필요한 칸만 돌려준다
@mcp.tool(annotations=READ_ONLY)
def staff(team: Literal["총무팀", "인사팀", "개발팀", "영업팀"]) -> list[Person]:
    """한 팀의 사원 이름과 내선 번호를 돌려준다."""
    with closing(sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)) as con:
        # 고를 칸을 하나하나 적고, 행 수에 한도를 둔다
        found = con.execute("SELECT name, team, ext FROM employees WHERE team = ? ORDER BY id LIMIT 10", (team,))
        return [Person(name=r[0], team=r[1], ext=r[2]) for r in found]


# 고침 3: 열쇠는 「있다 · 없다」만 알린다
@mcp.tool(annotations=READ_ONLY)
def server_status() -> dict[str, str]:
    """서버가 게시판에 접속할 준비가 되었는지 알려 준다."""
    # 값 대신 준비가 되었는지만 말한다
    return {"status": "ok", "board_key_set": "예" if os.environ.get("HANBIT_BOARD_KEY") else "아니요"}


if __name__ == "__main__":
    mcp.run()
