# 내 컴퓨터의 경로로 등록 명령과 설정 JSON 을 만들고, 그 명령 그대로 서버를 띄워 본다
import json
import shlex
import sys

from mcp import Client, StdioServerParameters

import labkit

NAME = "hanbit"
# 앱은 다른 폴더에서 서버를 띄운다. 파이썬도 서버 파일도 절대 경로로 적는다
COMMAND = sys.executable
ARGS = [str(labkit.HERE / "d2s7_hanbit_server.py")]


async def main() -> None:
    # 1) Claude Code 용 등록 명령 — 「--」 뒤가 서버를 띄우는 명령이다
    # shlex.join 은 빈칸이 든 경로를 따옴표로 감싼다(macOS · Linux 셸 기준)
    print("[등록 명령]")
    print("claude mcp add " + NAME + " -- " + shlex.join([COMMAND, *ARGS]))

    # 2) Claude Desktop 의 claude_desktop_config.json 에 넣을 꼴
    desktop = {"mcpServers": {NAME: {"command": COMMAND, "args": ARGS}}}
    print("[설정 JSON]")
    # 경로의 역슬래시나 따옴표는 json.dumps 가 알맞게 적어 준다
    text = json.dumps(desktop, ensure_ascii=False, indent=2)
    print(text)

    # 3) 위 JSON 을 다시 읽어, 거기 적힌 명령 그대로 띄운다. 일부러 다른 폴더에서 시작한다
    entry = json.loads(text)["mcpServers"][NAME]
    params = StdioServerParameters(command=entry["command"], args=entry["args"], cwd=str(labkit.DATA))
    async with Client(params) as client:
        print("[띄워 보기] 서버:", client.server_info.name)
        print("  안내:", client.instructions)
        print("  도구:", [t.name for t in (await client.list_tools()).tools])
        print("  리소스:", [r.uri for r in (await client.list_resources()).resources])
        print("  프롬프트:", [p.name for p in (await client.list_prompts()).prompts])
        labkit.show("공지 12번", await client.call_tool("get_notice", {"notice_id": 12}))

    print("확인: 출력한 명령이 다른 폴더에서도 서버를 띄웁니다. 앱에 실제로 등록한 것은 아닙니다.")


if __name__ == "__main__":
    labkit.run(main)
