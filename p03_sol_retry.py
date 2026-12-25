# 프로젝트 3 — 오류를 읽고 고쳐 부를 수 있는 공지 통계 서버
# 1부 7교시의 평균 도구에는 공지가 없는 팀에서 멈추는 버그가 있었다. 여기서는 그 실패를 도움말로 바꾼다.
from mcp import Client, MCPError
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import INVALID_REQUEST

import labkit

mcp = MCPServer("hanbit-notice-stats", log_level="WARNING")


def notices_of(team: str) -> list[dict]:
    """팀의 공지를 모은다. 없는 팀이면 고칠 방법을 적은 도구 오류를 낸다."""
    notices = labkit.load_notices()
    # 실제로 공지를 올린 팀만 고를 수 있는 값이 된다
    teams = sorted({n["team"] for n in notices})
    if team not in teams:
        # 모델이 읽고 고쳐 부를 수 있는 실패다 → ToolError
        raise ToolError("「" + team + "」 의 공지는 없습니다. 고를 수 있는 팀: " + ", ".join(teams))
    return [n for n in notices if n["team"] == team]


# ── 1. 도구 — 같은 확인을 함께 쓴다 ──
@mcp.tool()
def average_length(team: str) -> int:
    """팀이 올린 공지 본문의 평균 글자 수를 반올림해 돌려준다."""
    found = notices_of(team)
    # 공지가 한 건도 없는 팀은 위에서 걸러졌으니 0 으로 나눌 일이 없다
    return round(sum(len(n["body"]) for n in found) / len(found))


@mcp.tool()
def latest_title(team: str) -> str:
    """팀이 가장 최근에 올린 공지의 날짜와 제목을 돌려준다."""
    # 날짜가 연-월-일 순서라 글자로 비교해도 가장 최근 것을 찾는다
    last = max(notices_of(team), key=lambda n: n["date"])
    return last["date"] + " " + last["title"]


@mcp.tool()
def rebuild_index() -> str:
    """공지 색인을 다시 만든다(실습에서는 늘 점검 중이라 거절한다)."""
    # 모델이 무엇을 바꿔도 풀리지 않는 거절이다 → MCPError
    raise MCPError(code=INVALID_REQUEST, message="색인을 점검하고 있습니다.")


# ── 2. 부르는 쪽 — 실패의 종류에 따라 다르게 움직인다 ──
async def call(client: Client, name: str, args: dict) -> str:
    """도구를 부르고, 도구 오류면 한 번만 고쳐 부른다."""
    try:
        result = await client.call_tool(name, args)
    except MCPError as error:
        # 규약 오류는 고쳐 불러도 소용이 없으니 여기서 그만둔다
        return "그만둠 · " + str(error.code) + " · " + error.message
    if not result.is_error:
        return "성공 · " + labkit.text_of(result)
    # 실제 앱에서는 모델이 오류 글을 읽고 고친다. 실습은 목록의 마지막 팀을 고르는 것으로 흉내 낸다
    message = labkit.text_of(result)
    print("  받은 오류:", message)
    choices = message.split("고를 수 있는 팀: ")[1].split(", ")
    again = await client.call_tool(name, {"team": choices[-1]})
    return "고쳐 부름(" + choices[-1] + ") · " + labkit.text_of(again)


async def main() -> None:
    # 정상 · 없는 팀 두 가지 · 점검 중인 도구를 차례로 부른다
    cases = [
        ("average_length", {"team": "인사팀"}),
        ("average_length", {"team": "홍보팀"}),
        ("latest_title", {"team": "총무부"}),
        ("rebuild_index", {}),
    ]
    # 메모리 연결 — 서버 객체에 바로 붙는다
    async with Client(mcp) as client:
        for name, args in cases:
            print(name, args)
            print("  →", await call(client, name, args))

    print("확인: 없는 팀은 오류 글의 목록을 보고 고쳐 부르고, 점검 중인 도구는 다시 부르지 않습니다.")


if __name__ == "__main__":
    labkit.run(main)
