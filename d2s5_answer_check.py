# 되묻기에 네 가지로 답해 보고, 답할 수 없는 클라이언트도 확인한다
from mcp import Client, MCPError
from mcp.client import ClientRequestContext
from mcp.types import ElicitRequestParams, ElicitResult

import labkit
from d2s5_ask_server import mcp


def answer_with(result: ElicitResult):
    # 실제 앱이라면 여기서 사용자에게 양식을 보여 준다. 실습은 정해 둔 답을 돌려준다
    async def on_ask(context: ClientRequestContext, params: ElicitRequestParams) -> ElicitResult:
        print("  질문:", params.message, "· 받을 칸:", list(params.requested_schema["properties"]))
        return result
    return on_ask


async def main() -> None:
    # 1) 모델이 보는 인자에는 answer 가 없다
    async with Client(mcp) as client:
        # 이름으로 도구 하나를 고른다
        tool = next(t for t in (await client.list_tools()).tools if t.name == "cancel_reservation")
        print("입력 스키마의 칸:", list(tool.input_schema["properties"]))

    # 2) 답을 바꿔 가며 1번 예약을 취소해 본다. 마지막에만 실제로 취소된다
    answers = [
        ("거절", ElicitResult(action="decline")),
        ("닫기", ElicitResult(action="cancel")),
        ("수락 · ok 꺼짐", ElicitResult(action="accept", content={"ok": False})),
        ("수락 · ok 켜짐", ElicitResult(action="accept", content={"ok": True})),
    ]
    for label, reply in answers:
        # 콜백을 주면 「되묻기를 받을 수 있다」고 서버에 알리는 셈이다
        async with Client(mcp, elicitation_callback=answer_with(reply)) as client:
            print("[" + label + "]")
            # 질문에 답하고 다시 부르는 일은 Client 가 알아서 한다
            result = await client.call_tool("cancel_reservation", {"reservation_id": 1})
            print("  결과:", labkit.text_of(result))

    # 3) 이미 없는 예약 — 질문 없이 바로 오류
    async with Client(mcp, elicitation_callback=answer_with(answers[3][1])) as client:
        labkit.show("같은 번호 다시", await client.call_tool("cancel_reservation", {"reservation_id": 1}))

    # 4) 콜백이 없는 클라이언트 — 물어볼 길이 없어 호출이 실패한다
    async with Client(mcp) as client:
        try:
            await client.call_tool("cancel_reservation", {"reservation_id": 2})
        # 거절 결과가 아니라 예외가 난다. 예약 2번은 그대로 남는다
        except MCPError as e:
            print("[콜백 없음] MCPError:", e.error.message)

    print("확인: 수락하고 ok 를 켠 경우에만 취소되고, 콜백이 없으면 도구가 실행되지 않습니다.")


if __name__ == "__main__":
    labkit.run(main)
