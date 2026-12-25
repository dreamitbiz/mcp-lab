# 한빛상사 프롬프트 서버 — 사용자가 메뉴에서 고르는 틀 두 개
from typing import Annotated

from pydantic import Field

from mcp.server import MCPServer
from mcp.server.mcpserver import AssistantMessage, Message, UserMessage
from mcp.types import EmbeddedResource, TextResourceContents

import labkit

# 서버 이름은 클라이언트가 연결할 때 받는다
mcp = MCPServer("hanbit-prompts", log_level="WARNING")


# 휴가 규정은 리소스로도 내놓는다 — 아래 프롬프트가 같은 글을 붙인다
@mcp.resource("hanbit://docs/leave", title="휴가 규정", mime_type="text/markdown")
def leave_rules() -> str:
    """한빛상사 휴가 규정 전문."""
    return (labkit.DOCS / "leave.md").read_text(encoding="utf-8")


# 틀 1: 글자를 돌려주면 user 메시지 하나가 된다
@mcp.prompt(title="팀 공지 요약")
def summarize_notices(
    team: Annotated[str, Field(description="공지를 낸 팀. 예: 총무팀")],
    length: Annotated[str, Field(description="요약의 길이. 예: 세 문장")] = "세 문장",
) -> str:
    """고른 팀의 공지를 모아 짧게 요약해 달라고 부탁한다."""
    # 팀 이름이 똑같은 공지만 모은다
    picked = [n for n in labkit.load_notices() if n["team"] == team]
    lines = [n["date"] + " " + n["title"] + ": " + n["body"] for n in picked]
    # 부탁(무엇을 · 얼마나 · 조건)과 자료를 빈 줄로 나눈다
    ask = "아래는 " + team + " 공지입니다. " + length + "으로 요약해 주세요. 날짜는 그대로 남겨 주세요."
    return ask + "\n\n" + "\n".join(lines)


# 틀 2: 메시지의 list 를 돌려주면 여러 턴이 된다
@mcp.prompt(title="휴가 문의 답변")
def answer_leave_question(
    question: Annotated[str, Field(description="사원이 보낸 휴가 질문")],
) -> list[Message]:
    """휴가 규정을 붙이고, 규정에 있는 내용만으로 답변 초안을 써 달라고 부탁한다."""
    # 규정은 문장에 이어 붙이지 않고 리소스 덩어리로 붙인다
    rules = TextResourceContents(uri="hanbit://docs/leave", mime_type="text/markdown", text=leave_rules())
    return [
        UserMessage(EmbeddedResource(resource=rules)),
        UserMessage("위 규정에 있는 내용만으로 답변 초안을 써 주세요. 규정에 없으면 없다고 적어 주세요.\n질문: " + question),
        # 답의 첫머리를 미리 놓아 이어질 답의 방향을 잡는다
        AssistantMessage("휴가 규정에서 해당하는 절을 먼저 찾겠습니다."),
    ]


if __name__ == "__main__":
    mcp.run()
