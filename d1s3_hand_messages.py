# SDK 의 클라이언트 없이, 손으로 쓴 메시지를 서버에 한 줄씩 넣어 본다
import json
import subprocess
import sys

import labkit

# 요청마다 붙이는 봉투 — 규격 판 · 보내는 쪽 이름 · 보내는 쪽 기능
META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "hand", "version": "0.1"},
    "io.modelcontextprotocol/clientCapabilities": {},
}


def ask(proc, number: int, method: str, params: dict | None = None) -> dict:
    # 요청 하나 = JSON 한 줄. id 는 답을 짝지을 번호다
    body = {"jsonrpc": "2.0", "id": number, "method": method, "params": {**(params or {}), "_meta": META}}
    proc.stdin.write(json.dumps(body, ensure_ascii=False) + "\n")
    proc.stdin.flush()
    # 응답도 한 줄로 온다
    return json.loads(proc.stdout.readline())


def main() -> None:
    # 서버를 자식 프로세스로 띄우고 stdin · stdout 을 잡는다
    server = str(labkit.HERE / "d1s3_notice_server.py")
    with subprocess.Popen([sys.executable, server], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True, encoding="utf-8") as proc:
        # 1) 서버를 소개받는다
        found = ask(proc, 1, "server/discover")
        print("1) id =", found["id"], "· 지원 판 =", found["result"]["supportedVersions"])
        print("   안내문 =", found["result"]["instructions"])

        # 2) 도구 목록을 받는다
        listed = ask(proc, 2, "tools/list")
        for tool in listed["result"]["tools"]:
            print("2) 도구 =", tool["name"], "· 설명 =", tool["description"])

        # 3) 도구를 부른다. 응답은 통째로 펼쳐 본다
        called = ask(proc, 3, "tools/call", {"name": "notice_title", "arguments": {"notice_id": 12}})
        print("3) 응답 전체")
        print(json.dumps(called, ensure_ascii=False, indent=2))
        # with 를 나가면 stdin 이 닫히고, 서버는 그것을 보고 스스로 끝난다

    print("확인: 보낸 id 가 응답에 그대로 돌아오고, 답은 result 안의 content 에 들어 있습니다.")


if __name__ == "__main__":
    main()
