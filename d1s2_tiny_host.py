# 아주 작은 호스트 흉내 — 서버 둘에 클라이언트 둘을 붙이고 도구를 한데 모은다
from mcp import Client

import labkit
from d1s2_notices_server import mcp as notices
from d1s2_rooms_server import mcp as rooms


async def main() -> None:
    # 서버마다 클라이언트를 하나씩 만든다(1 대 1)
    async with Client(notices) as c1, Client(rooms) as c2:
        # 호스트는 「도구 이름 → 그 도구를 맡은 클라이언트」 표를 스스로 만든다
        owner = {}
        for client in (c1, c2):
            for tool in (await client.list_tools()).tools:
                owner[tool.name] = client
                # 어느 서버가 내놓은 도구인지 한 줄씩 보여 준다
                print(tool.name, "←", client.server_info.name)

        # 모델이 고른 것처럼 두 도구를 차례로 부른다
        wanted = [("latest_notice", {}), ("room_floor", {"name": "가람"})]
        for name, args in wanted:
            client = owner[name]
            result = await client.call_tool(name, args)
            print("[" + client.server_info.name + "]", labkit.text_of(result))

    print("확인: 서버 둘은 서로를 모르고, 둘을 함께 아는 것은 호스트뿐입니다.")


if __name__ == "__main__":
    labkit.run(main)
