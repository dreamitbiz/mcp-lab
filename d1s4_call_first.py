# 첫 서버를 stdio 로 띄워 부른다 — AI 앱이 로컬 서버를 쓰는 것과 같은 전송이다
from mcp import Client

import labkit


async def main() -> None:
    # 이 설정이 뜻하는 것: 지금 쓰는 파이썬으로 d1s4_first_server.py 를 실행한다
    target = labkit.stdio("d1s4_first_server.py")

    # async with 에 들어갈 때 서버 프로세스가 뜨고, 나올 때 끝난다
    async with Client(target) as client:
        print("서버:", client.server_info.name, "· 규격 판:", client.protocol_version)
        print("도구:", [t.name for t in (await client.list_tools()).tools])

        # 있는 번호와 없는 번호를 하나씩 부른다
        labkit.show("공지 12번", await client.call_tool("get_notice", {"notice_id": 12}))
        labkit.show("공지 99번", await client.call_tool("get_notice", {"notice_id": 99}))

    print("확인: 12번은 성공으로 본문이 오고, 99번은 오류로 표시되며 안내가 함께 옵니다.")


if __name__ == "__main__":
    labkit.run(main)
