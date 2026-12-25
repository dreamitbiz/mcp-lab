# 도구를 불러 결과를 JSON 으로 펼친다 — Inspector CLI 의 tools/call 과 나란히 읽는다
import json

from mcp import Client

import labkit


async def main() -> None:
    # 차례로 불러 볼 도구와 인자. 마지막 줄은 일부러 없는 번호를 넣었다
    calls = [
        ("get_notice", {"notice_id": 10}),
        ("list_notices", {"team": "총무팀", "limit": 2}),
        ("get_notice", {"notice_id": 99}),
    ]
    # 한 연결로 세 번을 잇달아 부른다
    async with Client(labkit.stdio("d1s5_two_tools_server.py")) as client:
        for name, args in calls:
            # 도구가 실패해도 예외가 아니라 결과로 온다
            result = await client.call_tool(name, args)
            # 규격의 이름으로 필요한 칸만 뽑는다
            out = {
                "content": [{"type": b.type, "text": b.text} for b in result.content],
                "structuredContent": result.structured_content,
                "isError": result.is_error,
            }
            # 보낸 값과 돌아온 결과를 위아래로 붙여 읽는다
            print("▶", name, json.dumps(args, ensure_ascii=False))
            print(json.dumps(out, ensure_ascii=False))

    print("확인: 목록을 돌려준 도구는 content 가 여러 칸이고, 없는 번호는 isError 가 true 입니다.")


if __name__ == "__main__":
    labkit.run(main)
