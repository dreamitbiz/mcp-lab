# 프로젝트 1 — 장비 대여 조회 서버
# 한빛상사는 학습용으로 지어낸 회사입니다. 장비와 사원 이름도 지어낸 값입니다.
import sqlite3

from mcp import Client
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import labkit

# ── 1. 서버를 만든다 ──
# 이름은 연결한 쪽에 그대로 전달되고, instructions 는 도구를 함께 쓰는 법이다
mcp = MCPServer(
    "hanbit-equipment",
    instructions="빌릴 장비를 찾을 때는 list_available 을 먼저 부르세요.",
    log_level="WARNING",
)


def load_equipment() -> list[dict]:
    # 예제 DB 를 읽기 전용으로 연다. 이 함수는 그대로 쓰면 된다(DB 는 3부 4교시에서 다룬다)
    con = sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)
    try:
        rows = con.execute("SELECT q.name, q.status, e.team FROM equipment q "
                           "LEFT JOIN employees e ON e.id = q.borrower_id ORDER BY q.id").fetchall()
    finally:
        con.close()
    return [{"name": r[0], "status": r[1], "team": r[2]} for r in rows]


# ── 2. 도구 하나 — 지금 빌릴 수 있는 장비 ──
# 인자가 없는 도구도 만들 수 있다. 설명에는 무엇을 돌려주는지와 언제 쓰는지를 적는다
@mcp.tool()
def list_available() -> list[str]:
    """지금 빌릴 수 있는 장비의 이름을 모두 돌려준다. 무엇을 빌릴 수 있는지 물을 때 쓴다."""
    return [item["name"] for item in load_equipment() if item["status"] == "available"]


# ── 3. 도구 둘 — 장비 한 대의 상태 ──
@mcp.tool()
def equipment_status(name: str) -> str:
    """장비 이름으로 대여 상태를 돌려준다. 대여 중이면 빌려 간 팀도 알려 준다."""
    items = load_equipment()
    for item in items:
        if item["name"] == name:
            if item["status"] == "available":
                return name + " — 빌릴 수 있습니다."
            # 빌려 간 사람의 이름은 묻지 않았으므로 팀까지만 적는다
            return name + " — 대여 중입니다(" + item["team"] + ")."
    # 모델이 이름을 고쳐 다시 부를 수 있게, 있는 이름을 함께 알려 준다
    names = ", ".join(item["name"] for item in items)
    raise ToolError("「" + name + "」 장비는 없습니다. 있는 장비: " + names)


# ── 4. 확인 — AI 앱 대신 클라이언트가 불러 본다 ──
async def main() -> None:
    # 서버 객체를 그대로 넘기면 메모리 안에서 연결된다
    async with Client(mcp) as client:
        for tool in (await client.list_tools()).tools:
            print("도구:", tool.name, "· 필요한 값:", list(tool.input_schema["properties"]))

        free = await client.call_tool("list_available", {})
        print("빌릴 수 있는 장비:", free.structured_content["result"])

        # 대여 중인 장비 · 빌릴 수 있는 장비 · 없는 장비를 차례로 묻는다
        for name in ("빔프로젝터 B", "빔프로젝터 A", "빔프로젝터"):
            labkit.show(name, await client.call_tool("equipment_status", {"name": name}))

    print("확인: 빌릴 수 있는 장비는 3대이고, 없는 이름은 있는 이름 목록과 함께 오류로 돌아옵니다.")


if __name__ == "__main__":
    labkit.run(main)
