# 한빛상사 공지 서버 1판 — 공지 번호를 받아 한 건을 돌려준다
import logging

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import labkit

# 기록은 logging 으로 남긴다. stdio 서버에서 print 를 쓰면 통신선에 글자가 섞인다
logger = logging.getLogger(__name__)

# ① 서버를 만든다
mcp = MCPServer("hanbit-notices", log_level="WARNING")


# ② 도구를 붙인다 — 괄호까지 적는다
@mcp.tool()
def get_notice(notice_id: int) -> str:
    """공지 번호로 한빛상사 공지 한 건의 날짜 · 제목 · 본문을 돌려준다."""
    logger.info("공지 %s번을 찾습니다", notice_id)
    for n in labkit.load_notices():
        if n["id"] == notice_id:
            return n["date"] + " " + n["title"] + "\n" + n["body"]
    # 없는 번호는 어떻게 고치면 되는지까지 알려 준다
    raise ToolError("공지 " + str(notice_id) + "번은 없습니다. 1 ~ 12 사이의 번호로 불러 주세요.")


# ③ 서버를 켠다 — 인자가 없으면 stdio 로 돈다
if __name__ == "__main__":
    mcp.run()
