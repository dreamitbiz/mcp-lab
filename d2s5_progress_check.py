# 진행 표시 받기 — stdio 로 띄운 서버가 문서마다 보내는 알림을 듣는다
import anyio

from mcp import Client

import labkit


async def main() -> None:
    # 받은 알림을 모아 두었다가 한꺼번에 출력한다
    seen: list[str] = []

    # 진행 알림이 올 때마다 불린다. 숫자는 연결에 따라 1 이나 1.0 으로 오니 int 로 바꾼다
    async def on_progress(progress: float, total: float | None, message: str | None) -> None:
        goal = "?" if total is None else str(int(total))
        seen.append(str(int(progress)) + "/" + goal + " " + str(message))

    # 서버 파일을 자식 프로세스로 띄운다
    async with Client(labkit.stdio("d2s5_ask_server.py")) as client:
        # 콜백은 Client 가 아니라 호출마다 준다
        result = await client.call_tool("index_documents", {}, progress_callback=on_progress)
        # 알림과 응답은 따로 온다. 마지막 알림이 닿을 때까지 잠깐(길어도 5초) 기다린다
        with anyio.move_on_after(5):
            while len(seen) < 8:
                await anyio.sleep(0.02)
        for line in seen:
            print("진행:", line)
        print("결과:", labkit.text_of(result))

        # 콜백 없이 불러도 결과는 같다
        quiet = await client.call_tool("index_documents", {})
        print("콜백 없이:", labkit.text_of(quiet))

    print("확인: 진행 알림 8개가 1/8 부터 8/8 까지 오고, 콜백이 없어도 결과는 같습니다.")


if __name__ == "__main__":
    labkit.run(main)
