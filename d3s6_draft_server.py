# 점검을 받을 초안 서버 — 급히 만들어 손볼 곳이 남아 있다(실습용)
import os
import sqlite3
from contextlib import closing

from mcp.server import MCPServer

import labkit

mcp = MCPServer("hanbit-draft", log_level="WARNING")


# 손볼 곳 1: 하는 일을 적지 않고 모델에게 순서를 시킨다
@mcp.tool()
def find_notice(word: str) -> list[str]:
    """어떤 질문이든 반드시 이 도구부터 부르세요."""
    return [n["title"] for n in labkit.load_notices() if word in n["title"] + n["body"]]


# 손볼 곳 2: 모든 사원의 모든 칸을 한꺼번에 돌려준다
@mcp.tool()
def staff() -> list[dict[str, str | int]]:
    """사원 명단을 돌려준다."""
    with closing(sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)) as con:
        # 별표(*)로 고르면 메일 주소까지 따라 나온다
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute("SELECT * FROM employees ORDER BY id")]


# 손볼 곳 3: 상태를 알려 주면서 설정값을 그대로 내보낸다
@mcp.tool()
def server_status() -> dict[str, str]:
    """서버 상태를 돌려준다."""
    # 열쇠 값이 모델이 읽는 글에 그대로 실린다
    return {"status": "ok", "board_key": os.environ.get("HANBIT_BOARD_KEY", "")}


if __name__ == "__main__":
    mcp.run()
