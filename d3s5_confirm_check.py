# 읽기 토큰 · 쓰기 토큰, 거절 · 수락을 차례로 겪어 본다
from mcp import Client, MCPError
from mcp.client import ClientRequestContext
from mcp.client.oauth import BearerAuth
from mcp.types import ElicitRequestParams, ElicitResult

import labkit

asked: list[str] = []  # 사람에게 실제로 물은 말을 모아 둔다


def person(action: str, ok: bool = False):
    """사람 대신 정해진 답을 하는 콜백을 만든다."""
    async def reply(context: ClientRequestContext, params: ElicitRequestParams) -> ElicitResult:
        asked.append(params.message)
        if action == "accept":
            return ElicitResult(action="accept", content={"ok": ok})
        return ElicitResult(action=action)
    return reply


async def cancel(url: str, label: str, token: str, callback) -> None:
    before = len(asked)
    async with Client(url, auth=BearerAuth(token), elicitation_callback=callback) as client:
        try:
            result = await client.call_tool("cancel_booking", {"booking_id": 1})
            text = labkit.text_of(result)
        except MCPError as error:
            # 되묻기를 할 줄 모르는 클라이언트는 여기로 온다(규약 오류)
            text = type(error).__name__ + ": " + str(error).split(" required by")[0]
        # 거절된 뒤에도 예약이 그대로인지 목록으로 확인한다
        left = await client.call_tool("list_bookings", {"day": "2026-12-15"})
        print("[" + label + "]", "물은 횟수", len(asked) - before)
        print("   ", text)
        print("    남은 예약:", [b["id"] for b in left.structured_content["result"]])


async def main() -> None:
    with labkit.http_server("d3s5_rooms_server.py", 8305) as url:
        # 1) 쓰기 범위가 없으면 묻는 단계까지 가지 않는다
        await cancel(url, "읽기 토큰", "reader-token", person("accept", True))
        # 2) 범위가 있어도 사람이 거절하면 그대로다
        await cancel(url, "쓰기 토큰 · 거절", "writer-token", person("decline"))
        # 3) 양식은 보냈지만 「아니요」인 경우
        await cancel(url, "쓰기 토큰 · 아니요", "writer-token", person("accept", False))
        # 4) 되묻기를 할 줄 모르는 클라이언트는 실행하지 못한다
        await cancel(url, "되묻기 없음", "writer-token", None)
        # 5) 범위도 있고 사람도 수락했을 때만 바뀐다
        await cancel(url, "쓰기 토큰 · 수락", "writer-token", person("accept", True))
        # 6) 같은 일을 다시 시키면 없는 번호라고 알린다
        await cancel(url, "다시 한 번", "writer-token", person("accept", True))

    print("사람에게 보인 말:", asked[0])
    print("확인: 쓰기 범위와 사람의 수락이 모두 있을 때만 예약 1번이 사라졌습니다.")


if __name__ == "__main__":
    labkit.run(main)
