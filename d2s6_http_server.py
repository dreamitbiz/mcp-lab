# 한빛상사 공지 서버를 HTTP 로 띄운다 — 도구는 stdio 때와 같고 마지막 줄만 다르다
import logging

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import labkit

logger = logging.getLogger(__name__)

# 생성자에는 서버가 무엇인지만 적는다. 포트나 주소는 여기에 적지 않는다
mcp = MCPServer("hanbit-notices-http", log_level="WARNING")


@mcp.tool()
def get_notice(notice_id: int) -> str:
    """공지 번호로 한빛상사 공지 한 건의 제목과 본문을 돌려준다."""
    # 번호가 같은 공지를 찾으면 바로 돌려준다
    for n in labkit.load_notices():
        if n["id"] == notice_id:
            return n["title"] + "\n" + n["body"]
    # 기록은 stderr 로 간다. HTTP 에서도 print 대신 logging 을 쓴다
    logger.warning("없는 공지 번호: %s", notice_id)
    raise ToolError("공지 " + str(notice_id) + "번은 없습니다. 1 ~ 12 사이의 번호로 다시 불러 주세요.")


@mcp.tool()
def count_notices(team: str) -> int:
    """팀 이름으로 그 팀이 낸 공지의 건수를 돌려준다."""
    # 숫자 하나를 돌려주면 result 라는 칸으로 감싸여 나간다
    return sum(1 for n in labkit.load_notices() if n["team"] == team)


# 어떻게 띄울지는 run() 에 적는다. host 를 적지 않으면 127.0.0.1 로만 열린다
if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8206)
