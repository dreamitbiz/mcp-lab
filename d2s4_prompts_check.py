# 프롬프트 목록을 받고 인자를 채워 메시지를 받는다
from mcp import Client

import labkit
from d2s4_prompts_server import mcp


async def main() -> None:
    # 메모리 연결 — AI 앱이 할 일을 클라이언트 코드로 흉내 낸다
    async with Client(mcp) as client:
        # 1) 메뉴에 실릴 정보 — 이름 · 제목 · 인자(스키마가 아니라 이름 붙은 칸의 목록)
        for p in (await client.list_prompts()).prompts:
            print(p.name, "· 제목:", p.title)
            for a in p.arguments or []:
                print("   칸:", a.name, "· 필수:", a.required, "·", a.description)

        # 2) 인자를 채워 받는다 — 글자 하나는 user 메시지 하나
        got = await client.get_prompt("summarize_notices", {"team": "인사팀"})
        print("[팀 공지 요약] 메시지", len(got.messages), "개 · 역할:", got.messages[0].role)
        # 모델에게 갈 글을 줄마다 그대로 보여 준다
        for line in got.messages[0].content.text.split("\n"):
            print("   |", line)

        # 3) 여러 턴 — 붙인 문서는 type 이 resource 인 덩어리로 온다
        got = await client.get_prompt("answer_leave_question", {"question": "반차를 두 번 쓰면 며칠인가요?"})
        for i, m in enumerate(got.messages, start=1):
            if m.content.type == "resource":
                print("[휴가 문의]", i, m.role, "· 붙인 문서:", m.content.resource.uri)
            else:
                print("[휴가 문의]", i, m.role, "·", m.content.text.replace("\n", " / "))

    print("확인: 서버는 메시지를 만들어 줄 뿐이고, 답을 쓰는 것은 이 메시지를 받은 앱의 모델입니다.")


if __name__ == "__main__":
    labkit.run(main)
