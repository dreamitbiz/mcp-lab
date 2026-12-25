# 배포 전 점검표 — 컴퓨터가 확인할 수 있는 항목은 실제로 불러서 채운다
import json
import re
import urllib.error
import urllib.request

from mcp import Client
from mcp.client.oauth import BearerAuth

import labkit

# (통과했는지, 항목 이름)을 모아 마지막에 센다
results: list[tuple[bool, str]] = []
# 사람이 판단하거나 배포한 곳에서 확인할 항목
BY_HAND = ["실습용 토큰 표를 인가 서버 토큰 검증으로 바꾸었다", "공개 주소가 HTTPS 이고 resource 가 그 주소와 같다",
           "transport_security 에 실제 호스트 이름을 적었다", "호출 횟수 제한과 시간 한도를 두었다",
           "기록에 토큰 · 개인 정보가 없다"]


def mark(ok: bool, label: str) -> None:
    results.append((ok, label))
    print(("✓ " if ok else "✗ ") + label)


def http(url: str, headers: dict | None = None, post: bool = True) -> tuple[int, str]:
    """내 컴퓨터의 서버에 요청 하나를 보내고 상태와 본문을 돌려준다."""
    data = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode() if post else None
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.read().decode()
    # 4xx 도 결과이므로 예외에서 상태를 꺼낸다
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


async def main() -> None:
    with labkit.http_server("d3s7_hanbit_server.py", 8307) as url:
        # 1) 문 앞 — 토큰과 호스트 이름
        mark(http(url)[0] == 401, "토큰이 없으면 401")
        mark(http(url, {"Authorization": "Bearer other-server-token"})[0] == 401, "다른 서버용 토큰이면 401")
        # 로그인할 곳을 알리는 문서는 토큰 없이 읽힌다
        meta = json.loads(http(url.replace("/mcp", "/.well-known/oauth-protected-resource/mcp"), post=False)[1])
        mark(meta["resource"] == url, "안내 문서의 resource 가 접속 주소와 같음")
        status, body = http(url, {"Host": "mcp.example.com", "Authorization": "Bearer reader-token"})
        mark(status == 421, "허용하지 않은 호스트 이름이면 421 (" + body.strip() + ")")

        async with Client(url, auth=BearerAuth("reader-token")) as client:
            tools = (await client.list_tools()).tools
            # 2) 도구 정의 — 이름 규칙 · 설명 · 읽기 쓰기 표시
            mark(all(re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", t.name) for t in tools), "도구 이름이 규칙에 맞고 64자 이하")
            mark(all(t.description and len(t.description) <= 200 for t in tools), "모든 도구에 짧은 설명이 있음")
            mark(all(t.annotations and t.annotations.read_only_hint is not None for t in tools), "읽기 · 쓰기 표시가 있음")
            # 3) 자료 — 폴더 밖 · 급여 칸 · 결과 크기
            # 비공개 파일의 표식이 돌아오면 실패다
            outside = await client.call_tool("read_doc", {"doc": "../private/hr_memo.md"})
            mark(outside.is_error and "PRIVATE-MEMO-7Q2" not in labkit.text_of(outside), "폴더 밖 문서를 거절함")
            # 내보내는 칸 이름을 출력 스키마에서 찾는다
            schemas = json.dumps([t.output_schema for t in tools])
            mark(not re.search("salary|manwon|email", schemas), "출력 스키마에 급여 · 메일 칸이 없음")
            staff = await client.call_tool("find_staff", {"team": "개발팀"})
            mark(len(labkit.text_of(staff)) <= 2000, "사원 조회 결과가 2,000자 이하")
            # 4) 쓰기 — 읽기 토큰으로는 바꿀 수 없다
            denied = await client.call_tool("cancel_booking", {"booking_id": 1})
            mark(denied.is_error and "hanbit:write" in labkit.text_of(denied), "읽기 토큰의 취소 요청을 거절함")

    print("-- 사람이 확인할 항목")
    for item in BY_HAND:
        print("□ " + item)
    # 자동 점검이 모두 통과해도 아래 다섯 항목은 남는다
    passed = sum(ok for ok, _ in results)
    print("확인: 자동 점검 " + str(len(results)) + "개 가운데 " + str(passed) + "개 통과, 손으로 볼 항목 " + str(len(BY_HAND)) + "개가 남았습니다.")


if __name__ == "__main__":
    labkit.run(main)
