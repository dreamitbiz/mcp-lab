# 결과의 세 칸(is_error · content · structured_content)을 순서대로 읽는 함수를 만든다
from mcp import Client

import labkit
from d1s6_notice_server import mcp


def read(result):
    # 1) 성공인지부터 본다 — 도구의 실패는 예외가 아니라 이 칸으로 온다
    if result.is_error:
        return "실패", labkit.text_of(result)
    # 2) 프로그램이 쓸 값은 구조화 칸에서 꺼낸다
    if result.structured_content is not None:
        return "값", result.structured_content
    # 3) 구조화 칸이 비어 있으면 글자를 읽는다
    return "글자", labkit.text_of(result)


async def main() -> None:
    async with Client(mcp) as client:
        # content 는 블록의 목록이다. 종류와 글자를 따로 본다
        result = await client.call_tool("notice_title", {"notice_id": 7})
        for block in result.content:
            print("블록 종류:", block.type, "· 글자:", block.text)

        # 문자열 하나는 result 라는 이름으로 감싸여 온다
        print(read(result))
        # 묶음(dict)은 감싸지 않고 그대로 온다
        print(read(await client.call_tool("count_by_team", {})))
        # 실패도 결과로 온다
        print(read(await client.call_tool("notice_title", {"notice_id": 77})))

    print("확인: 첫 값은 {'result': …} 로 감싸였고, 77번은 예외 없이 실패로 읽혔습니다.")


if __name__ == "__main__":
    labkit.run(main)
