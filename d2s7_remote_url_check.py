# 원격 커넥터에 넣을 주소가 문서의 조건에 맞는지 미리 살피는 작은 점검표
import ipaddress
from urllib.parse import urlsplit

import labkit


def problems(url: str) -> list[str]:
    """주소의 글자만 보고 문서의 조건과 어긋나는 점을 모은다(접속은 하지 않는다)."""
    found = []
    parts = urlsplit(url)
    host = parts.hostname or ""
    # 조건 1: HTTPS 여야 한다
    if parts.scheme != "https":
        found.append("https 가 아님")
    # 조건 2: 표준 포트 443 이어야 한다. 다른 번호를 적으면 연결할 수 없다
    if parts.port not in (None, 443):
        found.append("표준 포트(443)가 아님")
    # 조건 3: 내 컴퓨터나 사설망 주소는 앱의 서버에서 닿지 않는다
    try:
        # 숫자 주소면 공개 주소인지 확인한다
        local = not ipaddress.ip_address(host).is_global
    except ValueError:
        # 이름으로 된 주소는 localhost 만 걸러 낸다
        local = host == "localhost"
    if local:
        found.append("인터넷에서 닿지 않는 주소")
    # 조건 4: 열쇠나 토큰을 주소에 싣지 않는다. 주소는 기록에 남는다
    if parts.query:
        found.append("주소에 질의가 붙음(토큰은 헤더로)")
    return found


async def main() -> None:
    # 앞의 셋은 일부러 어긋나게 쓴 주소다
    for url in [
        "http://127.0.0.1:8207/mcp",
        "https://mcp.example.com:8257/mcp",
        "https://mcp.example.com/mcp?token=reader-token",
        "https://mcp.example.com/mcp",
    ]:
        bad = problems(url)
        print(url)
        print("   →", "조건에 맞는 꼴" if not bad else " · ".join(bad))

    print("확인: 마지막 주소만 꼴이 맞습니다. 실제로 닿는지와 인증은 이 코드로 알 수 없습니다.")


if __name__ == "__main__":
    labkit.run(main)
