# AI 앱에 붙일 한빛상사 서버 — 도구 · 리소스 · 프롬프트를 함께 담았다
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

import labkit

# 이름은 영문자 · 숫자 · 하이픈으로 짓는다. instructions 는 앱이 모델에게 전해 줄 수 있는 안내다
mcp = MCPServer(
    "hanbit",
    instructions="한빛상사 사내 공지를 다룹니다. 번호를 모르면 list_notices 를 먼저 부르세요.",
    log_level="WARNING",
)

# 읽기만 하는 도구라는 힌트. 앱이 참고할 뿐 보안 장치는 아니다
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


# 도구 둘 — 모델이 고른다
@mcp.tool(title="공지 목록", annotations=READ_ONLY)
def list_notices() -> list[str]:
    """공지 12건의 번호와 제목을 돌려준다."""
    return [str(n["id"]) + "번 " + n["title"] for n in labkit.load_notices()]


@mcp.tool(title="공지 한 건", annotations=READ_ONLY)
def get_notice(notice_id: int) -> str:
    """공지 번호로 제목과 본문을 돌려준다."""
    for n in labkit.load_notices():
        if n["id"] == notice_id:
            return n["title"] + "\n" + n["body"]
    # 없는 번호는 모델이 고쳐 부를 수 있게 알린다
    raise ToolError("공지 " + str(notice_id) + "번은 없습니다. list_notices 로 번호를 확인해 주세요.")


# 리소스 하나 — 앱이 고른다
@mcp.resource("hanbit://docs/leave", title="휴가 규정", mime_type="text/markdown")
def leave_rules() -> str:
    """한빛상사 휴가 규정 전문."""
    return (labkit.DOCS / "leave.md").read_text(encoding="utf-8")


# 프롬프트 하나 — 사용자가 고른다
@mcp.prompt(title="공지 쉽게 풀기")
def explain_notice(notice_id: str) -> str:
    """공지 한 건을 쉬운 말로 풀어 달라고 부탁한다."""
    return "공지 " + notice_id + "번을 찾아 신입 사원도 알 수 있게 쉬운 말로 풀어 주세요."


# AI 앱이 이 파일을 자식 프로세스로 띄운다 — 인자 없는 run() 은 stdio 다
if __name__ == "__main__":
    mcp.run()
