# 한빛상사 공지 서버 — 도구 · 리소스 · 프롬프트를 하나씩 내놓는다
# 세 가지를 자세히 만드는 법은 2부에서 다룬다. 여기서는 「서버가 자기를 소개하는 말」을 본다
from mcp.server import MCPServer

import labkit

# instructions 는 이 서버를 잘 쓰는 법을 적은 안내문이다(선택)
mcp = MCPServer(
    "hanbit-notices",
    instructions="한빛상사 공지를 찾을 때 씁니다. 번호를 모르면 latest_notice 부터 부르세요.",
    log_level="WARNING",
)


# 도구 — 모델이 부를지 말지를 정한다
@mcp.tool()
def latest_notice() -> str:
    """가장 최근 공지 한 건의 번호와 제목을 돌려준다."""
    n = labkit.load_notices()[-1]
    return str(n["id"]) + "번 " + n["title"]


# 리소스 — 앱이 골라서 읽는 자료
@mcp.resource("hanbit://notice-teams")
def notice_teams() -> str:
    """공지를 올리는 팀 이름 목록."""
    return ", ".join(sorted({n["team"] for n in labkit.load_notices()}))


# 프롬프트 — 사용자가 고르는 글 틀
@mcp.prompt()
def summarize_notice(text: str) -> str:
    """공지 글을 한 문장으로 줄여 달라고 부탁하는 틀."""
    return "아래 공지를 한 문장으로 줄여 주세요.\n\n" + text


if __name__ == "__main__":
    mcp.run()
