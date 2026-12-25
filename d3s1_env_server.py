# 한빛상사 공지 서버(stdio) — 열쇠는 환경 변수로만 받는다
import logging
import os

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import labkit

logger = logging.getLogger(__name__)
# 기록은 WARNING 부터 stderr 로 나간다
mcp = MCPServer("hanbit-board", log_level="WARNING")


def board_key() -> str:
    """사내 게시판 열쇠를 환경 변수에서 읽는다. 없으면 도구 오류로 알린다."""
    key = os.environ.get("HANBIT_BOARD_KEY", "")
    if not key:
        # 어떤 이름의 환경 변수가 필요한지는 알려 주고, 값은 어디에도 적지 않는다
        raise ToolError("HANBIT_BOARD_KEY 환경 변수가 없습니다. 연결 설정의 env 에 넣어 주세요.")
    return key


@mcp.tool()
def team_notices(team: str) -> list[str]:
    """팀 이름(예: 총무팀)으로 그 팀이 올린 공지의 제목 목록을 돌려준다."""
    key = board_key()
    # 기록에도 열쇠 값이 아니라 「있다」는 사실과 길이만 남긴다
    logger.info("게시판 열쇠 확인(%d자)", len(key))
    # 실제 게시판이라면 여기서 key 로 접속한다. 실습은 파일에서 읽는다
    return [n["title"] for n in labkit.load_notices() if n["team"] == team]


# 인자가 없으면 stdio 로 뜬다 — 이 연결에는 토큰을 실을 헤더가 없다
if __name__ == "__main__":
    mcp.run()
