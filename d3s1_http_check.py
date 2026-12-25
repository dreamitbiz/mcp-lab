# 토큰 없는 요청이 어떤 답을 받는지 HTTP 그대로 본다
import json
import urllib.error
import urllib.request

from mcp import Client
from mcp.client.oauth import BearerAuth

import labkit


def ask(url: str, body: dict | None = None) -> None:
    """내 컴퓨터 안의 주소에 요청을 보내고 상태 · 헤더 · 본문을 출력한다."""
    # 본문이 있으면 POST, 없으면 GET 이 된다
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    request = urllib.request.Request(url, data=data, headers=headers)
    # 바깥으로 나가지 않는다. 주소는 언제나 127.0.0.1 이다
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            print("  상태:", response.status)
            print("  본문:", response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        # 401 은 urllib 에서 예외로 온다. 읽을 것은 상태 · 안내 헤더 · 본문
        print("  상태:", error.code)
        print("  WWW-Authenticate:", error.headers.get("WWW-Authenticate"))
        print("  본문:", error.read().decode("utf-8"))


async def main() -> None:
    # 서버를 잠깐 띄웠다가 블록이 끝나면 끈다
    with labkit.http_server("d3s1_token_server.py", 8301) as url:
        # 1) 토큰 없이 도구 목록을 달라고 해 본다
        print("[토큰 없이 POST]")
        ask(url, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})

        # 2) 401 이 가리킨 안내 문서를 읽는다(SDK 가 만들어 둔 주소)
        print("[안내 문서 GET]")
        ask(url.replace("/mcp", "/.well-known/oauth-protected-resource/mcp"))

        # 3) 토큰을 실은 클라이언트는 그대로 도구를 쓴다
        async with Client(url, auth=BearerAuth("reader-token")) as client:
            labkit.show("토큰 있음", await client.call_tool("team_notices", {"team": "인사팀"}))

    print("확인: 토큰이 없으면 401 과 안내 문서 주소만 받고, 토큰이 있으면 공지 제목을 받습니다.")


if __name__ == "__main__":
    labkit.run(main)
