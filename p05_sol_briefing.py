# 프로젝트 5 — 빈 자료로는 만들지 않는 공지 브리핑 프롬프트
# 2부 4교시에서는 없는 팀을 골라도 자료 0자짜리 틀이 만들어졌다. 여기서는 만들기 전에 확인한다.
import json
from typing import Annotated

from pydantic import Field

from mcp import Client, MCPError
from mcp.server import MCPServer
from mcp.server.mcpserver import Message, UserMessage
from mcp.types import INVALID_PARAMS, EmbeddedResource, TextResourceContents

import labkit

mcp = MCPServer("hanbit-briefing", log_level="WARNING")

# 프롬프트의 인자에는 스키마가 없다. 고를 수 있는 값은 서버가 표로 들고 있다가 직접 확인한다
READERS = {
    "신입": "처음 듣는 사람도 알 수 있게 낱말을 풀어서",
    "팀장": "결정하거나 챙길 일부터 먼저",
}


def pick(team: str, month: str) -> list[dict]:
    """팀과 달(2026-12 꼴)로 공지를 고른다. 전체는 모든 팀을 뜻한다."""
    return [n for n in labkit.load_notices()
            if (team == "전체" or n["team"] == team) and n["date"].startswith(month + "-")]


# ── 1. 붙일 자료 — 같은 글을 리소스로도 읽을 수 있다 ──
@mcp.resource("hanbit://briefing/{team}/{month}", mime_type="application/json")
def material(team: str, month: str) -> str:
    """브리핑에 붙일 공지 묶음."""
    # 브리핑에 필요한 칸만 붙인다. 공지 번호는 뺀다
    rows = [{"날짜": n["date"], "제목": n["title"], "본문": n["body"]} for n in pick(team, month)]
    return json.dumps(rows, ensure_ascii=False)


# ── 2. 프롬프트 — 확인 → 자료 → 부탁 ──
@mcp.prompt(title="공지 브리핑")
def notice_briefing(
    month: Annotated[str, Field(description="브리핑할 달. 예: 2026-12")],
    team: Annotated[str, Field(description="공지를 낸 팀. 비우면 전체")] = "전체",
    reader: Annotated[str, Field(description="읽는 사람. 신입 또는 팀장")] = "신입",
) -> list[Message]:
    """한 달 공지를 읽는 사람에게 맞춰 브리핑해 달라고 부탁한다."""
    if reader not in READERS:
        raise MCPError(code=INVALID_PARAMS, message="reader 는 " + " · ".join(READERS) + " 가운데 하나입니다.")
    if not pick(team, month):
        # 자료가 없는데 부탁만 보내면 모델이 내용을 지어낼 수 있다
        raise MCPError(code=INVALID_PARAMS, message=month + " 에 " + team + " 공지가 없습니다. 달과 팀을 확인해 주세요.")
    # 붙인 자료에 주소를 적어 두면 어디서 온 글인지 남는다
    uri = "hanbit://briefing/" + team + "/" + month
    attached = TextResourceContents(uri=uri, mime_type="application/json", text=material(team, month))
    ask = ("위 공지만 근거로 브리핑을 써 주세요. " + READERS[reader] + " 적어 주세요. "
           "날짜는 그대로 남기고, 공지에 없는 내용은 덧붙이지 말아 주세요.")
    # 자료와 부탁을 다른 메시지로 나누면 어디까지가 자료인지 분명하다
    return [UserMessage(EmbeddedResource(resource=attached)), UserMessage(ask)]


# ── 3. 확인 — 만들어지는 경우와 거절되는 경우 ──
async def main() -> None:
    # 앞의 둘은 만들어지고, 뒤의 둘은 거절되어야 한다
    cases = [
        {"month": "2026-12"},
        {"month": "2026-11", "team": "총무팀", "reader": "팀장"},
        {"month": "2026-12", "team": "기획팀"},
        {"month": "2026-12", "reader": "사장"},
    ]
    async with Client(mcp) as client:
        # 메뉴에 실릴 정보 — 필수 칸은 month 하나다
        prompt = (await client.list_prompts()).prompts[0]
        print("메뉴:", prompt.title, "·", [(a.name, a.required) for a in prompt.arguments])
        for args in cases:
            try:
                messages = (await client.get_prompt("notice_briefing", args)).messages
            # 프롬프트의 오류는 결과가 아니라 예외로 온다
            except MCPError as error:
                print("거절", error.code, "|", error.message)
                continue
            # 첫 메시지는 붙인 자료, 둘째 메시지는 부탁이다
            rows = json.loads(messages[0].content.resource.text)
            print("만듦 | 메시지", len(messages), "개 · 공지", len(rows), "건 |", messages[1].content.text[:48])

    print("확인: 앞의 두 경우만 메시지가 만들어지고, 없는 팀과 없는 독자는 -32602 로 거절됩니다.")


if __name__ == "__main__":
    labkit.run(main)
