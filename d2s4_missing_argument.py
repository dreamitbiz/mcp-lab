# 필수 칸을 비우거나 없는 틀을 고르면 — 프롬프트의 오류는 예외로 온다
from mcp import Client, MCPError

import labkit
from d2s4_prompts_server import mcp


async def main() -> None:
    # 이름표 · 틀 이름 · 채운 칸
    cases = [
        ("필수 칸이 빔", "summarize_notices", {}),
        ("없는 틀", "write_poem", {}),
        # 칸은 채웠지만 회사에 없는 팀 — 서버가 확인하지 않으면 빈 자료로 틀이 만들어진다
        ("없는 팀", "summarize_notices", {"team": "기획팀"}),
    ]
    async with Client(mcp) as client:
        for label, name, args in cases:
            try:
                got = await client.get_prompt(name, args)
                # 빈 줄 뒤가 공지 자료다. 몇 글자나 들어 있는지 센다
                material = got.messages[0].content.text.split("\n\n", 1)[1]
                print("[" + label + "] 메시지가 만들어짐 · 자료", len(material), "자")
            # 프롬프트에는 is_error 가 없으니 예외로 받는다
            except MCPError as e:
                print("[" + label + "]", e.error.code, "·", e.error.message)

    print("확인: 앞의 둘은 오류이고, 없는 팀은 자료 0자짜리 틀이 만들어집니다. 값 확인은 서버가 할 일입니다.")


if __name__ == "__main__":
    labkit.run(main)
