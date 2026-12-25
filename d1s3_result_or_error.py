# 잘못된 요청을 보내 보고, 실패가 result 로 오는지 error 로 오는지 가려 본다
import json
import subprocess
import sys

import labkit

# 요청마다 붙이는 봉투(앞 파일과 같다)
META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "hand", "version": "0.1"},
    "io.modelcontextprotocol/clientCapabilities": {},
}


def send(proc, body: dict) -> dict:
    # 네 가지 모두 올바른 JSON 이다. JSON 이 아닌 줄을 보내면 답이 오지 않아 멈춘다
    proc.stdin.write(json.dumps(body, ensure_ascii=False) + "\n")
    proc.stdin.flush()
    return json.loads(proc.stdout.readline())


def describe(label: str, answer: dict) -> None:
    # 응답에는 result 와 error 가운데 하나만 들어 있다
    if "error" in answer:
        print(label, "→ error", answer["error"]["code"], "·", answer["error"]["message"])
    else:
        result = answer["result"]
        print(label, "→ result · isError =", result["isError"], "·", result["content"][0]["text"])


# 요청 한 통의 뼈대를 만든다. 봉투는 params 에 직접 넣어 준다
def call(number: int, method: str, params: dict) -> dict:
    return {"jsonrpc": "2.0", "id": number, "method": method, "params": params}


def main() -> None:
    server = str(labkit.HERE / "d1s3_notice_server.py")
    with subprocess.Popen([sys.executable, server], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True, encoding="utf-8") as proc:
        tool = "notice_title"
        # 첫 요청부터 바로 도구를 부른다 — 먼저 인사하는 절차가 없다
        ok = {"name": tool, "arguments": {"notice_id": 3}, "_meta": META}
        describe("① 옳은 요청     ", send(proc, call(1, "tools/call", ok)))
        # 도구는 실행됐지만 일을 해내지 못했다
        missing = {"name": tool, "arguments": {"notice_id": 99}, "_meta": META}
        describe("② 없는 공지     ", send(proc, call(2, "tools/call", missing)))
        # 서버가 모르는 메서드
        describe("③ 없는 메서드   ", send(proc, call(3, "nope/x", {"_meta": META})))
        # 봉투를 빼먹은 요청
        describe("④ _meta 없는 요청", send(proc, call(4, "tools/list", {})))

    print("확인: ②는 result 안의 isError, ③과 ④는 error 로 돌아왔습니다.")


if __name__ == "__main__":
    main()
