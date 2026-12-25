# HTTP 서버에 여럿이 붙는 것과, 접속이 안 되는 두 가지 경우를 본다
import anyio

from mcp import Client

import labkit


def first_cause(e: BaseException) -> BaseException:
    # 연결 오류는 여러 겹(ExceptionGroup)으로 싸여 온다. 맨 안쪽 까닭을 꺼낸다
    while isinstance(e, BaseExceptionGroup):
        e = e.exceptions[0]
    return e


async def main() -> None:
    # 공지 번호 → 받은 제목. 끝나는 순서는 그때그때 달라 나중에 번호순으로 찍는다
    answers: dict[int, str] = {}

    # 클라이언트 하나가 하는 일 — 접속해서 공지 한 건을 받아 온다
    async def one_client(url: str, notice_id: int) -> None:
        async with Client(url) as client:
            # 응답은 부른 쪽에게만 간다. 셋의 답이 섞이지 않는지 본다
            result = await client.call_tool("get_notice", {"notice_id": notice_id})
            answers[notice_id] = labkit.text_of(result).split("\n")[0]

    with labkit.http_server("d2s6_http_server.py", 8206) as url:
        # 1) 서버 하나에 클라이언트 셋이 동시에 붙는다
        async with anyio.create_task_group() as tg:
            for notice_id in (1, 7, 12):
                tg.start_soon(one_client, url, notice_id)
        for notice_id in sorted(answers):
            print("클라이언트", notice_id, "→", answers[notice_id])

        # 2) 주소 끝의 /mcp 를 빠뜨리면 접속되지 않는다
        try:
            # 서버는 떠 있지만 그 경로에는 MCP 가 없다
            async with Client(url.removesuffix("/mcp")) as client:
                await client.list_tools()
        except Exception as e:
            cause = first_cause(e)
            print("[경로 빠짐]", type(cause).__name__, "·", str(cause).split("\n")[0])

    # 3) 서버를 끈 뒤에 같은 주소로 접속한다
    try:
        async with Client(url) as client:
            await client.list_tools()
    except Exception as e:
        cause = first_cause(e)
        print("[서버 꺼짐]", type(cause).__name__, "·", str(cause).split("\n")[0])

    print("확인: 셋이 동시에 불러도 각자 제 답을 받고, 경로가 틀리거나 서버가 꺼지면 연결이 실패합니다.")


if __name__ == "__main__":
    labkit.run(main)
