# 내 터미널의 환경 변수는 stdio 로 띄운 서버에 저절로 넘어가지 않는다
import os

from mcp import Client

import labkit

# 실습용 가짜 값이다. 진짜 열쇠를 코드에 적지 않는다
os.environ["HANBIT_NOTICE_KEY"] = "practice-key"


async def server_has_key(env: dict | None) -> bool:
    # 서버를 새로 띄워 「환경 변수를 받았나」 하고 묻는다
    async with Client(labkit.stdio("d1s6_notice_server.py", env=env)) as client:
        result = await client.call_tool("has_notice_key", {})
        return result.structured_content["result"]


async def main() -> None:
    print("내 프로세스에 있는가        :", "HANBIT_NOTICE_KEY" in os.environ)

    # 아무 말 없이 띄우면 서버는 그 값을 모른다
    print("그냥 띄운 서버에 있는가     :", await server_has_key(None))

    # env 로 이름을 짚어 넘긴 값만 전달된다
    chosen = {"HANBIT_NOTICE_KEY": os.environ["HANBIT_NOTICE_KEY"]}
    print("env 로 넘긴 서버에 있는가   :", await server_has_key(chosen))

    print("확인: 필요한 값은 env 로 하나씩 골라 넘겨야 서버가 받습니다.")


if __name__ == "__main__":
    labkit.run(main)
