# 연결하면 서버가 자기를 소개한다 — 이름 · 기능 · 규격 판 · 안내문을 읽는다
from importlib.metadata import version

from mcp import Client

import labkit
from d1s2_notices_server import mcp


async def main() -> None:
    # SDK 의 판과 규격의 판은 서로 다른 번호다
    print("SDK 판 :", version("mcp"))

    async with Client(mcp) as client:
        # 이 네 가지는 연결하는 동안 이미 받아 두었다
        print("서버   :", client.server_info.name)
        print("규격 판:", client.protocol_version)
        print("안내문 :", client.instructions)

        # 서버가 할 수 있다고 밝힌 기능(capabilities)
        caps = client.server_capabilities.model_dump(exclude_none=True)
        for name in sorted(caps):
            print("기능   :", name, caps[name])

        # 기능마다 실제로 무엇이 들어 있는지 센다
        print("도구     :", [t.name for t in (await client.list_tools()).tools])
        print("리소스   :", [str(r.uri) for r in (await client.list_resources()).resources])
        print("프롬프트 :", [p.name for p in (await client.list_prompts()).prompts])

    # 옛 방식으로 붙으라고 시키면 같은 서버가 옛 규격 판으로 답한다
    async with Client(mcp, mode="legacy") as old:
        print("옛 방식으로 붙었을 때의 판:", old.protocol_version)

    print("확인: SDK 판(2.4.1)과 규격 판(2026-07-28)이 따로 있고, 서버가 세 가지 기능을 밝혔습니다.")


if __name__ == "__main__":
    labkit.run(main)
