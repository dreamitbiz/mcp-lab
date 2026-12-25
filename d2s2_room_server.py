# 한빛상사 회의실 안내 서버 — 결과의 모양을 Pydantic 모델로 약속한다
import sqlite3

from pydantic import BaseModel, Field

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

import labkit

# 서버 이름은 클라이언트가 연결할 때 받는다
mcp = MCPServer("hanbit-rooms", log_level="WARNING")

# 세 도구 모두 읽기만 하고, 회사 DB 라는 닫힌 자료만 본다 — 앱에 주는 힌트
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


# 돌려줄 값의 모양. 이 클래스가 그대로 출력 스키마가 된다
class Room(BaseModel):
    name: str = Field(description="회의실 이름")
    floor: int = Field(description="층")
    seats: int = Field(description="앉을 수 있는 사람 수")


def load_rooms() -> list[Room]:
    # 예제 DB 를 읽기 전용으로 연다(DB 연결은 3부에서 자세히 다룬다)
    con = sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)
    try:
        rows = con.execute("SELECT name, floor, seats FROM rooms ORDER BY seats").fetchall()
    finally:
        con.close()
    # 행을 Room 으로 바꾼다. 타입이 어긋나면 여기서 바로 드러난다
    return [Room(name=r[0], floor=r[1], seats=r[2]) for r in rows]


@mcp.tool(title="회의실 한 곳 보기", annotations=READ_ONLY)
def get_room(name: str) -> Room:
    """회의실 이름으로 층과 좌석 수를 돌려준다. 회의실 이름을 알 때 쓴다."""
    # 이름이 똑같은 회의실을 찾으면 그 객체를 그대로 돌려준다
    rooms = load_rooms()
    for room in rooms:
        if room.name == name:
            return room
    # 무엇이 틀렸고 어떻게 고치면 되는지를 함께 적는다
    names = ", ".join(r.name for r in rooms)
    raise ToolError("「" + name + "」 회의실은 없습니다. " + names + " 중에서 골라 다시 불러 주세요.")


@mcp.tool(title="인원에 맞는 회의실 찾기", annotations=READ_ONLY)
def find_rooms(people: int) -> list[Room]:
    """사람 수가 들어갈 수 있는 회의실을 작은 곳부터 모두 돌려준다."""
    # 맞는 곳이 없으면 빈 목록이 된다. 없음은 오류가 아니다
    return [room for room in load_rooms() if room.seats >= people]


# 사람이 읽을 글만 필요하면 구조화 출력을 끈다
@mcp.tool(title="회의실 안내문", annotations=READ_ONLY, structured_output=False)
def room_guide() -> str:
    """회의실 예약 규칙을 한 문장으로 돌려준다."""
    return "회의실은 한 번에 2시간까지 예약할 수 있습니다."


if __name__ == "__main__":
    mcp.run()
