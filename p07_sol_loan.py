# 프로젝트 7 — 범위와 사람 확인을 모두 거치는 장비 대여 서버(HTTP)
# HANBIT_ROLE 이 server 이면 HTTP 서버로, 아니면 확인하는 쪽으로 돈다. 토큰은 실습용 가짜다.
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Annotated

from pydantic import AnyHttpUrl, BaseModel, Field

from mcp import Client
from mcp.client import ClientRequestContext
from mcp.client.oauth import AuthorizationRequiredError, BearerAuth
from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import AcceptedElicitation, Elicit, ElicitationResult, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ElicitRequestParams, ElicitResult

import labkit

# 토큰의 resource 는 클라이언트가 접속하는 바로 그 주소와 같아야 한다
PORT = 8907
RESOURCE = "http://127.0.0.1:" + str(PORT) + "/mcp"
READ, WRITE = "equipment:read", "equipment:write"
# 실습용 고정 표. 실제 서버는 인가 서버가 발급한 토큰을 검증한다(3부 2교시)
TOKENS = {name: AccessToken(token=name, client_id=name, scopes=scopes, resource=where) for name, scopes, where in [
    ("reader-token", [READ], RESOURCE),
    ("writer-token", [READ, WRITE], RESOURCE),
    # 범위는 충분하지만 다른 서버용으로 발급된 토큰
    ("other-server-token", [READ, WRITE], "https://other.example.com/mcp"),
]}


class StaticTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        # 모르는 토큰이면 None — SDK 가 401 로 돌려보낸다
        return TOKENS.get(token)


# ── 1. 문 앞 — 읽기 범위가 있고 이 서버용으로 발급된 토큰만 들어온다 ──
mcp = MCPServer(
    "hanbit-loan", log_level="WARNING", token_verifier=StaticTokenVerifier(),
    auth=AuthSettings(issuer_url=AnyHttpUrl("https://auth.example.com"), resource_server_url=AnyHttpUrl(RESOURCE),
                      required_scopes=[READ], scopes_supported=[READ, WRITE], validate_token_resource=True),
)

# 대여는 메모리의 사본에만 반영한다(예제 DB 는 고치지 않는다)
with closing(sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)) as con:
    ITEMS = {r[0]: {"name": r[1], "status": r[2]} for r in con.execute("SELECT id, name, status FROM equipment")}


# 되묻기 양식은 평평한 기본 타입만 쓴다
class Confirm(BaseModel):
    ok: bool = Field(description="정말 빌리려면 참")


# SDK 는 required_scopes 만 본다. 도구별 범위는 서버가 직접 검사한다
def need_write() -> None:
    token = get_access_token()
    # 메모리 · stdio 연결에서는 토큰이 없어 언제나 거절된다
    if token is None or WRITE not in token.scopes:
        raise ToolError("이 도구에는 " + WRITE + " 범위가 필요합니다.")


# ── 2. 묻기 전에 — 권한 → 있는 번호인지 → 빌릴 수 있는지 ──
async def ask_rent(item_id: int, days: int) -> Elicit[Confirm]:
    need_write()
    item = ITEMS.get(item_id)
    if item is None or item["status"] != "available":
        raise ToolError("그 번호의 장비는 빌릴 수 없습니다. list_items 로 상태를 확인해 주세요.")
    # 무엇을 며칠 빌리는지 사람이 알아볼 수 있게 묻는다
    return Elicit(item["name"] + " 을(를) " + str(days) + "일 동안 빌릴까요?", Confirm)


@mcp.tool()
def list_items() -> dict[str, str]:
    """장비 번호마다 이름과 상태(available · rented)를 돌려준다."""
    return {str(i): item["name"] + " / " + item["status"] for i, item in ITEMS.items()}


@mcp.tool()
async def rent_item(
    item_id: Annotated[int, Field(ge=1, description="list_items 가 돌려준 장비 번호")],
    days: Annotated[int, Field(ge=1, le=5, description="빌릴 날수. 규정에 따라 5일까지")],
    # answer 는 모델이 아니라 ask_rent 가 채운다
    answer: Annotated[ElicitationResult[Confirm], Resolve(ask_rent)],
) -> str:
    """장비 한 대를 빌린다. 실행하기 전에 사용자에게 확인을 받는다."""
    # ── 3. 바꾸기 직전 — 권한과 상태를 다시 본다 ──
    need_write()
    if not (isinstance(answer, AcceptedElicitation) and answer.data.ok):
        return "빌리지 않았습니다."
    if ITEMS[item_id]["status"] != "available":
        raise ToolError("묻는 사이에 다른 사람이 빌려 갔습니다.")
    ITEMS[item_id]["status"] = "rented"
    return ITEMS[item_id]["name"] + " 을(를) " + str(days) + "일 동안 빌렸습니다."


# ── 4. 확인 — 토큰과 사람의 답을 바꿔 가며 같은 일을 시킨다 ──
async def attempt(url: str, label: str, token: str, ok: bool, days: int = 3) -> None:
    asked: list[str] = []

    async def person(context: ClientRequestContext, params: ElicitRequestParams) -> ElicitResult:
        # 실제 앱이라면 사람에게 보여 줄 질문이다
        asked.append(params.message)
        return ElicitResult(action="accept", content={"ok": True}) if ok else ElicitResult(action="decline")

    try:
        async with Client(url, auth=BearerAuth(token), elicitation_callback=person) as client:
            result = await client.call_tool("rent_item", {"item_id": 1, "days": days})
            now = (await client.call_tool("list_items", {})).structured_content["1"]
            # 검증 오류는 여러 줄이라 까닭이 적힌 줄까지만 잇는다
            text = " ".join(s.strip() for s in labkit.text_of(result).split(" [type=")[0].split("\n"))
            print("[" + label + "] 물은 횟수", len(asked), "|", text, "| 지금:", now)
    # 문 앞에서 거절되면 도구는 하나도 실행되지 않는다
    except AuthorizationRequiredError as error:
        print("[" + label + "] 연결 거절 |", error)


async def main() -> None:
    with labkit.http_server(Path(__file__).name, PORT, env={"HANBIT_ROLE": "server"}) as url:
        await attempt(url, "다른 서버용 토큰", "other-server-token", ok=True)
        # 여기부터는 문을 통과한 토큰이다
        await attempt(url, "읽기 토큰", "reader-token", ok=True)
        await attempt(url, "쓰기 토큰 · 9일", "writer-token", ok=True, days=9)
        await attempt(url, "쓰기 토큰 · 거절", "writer-token", ok=False)
        await attempt(url, "쓰기 토큰 · 수락", "writer-token", ok=True)
        await attempt(url, "한 번 더", "writer-token", ok=True)
    print("확인: 쓰기 범위 · 규정 안의 날수 · 사람의 수락이 모두 있을 때만 상태가 rented 로 바뀝니다.")


if __name__ == "__main__":
    if os.environ.get("HANBIT_ROLE") == "server":
        # 주소를 적지 않으면 127.0.0.1 에서만 받는다
        mcp.run(transport="streamable-http", port=PORT)
    else:
        labkit.run(main)
