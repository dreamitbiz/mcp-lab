# 서버가 바깥에 무엇을 내놓았는지 클라이언트의 눈으로 본다
from mcp import Client

import labkit
from d1s1_find_room_server import mcp


async def main() -> None:
    # 서버 객체를 그대로 넘기면 메모리 안에서 연결된다(프로세스도 포트도 없다)
    async with Client(mcp) as client:
        print("연결한 서버:", client.server_info.name)

        # 1) 무엇을 할 수 있는지 묻는다 — AI 앱도 이 목록을 받아 모델에게 보여 준다
        for tool in (await client.list_tools()).tools:
            # 이름은 함수 이름, 설명은 docstring, 필요한 값은 타입 힌트에서 온다
            print("도구 이름:", tool.name)
            print("도구 설명:", tool.description)
            print("필요한 값:", tool.input_schema["properties"])

        # 2) 도구를 불러 본다 — 실제 앱에서는 모델이 이 값을 정한다
        for people in (5, 12, 40):
            result = await client.call_tool("find_room", {"people": people})
            print(str(people) + "명 →", labkit.text_of(result))

    print("확인: 함수 이름 · 설명 문장 · 타입 힌트가 도구의 이름 · 설명 · 필요한 값으로 나왔습니다.")


if __name__ == "__main__":
    labkit.run(main)
