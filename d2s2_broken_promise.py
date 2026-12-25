# 출력 스키마와 다른 값을 돌려주면 어떻게 되는지 본다
import logging

from pydantic import BaseModel

from mcp import Client
from mcp.server import MCPServer

import labkit

demo = MCPServer("broken-promise", log_level="WARNING")
# 이 실습은 일부러 오류를 낸다. 서버 기록이 화면을 덮지 않게 끈다(실제 서버에서는 끄지 않는다)
logging.disable(logging.CRITICAL)


class Room(BaseModel):
    name: str
    seats: int


# 바깥 시스템이 준 자료라고 치자. 두 번째 자료에는 seats 가 빠져 있다
UPSTREAM = {"가람": {"name": "가람", "seats": 6}, "솔": {"name": "솔"}}


@demo.tool()
def get_room(name: str) -> Room:
    """회의실의 좌석 수를 돌려준다."""
    # dict 를 돌려줘도 된다 — SDK 가 Room 의 모양과 맞는지 확인한다
    return UPSTREAM[name]


async def main() -> None:
    # 메모리 연결로 같은 도구를 두 번 부른다
    async with Client(demo) as client:
        # 약속을 지킨 값
        labkit.show("가람", await client.call_tool("get_room", {"name": "가람"}))
        # 약속을 어긴 값 — 반쪽짜리 자료 대신 오류가 간다
        labkit.show("솔", await client.call_tool("get_room", {"name": "솔"}))

    print("확인: 칸이 빠진 결과는 클라이언트에 가지 않고 오류로 바뀝니다.")


if __name__ == "__main__":
    labkit.run(main)
