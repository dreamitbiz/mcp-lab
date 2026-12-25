# 한빛상사 공지 서버 — 돌려주는 값의 모양이 서로 다른 도구 세 개
import os

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import labkit

mcp = MCPServer("hanbit-notices", log_level="WARNING")


# 글자 하나를 돌려주는 도구
@mcp.tool()
def notice_title(notice_id: int) -> str:
    """공지 번호를 받아 제목을 돌려준다."""
    for n in labkit.load_notices():
        # 번호가 같은 공지를 찾으면 제목만 돌려준다
        if n["id"] == notice_id:
            return n["title"]
    # 실패는 return 이 아니라 raise 로 알린다
    raise ToolError("공지 " + str(notice_id) + "번은 없습니다.")


# 이름 붙은 값의 묶음을 돌려주는 도구
@mcp.tool()
def count_by_team() -> dict[str, int]:
    """팀마다 올린 공지 수를 돌려준다."""
    # 팀 이름 → 공지 수
    counts: dict[str, int] = {}
    for n in labkit.load_notices():
        counts[n["team"]] = counts.get(n["team"], 0) + 1
    return counts


# 서버 프로세스가 환경 변수를 받았는지 알려 주는 도구. 값은 내보내지 않고 유무만 말한다
@mcp.tool()
def has_notice_key() -> bool:
    """환경 변수 HANBIT_NOTICE_KEY 가 서버에 전달됐는지 알려 준다."""
    return "HANBIT_NOTICE_KEY" in os.environ


if __name__ == "__main__":
    mcp.run()
