# 한빛상사 회의실 서버 — 두 번째 서버. 공지 서버와 서로 모른다
from mcp.server import MCPServer

# 회의실 이름 → 층(지어낸 값)
FLOORS = {"가람": 3, "솔": 3, "누리": 4, "마루": 4}

mcp = MCPServer("hanbit-rooms", log_level="WARNING")


# 이 서버가 내놓는 것은 도구 하나뿐이다
@mcp.tool()
def room_floor(name: str) -> str:
    """회의실 이름을 받아 몇 층에 있는지 알려 준다."""
    if name not in FLOORS:
        return "그런 회의실은 없습니다."
    return name + " 회의실은 " + str(FLOORS[name]) + "층입니다."


if __name__ == "__main__":
    mcp.run()
