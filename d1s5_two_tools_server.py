# 점검해 볼 서버 — 도구 두 개. 하나는 값이 꼭 필요하고 하나는 없어도 된다
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import labkit

mcp = MCPServer("hanbit-notices", log_level="WARNING")


# notice_id 에는 기본값이 없다 → 스키마의 required 에 들어간다
@mcp.tool()
def get_notice(notice_id: int) -> str:
    """공지 번호로 공지 한 건의 제목과 본문을 돌려준다."""
    for n in labkit.load_notices():
        if n["id"] == notice_id:
            return n["title"] + "\n" + n["body"]
    raise ToolError("공지 " + str(notice_id) + "번은 없습니다.")


# limit 에는 기본값이 있다 → required 에서 빠지고 default 로 적힌다
@mcp.tool()
def list_notices(team: str, limit: int = 3) -> list[str]:
    """팀 이름으로 공지 제목을 최근 것부터 돌려준다."""
    # 이름이 정확히 같은 팀의 공지만 남긴다
    rows = [n for n in labkit.load_notices() if n["team"] == team]
    # 자료는 오래된 순서라 뒤집어서 앞에서 limit 개만 고른다
    return [str(n["id"]) + "번 " + n["title"] for n in reversed(rows)][:limit]


if __name__ == "__main__":
    mcp.run()
