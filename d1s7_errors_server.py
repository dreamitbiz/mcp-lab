# 일부러 여러 가지로 실패하는 서버 — 실패마다 어떻게 돌아오는지 보려고 만든다
import logging
import os

from mcp import MCPError
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import INVALID_REQUEST

import labkit

logger = logging.getLogger(__name__)

# 기록의 자세한 정도를 환경 변수로 바꿀 수 있게 했다. 평소에는 WARNING
mcp = MCPServer("hanbit-notices", log_level=os.environ.get("HANBIT_LOG", "WARNING"))


# ① 모델이 고칠 수 있는 실패
@mcp.tool()
def notice_title(notice_id: int) -> str:
    """공지 번호를 받아 제목을 돌려준다."""
    # 이 줄은 결과가 아니라 서버 기록(stderr)으로 간다
    logger.info("공지 %s번을 찾습니다", notice_id)
    for n in labkit.load_notices():
        if n["id"] == notice_id:
            return n["title"]
    # 모델이 번호를 고쳐 다시 부를 수 있다 → ToolError
    raise ToolError("공지 " + str(notice_id) + "번은 없습니다. 1 ~ 12 사이로 불러 주세요.")


# ② 미처 생각하지 못한 실패
@mcp.tool()
def average_length(team: str) -> float:
    """팀이 올린 공지 본문의 평균 글자 수를 돌려준다."""
    bodies = [n["body"] for n in labkit.load_notices() if n["team"] == team]
    # 일부러 남겨 둔 버그: 공지가 없는 팀이면 0 으로 나눈다
    return sum(len(b) for b in bodies) / len(bodies)


# ③ 요청 자체를 거절하는 실패
@mcp.tool()
def closed_board() -> str:
    """점검 중인 게시판을 읽는다(실습용으로 늘 거절한다)."""
    # 모델이 무엇을 바꿔도 풀리지 않는 거절 → MCPError
    raise MCPError(code=INVALID_REQUEST, message="게시판을 점검하고 있습니다.")


if __name__ == "__main__":
    mcp.run()
