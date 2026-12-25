# 거절된 토큰이 받는 HTTP 상태와 안내 헤더를 읽는다
import json
import urllib.error
import urllib.request

from mcp import Client
from mcp.client.oauth import BearerAuth

import labkit

# 토큰 때문에 거절되는 네 가지만 본다
REJECTED = ["nobody-token", "expired-token", "other-server-token", "guest-token"]
BODY = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode("utf-8")


def post(url: str, token: str) -> None:
    # 토큰은 주소가 아니라 Authorization 헤더에만 싣는다
    headers = {"Content-Type": "application/json", "Authorization": "Bearer " + token}
    # 도구는 실행되지 않는다. 문 앞의 검사만 본다
    request = urllib.request.Request(url, data=BODY, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            print(token, "→", response.status)
    except urllib.error.HTTPError as error:
        print(token, "→", error.code)
        # 안내 헤더는 쉼표로 이어져 있어 한 조각씩 줄을 바꿔 본다
        for piece in (error.headers.get("WWW-Authenticate") or "").split(", "):
            print("    " + piece)


async def main() -> None:
    # 서버 하나에 네 토큰을 차례로 보낸다
    with labkit.http_server("d3s2_token_server.py", 8302) as url:
        for token in REJECTED:
            post(url, token)
        # 서버가 살아 있는지 옳은 토큰으로 끝에 한 번 확인한다
        async with Client(url, auth=BearerAuth("reader-token")) as client:
            print("옳은 토큰의 도구 수:", len((await client.list_tools()).tools))

    print("확인: 토큰 자체가 틀리면 401, 토큰은 맞지만 범위가 모자라면 403 입니다.")


if __name__ == "__main__":
    labkit.run(main)
