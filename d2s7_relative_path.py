# 가장 흔한 실수 — 상대 경로로 적은 설정이 왜 실패하는지 본다
import sys

from mcp import Client, StdioServerParameters

import labkit

# 같은 폴더에 있는 서버 파일의 이름
SERVER = "d2s7_hanbit_server.py"


def first_cause(e: BaseException) -> BaseException:
    # 연결 오류는 여러 겹(ExceptionGroup)으로 싸여 온다. 맨 안쪽 까닭을 꺼낸다
    while isinstance(e, BaseExceptionGroup):
        e = e.exceptions[0]
    return e


async def try_launch(label: str, path: str) -> None:
    # 앱이 서버를 띄우는 폴더는 내 폴더와 다르다. data 폴더에서 시작해 그 상황을 만든다
    params = StdioServerParameters(command=sys.executable, args=[path], cwd=str(labkit.DATA))
    try:
        async with Client(params) as client:
            # 목록까지 받아야 제대로 연결된 것이다
            tools = (await client.list_tools()).tools
            print("[" + label + "] 연결됨 · 도구", len(tools), "개")
    except Exception as e:
        cause = first_cause(e)
        print("[" + label + "] 실패 ·", type(cause).__name__, "·", str(cause).split("\n")[0])


async def main() -> None:
    # 파일 이름만 적으면 시작한 폴더에서 찾는다 — 거기에는 서버 파일이 없다
    await try_launch("상대 경로", SERVER)
    # 절대 경로는 어디에서 시작하든 같은 파일을 가리킨다
    await try_launch("절대 경로", str(labkit.HERE / SERVER))

    print("확인: 같은 파일인데 상대 경로는 실패하고 절대 경로는 연결됩니다.")


if __name__ == "__main__":
    labkit.run(main)
