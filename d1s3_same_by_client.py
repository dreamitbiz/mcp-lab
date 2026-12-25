# 손으로 쓴 세 통을 SDK 의 Client 로 다시 보낸다 — 봉투와 번호는 SDK 가 붙인다
from mcp import Client

import labkit


async def main() -> None:
    # 서버를 띄우고, 규격 판을 맞추는 일까지 들어가는 순간에 끝난다
    async with Client(labkit.stdio("d1s3_notice_server.py")) as client:
        # server/discover 로 알게 된 내용이 client 에 담겨 있다
        print("server/discover →", client.protocol_version, "·", client.instructions)

        # tools/list 에 해당하는 함수
        tools = (await client.list_tools()).tools
        print("tools/list      →", [t.name for t in tools])

        # tools/call 에 해당하는 함수. id 도 _meta 도 적지 않았다
        result = await client.call_tool("notice_title", {"notice_id": 12})
        print("tools/call      →", labkit.text_of(result), "· is_error =", result.is_error)

    print("확인: 손으로 쓴 것과 같은 답이 세 줄로 나왔습니다.")


if __name__ == "__main__":
    labkit.run(main)
