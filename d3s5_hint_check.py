# 도구 주석(annotations)은 알림일 뿐, 막는 일은 서버 코드가 한다
from mcp import Client

import labkit
from d3s5_rooms_server import BOOKINGS, mcp


async def main() -> None:
    # 메모리 연결에는 토큰이 없다. 그래서 쓰기 도구는 범위 검사에서 멈춰야 한다
    async with Client(mcp) as client:
        for tool in (await client.list_tools()).tools:
            hints = tool.annotations
            print(tool.name)
            print("    읽기만 하나:", hints.read_only_hint, "· 지우거나 덮어쓰나:", hints.destructive_hint)
            # 되묻기로 채우는 answer 는 모델이 보는 입력 칸에 없다
            print("    입력 칸:", list(tool.input_schema["properties"]))

        # 주석은 클라이언트에게 주는 정보다. 서버는 주석과 상관없이 직접 검사한다
        before = len(BOOKINGS)
        # destructive 표시가 있어도 서버가 알아서 막아 주지는 않는다
        labkit.show("토큰 없이 취소", await client.call_tool("cancel_booking", {"booking_id": 2}))
        print("예약 수:", before, "→", len(BOOKINGS))

    print("확인: 주석은 그대로 전달되지만, 취소를 막은 것은 도구 안의 범위 검사입니다.")


if __name__ == "__main__":
    labkit.run(main)
