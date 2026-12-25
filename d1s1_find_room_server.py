# 한빛상사 회의실 서버 — 도구가 하나뿐인 가장 작은 MCP 서버
# 한빛상사는 학습용으로 지어낸 회사이고 회의실 이름과 자리 수도 지어낸 값이다
from mcp.server import MCPServer

# 회의실 이름과 앉을 수 있는 사람 수. 작은 방부터 적어 둔다
ROOMS = [("누리", 4), ("가람", 6), ("솔", 10), ("마루", 16)]

# 서버를 하나 만든다. 이름은 연결한 쪽에 그대로 전달된다
mcp = MCPServer("hanbit-rooms", log_level="WARNING")


# 바로 아래 한 줄이 평범한 함수를 「AI 앱이 부를 수 있는 도구」로 바꾼다
@mcp.tool()
def find_room(people: int) -> str:
    """사람 수를 받아 모두 앉을 수 있는 가장 작은 회의실을 알려 준다."""
    for name, seats in ROOMS:
        if seats >= people:
            return name + " 회의실(" + str(seats) + "명)"
    return "모두 앉을 수 있는 회의실이 없습니다."


# 이 파일을 직접 실행했을 때만 서버로 돈다(다른 파일이 import 할 때는 돌지 않는다)
if __name__ == "__main__":
    mcp.run()
