# 같은 서버를 메모리 · stdio · HTTP 세 연결로 부르고 답이 같은지 본다
import sys

from mcp import Client, StdioServerParameters

import labkit
from d2s6_http_server import mcp


async def ask(label: str, target) -> tuple:
    # 연결 대상만 다르고, 부르는 코드는 한 글자도 다르지 않다
    async with Client(target) as client:
        tools = [t.name for t in (await client.list_tools()).tools]
        # 있는 번호와 없는 번호를 모두 불러 성공과 오류를 함께 비교한다
        ok = await client.call_tool("get_notice", {"notice_id": 12})
        bad = await client.call_tool("get_notice", {"notice_id": 99})
        count = await client.call_tool("count_notices", {"team": "총무팀"})
        print("[" + label + "] 판:", client.protocol_version, "· 도구:", tools)
        print("   12번:", labkit.text_of(ok).split("\n")[0], "· 총무팀:", count.structured_content)
        # 비교할 값만 묶어 돌려준다
        return tools, labkit.text_of(ok), labkit.text_of(bad), bad.is_error, count.structured_content


async def main() -> None:
    # 프로세스도 포트도 없이 서버 객체에 바로 붙는다
    memory = await ask("메모리", mcp)

    # 서버 파일은 HTTP 로 뜨게 되어 있다. 파일을 고치지 않고 run() 만 다르게 불러 stdio 로 띄운다
    start = "from d2s6_http_server import mcp; mcp.run()"
    stdio = await ask("stdio", StdioServerParameters(command=sys.executable, args=["-c", start], cwd=str(labkit.HERE)))

    # 서버를 따로 띄우고 주소로 접속한다. 블록이 끝나면 서버도 끈다
    with labkit.http_server("d2s6_http_server.py", 8206) as url:
        print("주소:", url)
        http = await ask("HTTP", url)

    print("세 결과가 같은가:", memory == stdio == http)
    print("없는 번호의 답:", http[2])
    print("확인: 연결 방법이 달라도 도구 목록 · 성공 · 오류가 모두 같습니다.")


if __name__ == "__main__":
    labkit.run(main)
