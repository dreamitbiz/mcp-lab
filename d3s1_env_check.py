# stdio 서버의 열쇠는 env 로 건넨 것만 전해진다
import os

from mcp import Client

import labkit

# 내 터미널에 열쇠가 있다고 치자(값은 실습용으로 지어낸 글자)
os.environ["HANBIT_BOARD_KEY"] = "practice-key"


async def main() -> None:
    # 1) 내 환경에는 있지만 env 로 건네지 않았다 — 자식 프로세스는 물려받지 않는다
    print("내 환경에 열쇠가 있나:", "HANBIT_BOARD_KEY" in os.environ)
    async with Client(labkit.stdio("d3s1_env_server.py")) as client:
        labkit.show("env 없이", await client.call_tool("team_notices", {"team": "개발팀"}))

    # 2) 이 서버에 필요한 값 하나만 골라 건넨다
    only_this = {"HANBIT_BOARD_KEY": os.environ["HANBIT_BOARD_KEY"]}
    async with Client(labkit.stdio("d3s1_env_server.py", env=only_this)) as client:
        result = await client.call_tool("team_notices", {"team": "개발팀"})
        labkit.show("env 로 건넴", result)
        # 3) 열쇠 값이 결과에 섞여 나오지 않는지도 본다
        print("결과에 열쇠 값이 보이나:", "practice-key" in labkit.text_of(result))

    print("확인: env 로 건넸을 때만 공지 제목이 나오고, 열쇠 값은 결과에 없습니다.")


if __name__ == "__main__":
    labkit.run(main)
