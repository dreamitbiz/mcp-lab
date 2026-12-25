# 프로젝트 2 — 신입 사원 안내 서버를 두 연결로 불러 비교하기
# 파일 하나가 두 역할을 한다. 환경 변수 HANBIT_ROLE 이 server 이면 서버로, 아니면 확인하는 쪽으로 돈다.
import os
from pathlib import Path

from mcp import Client
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import labkit

mcp = MCPServer("hanbit-onboarding", log_level="WARNING")


def sections() -> dict[str, str]:
    """신입 사원 안내 문서를 「절 제목 → 본문」으로 나눈다."""
    text = (labkit.DOCS / "onboarding.md").read_text(encoding="utf-8")
    found = {}
    # 「## 」 앞에서 자르면 첫 조각은 문서 제목이다. 그 뒤가 절이다
    for part in text.split("\n## ")[1:]:
        title, body = part.split("\n", 1)
        found[title.strip()] = body.strip()
    return found


# ── 1. 도구 두 개 — 목록으로 고르고, 이름으로 읽는다 ──
@mcp.tool()
def list_topics() -> list[str]:
    """신입 사원 안내에 있는 항목 이름을 모두 돌려준다."""
    return list(sections())


@mcp.tool()
def read_topic(topic: str) -> str:
    """신입 사원 안내의 항목 하나를 돌려준다. 항목 이름은 list_topics 로 확인한다."""
    found = sections()
    if topic not in found:
        raise ToolError("「" + topic + "」 항목은 없습니다. list_topics 로 이름을 확인해 주세요.")
    # 인사말은 서버를 띄울 때 받은 환경 변수로 정한다
    greeting = os.environ.get("HANBIT_GREETING", "(인사말 없음)")
    return greeting + "\n" + found[topic]


# ── 2. 연결 대상만 바꿔 같은 일을 시킨다 ──
async def ask(label: str, target) -> tuple:
    async with Client(target) as client:
        topics = (await client.call_tool("list_topics", {})).structured_content["result"]
        # 목록에서 받은 이름을 다음 도구의 입력으로 쓴다
        good = await client.call_tool("read_topic", {"topic": topics[1]})
        bad = await client.call_tool("read_topic", {"topic": "점심 메뉴"})
        first_line = labkit.text_of(good).split("\n")[0]
        print("[" + label + "] 항목", topics, "· 첫 줄:", first_line)
        # 인사말은 연결마다 다를 수 있으니 뺀 나머지를 비교한다
        return topics, labkit.text_of(good).split("\n")[1:], labkit.text_of(bad), bad.is_error


async def main() -> None:
    # 내 환경에는 인사말을 넣어 둔다
    os.environ["HANBIT_GREETING"] = "어서 오세요!"
    me = Path(__file__).name

    memory = await ask("메모리", mcp)
    # 자식 프로세스는 내 환경 변수를 물려받지 않는다. 역할만 건네고 인사말은 빼 본다
    plain = await ask("stdio · 인사말 안 건넴", labkit.stdio(me, env={"HANBIT_ROLE": "server"}))
    # 필요한 값을 env 로 건네면 자식에게도 보인다
    given = {"HANBIT_ROLE": "server", "HANBIT_GREETING": os.environ["HANBIT_GREETING"]}
    passed = await ask("stdio · 인사말 건넴", labkit.stdio(me, env=given))

    print("인사말을 뺀 결과가 셋 다 같은가:", memory == plain == passed)
    print("없는 항목의 답:", memory[2])
    print("확인: 도구의 답은 연결과 상관없이 같고, 환경 변수는 env 로 건넨 것만 서버에 닿습니다.")


# ── 3. 역할 고르기 ──
if __name__ == "__main__":
    if os.environ.get("HANBIT_ROLE") == "server":
        mcp.run()
    else:
        labkit.run(main)
