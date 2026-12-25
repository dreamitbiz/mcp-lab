# 조회 도구 두 개를 불러 보고, 거절되어야 할 입력도 넣어 본다
from mcp import Client

import labkit


async def main() -> None:
    async with Client(labkit.stdio("d3s4_db_server.py")) as client:
        # 1) 모델이 보는 도구 — 급여를 묻는 도구는 처음부터 없다
        tools = (await client.list_tools()).tools
        print("도구:", [t.name for t in tools])
        print("입력 칸:", {t.name: list(t.input_schema["properties"]) for t in tools})

        # 2) 정상 조회
        found = await client.call_tool("find_employees", {"team": "인사팀"})
        for person in found.structured_content["result"]:
            print("사원:", person)
        booked = await client.call_tool("room_bookings", {"day": "2026-12-15"})
        for item in booked.structured_content["result"]:
            print("예약:", item)

        # 3) 작은따옴표나 % 가 든 이름도 「찾는 글자」로만 다뤄진다
        for name in ["O'Hara", "%"]:
            result = await client.call_tool("find_employees", {"name": name})
            print("이름", name, "→", "오류" if result.is_error else "성공", "·",
                  len(result.structured_content["result"]), "명")

        # 4) 거절되어야 할 입력
        labkit.show("조건 없음", await client.call_tool("find_employees", {}))
        for tool, args in [("room_bookings", {"day": "12월 15일"}), ("find_employees", {"team": "급여"})]:
            result = await client.call_tool(tool, args)
            # 검증 오류의 글은 길다 — 문제를 말해 주는 셋째 줄만 본다
            print(tool, args, "→ 오류:", result.is_error, "|", labkit.text_of(result).split("\n")[2].strip())

    print("확인: 정해진 두 질의만 되고, 이름에 섞인 기호는 명령이 아니라 글자로 다뤄집니다.")


if __name__ == "__main__":
    labkit.run(main)
