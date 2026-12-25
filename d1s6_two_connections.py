# 같은 부르는 코드를 메모리 연결과 stdio 연결에 똑같이 써 본다
from mcp import Client

import labkit
from d1s6_notice_server import mcp


async def ask(label: str, target) -> list:
    # target 만 다르고 나머지는 한 글자도 다르지 않다
    async with Client(target) as client:
        title = await client.call_tool("notice_title", {"notice_id": 5})
        counts = await client.call_tool("count_by_team", {})
        labkit.show(label + " 제목", title)
        labkit.show(label + " 팀별", counts)
        # 나중에 비교할 구조화 값만 돌려준다
        return [title.structured_content, counts.structured_content]


async def main() -> None:
    # 1) 메모리 — 서버 객체를 넘긴다. 빠르고, 코드를 고치며 확인할 때 좋다
    in_memory = await ask("메모리", mcp)

    # 2) stdio — 서버 파일을 새 프로세스로 띄운다. 실제로 쓰일 때와 같은 길이다
    over_stdio = await ask("stdio", labkit.stdio("d1s6_notice_server.py"))

    print("두 연결의 구조화 값이 같은가:", in_memory == over_stdio)
    print("확인: 연결 방법이 달라도 부르는 코드와 결과는 같습니다.")


if __name__ == "__main__":
    labkit.run(main)
