# 여섯 가지 토큰을 차례로 보내 본다
from mcp import Client
from mcp.client.oauth import AuthorizationRequiredError, BearerAuth

import labkit
from d3s2_token_server import mcp

# (설명, 토큰) — 표에 없는 토큰도 하나 섞는다
CASES = [
    ("읽기 토큰", "reader-token"),
    ("쓰기 토큰", "writer-token"),
    ("모르는 토큰", "nobody-token"),
    ("기한이 지난 토큰", "expired-token"),
    ("다른 서버용 토큰", "other-server-token"),
    ("범위가 모자란 토큰", "guest-token"),
]


async def try_token(url: str, label: str, token: str) -> None:
    # 한 번의 시도는 연결 하나로 끝난다
    print("== " + label + " (" + token + ")")
    try:
        async with Client(url, auth=BearerAuth(token)) as client:
            # 읽기 범위면 누구나 부를 수 있는 도구
            labkit.show("whoami", await client.call_tool("whoami", {}))
            # 쓰기 범위까지 있어야 하는 도구
            labkit.show("add_note", await client.call_tool("add_note", {"text": "회의실 열쇠 확인"}))
    except AuthorizationRequiredError as error:
        # 문 앞에서 거절되면 도구는 하나도 실행되지 않는다
        print("  연결 거절:", type(error).__name__, "-", error)


async def main() -> None:
    # 서버 하나를 띄워 두고 연결만 토큰마다 새로 한다
    with labkit.http_server("d3s2_token_server.py", 8302) as url:
        for label, token in CASES:
            await try_token(url, label, token)

    # 메모리 연결에는 HTTP 헤더가 없다 — 인증도 적용되지 않는다
    print("== 메모리 연결(토큰 없음)")
    async with Client(mcp) as client:
        labkit.show("whoami", await client.call_tool("whoami", {}))
        labkit.show("add_note", await client.call_tool("add_note", {"text": "시험"}))

    print("확인: 이 서버용으로 받은 유효한 토큰만 들어오고, 쓰기는 docs:write 가 있을 때만 됩니다.")


if __name__ == "__main__":
    labkit.run(main)
