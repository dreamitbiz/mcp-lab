# 출력 스키마 · 구조화 결과 · 주석을 클라이언트에서 읽는다
import json

from mcp import Client

import labkit
from d2s2_room_server import mcp


async def main() -> None:
    async with Client(mcp) as client:
        # 1) 목록에 실린 약속 — 제목 · 주석 · 출력 스키마
        for tool in (await client.list_tools()).tools:
            print(tool.name, "· 제목:", tool.title, "· 읽기 전용 힌트:", tool.annotations.read_only_hint)
            if tool.output_schema is None:
                print("  출력 스키마: 없음")
            else:
                print("  출력 스키마의 칸:", list(tool.output_schema["properties"]))

        # 2) 객체 하나 — 모델의 칸이 그대로 실린다
        one = await client.call_tool("get_room", {"name": "가람"})
        labkit.show("한 곳", one)

        # 3) 목록 — result 라는 칸으로 감싸이고, 글자는 항목마다 한 덩어리씩 온다
        many = await client.call_tool("find_rooms", {"people": 8})
        print("[8명] 글자 덩어리:", len(many.content), "개")
        print("  구조화:", json.dumps(many.structured_content, ensure_ascii=False))
        # 앱의 코드는 글을 해석하지 않고 값을 바로 꺼내 쓴다
        print("  좌석 합계:", sum(r["seats"] for r in many.structured_content["result"]))

        # 4) 빈 목록과 오류는 다르다 — 앞은 성공, 뒤는 is_error
        none = await client.call_tool("find_rooms", {"people": 50})
        print("[50명] is_error =", none.is_error, "· 구조화:", none.structured_content)
        labkit.show("없는 이름", await client.call_tool("get_room", {"name": "바다"}))

        # 5) 구조화 출력을 끈 도구
        guide = await client.call_tool("room_guide", {})
        print("[안내문]", labkit.text_of(guide), "· 구조화:", guide.structured_content)

    print("확인: 같은 값이 글자와 구조화 두 군데로 오고, 빈 목록은 성공 · 없는 이름은 오류입니다.")


if __name__ == "__main__":
    labkit.run(main)
