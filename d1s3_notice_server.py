# 한빛상사 공지 서버 — 손으로 쓴 메시지를 받아 볼 상대
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import labkit

mcp = MCPServer("hanbit-notices", instructions="공지를 번호로 찾습니다.", log_level="WARNING")


# 도구 하나면 충분하다 — 이번에는 코드보다 오가는 메시지를 본다
@mcp.tool()
def notice_title(notice_id: int) -> str:
    """공지 번호를 받아 제목을 돌려준다."""
    for n in labkit.load_notices():
        if n["id"] == notice_id:
            return n["title"]
    # 도구 안에서 실패를 알린다 — 메시지에서는 result 안의 isError 로 보인다
    raise ToolError("공지 " + str(notice_id) + "번은 없습니다.")


# stdio 로 돈다 — stdin 에서 한 줄 읽고 stdout 에 한 줄 쓴다
if __name__ == "__main__":
    mcp.run()
