# 한빛상사 사내 자료 서버 — 3부에서 만든 것을 한 파일에 모은 완성본
import sqlite3
from contextlib import closing
from typing import Annotated, Literal

from pydantic import AnyHttpUrl, BaseModel, Field

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import AcceptedElicitation, Elicit, ElicitationResult, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from mcp.shared.path_security import PathEscapeError, safe_join
from mcp.types import ToolAnnotations

import labkit

# 클라이언트가 접속하는 바로 그 주소. 배포하면 공개 주소로 바꾼다
RESOURCE = "http://127.0.0.1:8307/mcp"
# 범위는 읽기와 쓰기 둘. 통째 범위는 두지 않는다
READ, WRITE = "hanbit:read", "hanbit:write"
# 도구마다 필요한 범위를 한 표에 모은다. 검사와 명세서가 같은 표를 읽는다
TOOL_SCOPES = {"search_docs": READ, "read_doc": READ, "find_staff": READ, "cancel_booking": WRITE}
# 이 서버가 읽어도 되는 표
TABLES = {"employees", "reservations"}
# 실습용 고정 표 — 배포할 때는 인가 서버의 토큰을 검증하는 코드로 바꾼다
KNOWN_TOKENS = {name: AccessToken(token=name, client_id=name, scopes=scopes, resource=where) for name, scopes, where in [
    ("reader-token", [READ], RESOURCE), ("writer-token", [READ, WRITE], RESOURCE),
    ("other-server-token", [READ], "http://127.0.0.1:8357/mcp")]}


# 아는 토큰이면 내용을, 모르면 None 을 돌려준다(None 이면 401)
class StaticTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        return KNOWN_TOKENS.get(token)


# 이름 · 판 · 쓰는 법과 인증 설정. 전송 옵션은 맨 아래 run() 에 준다
mcp = MCPServer(
    "hanbit-office", version="1.0.0", log_level="WARNING",
    # instructions 는 조언이다. 지켜야 하는 규칙은 도구 안에서 검사한다
    instructions="한빛상사 사내 문서 · 사원 · 회의실 예약을 다룹니다. 문서는 search_docs 로 찾고 read_doc 으로 읽습니다.",
    token_verifier=StaticTokenVerifier(),
    auth=AuthSettings(issuer_url=AnyHttpUrl("https://auth.example.com"), resource_server_url=AnyHttpUrl(RESOURCE),
                      required_scopes=[READ], scopes_supported=[READ, WRITE], validate_token_resource=True),
)
# 주석은 클라이언트에 주는 알림이다. 막는 일은 아래 코드가 한다
LOOK = ToolAnnotations(read_only_hint=True, open_world_hint=False)
CHANGE = ToolAnnotations(read_only_hint=False, destructive_hint=True, open_world_hint=False)


def query(sql: str, args: tuple = ()) -> list[dict]:
    # 읽기 전용으로 열고, 값은 args 로 따로 건넨다
    with closing(sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)) as con:
        con.row_factory = sqlite3.Row
        # 허용한 표가 아니면 1(SQLITE_DENY)을 돌려줘 막는다. 급여 표는 목록에 없다
        con.set_authorizer(lambda act, table, *_: int(act == sqlite3.SQLITE_READ and table not in TABLES))
        return [dict(r) for r in con.execute(sql, args)]


# 취소는 메모리의 사본에만 반영한다(예제 DB 는 고치지 않는다)
BOOKINGS = {r["id"]: r["purpose"] for r in query("SELECT id, purpose FROM reservations")}


# ── 읽기 도구: 들어올 때 확인한 읽기 범위면 충분하다
@mcp.tool(annotations=LOOK)
def search_docs(keyword: Annotated[str, Field(min_length=2, max_length=30, description="찾는 말")]) -> list[str]:
    """찾는 말이 들어 있는 사내 문서의 이름을 돌려준다."""
    return [p.name for p in sorted(labkit.DOCS.glob("*.md")) if keyword in p.read_text(encoding="utf-8")]


@mcp.tool(annotations=LOOK)
def read_doc(doc: Annotated[str, Field(description="문서 이름. 예: leave.md")]) -> str:
    """사내 문서 한 건의 본문을 2,000자까지 돌려준다."""
    try:
        # 폴더 밖이면 PathEscapeError, 없는 이름이면 FileNotFoundError
        return safe_join(labkit.DOCS, doc).read_text(encoding="utf-8")[:2000]
    except (PathEscapeError, OSError):
        # 폴더 밖인지 없는 이름인지 구별해 주지 않는다
        raise ToolError("그 이름의 문서는 없습니다. search_docs 로 이름을 확인해 주세요.")


@mcp.tool(annotations=LOOK)
def find_staff(team: Literal["총무팀", "인사팀", "개발팀", "영업팀"]) -> list[dict[str, str]]:
    """한 팀의 사원 이름과 내선 번호를 돌려준다."""
    # 필요한 칸만 이름을 적어 고른다(메일 주소는 내보내지 않는다)
    return query("SELECT name, team, ext FROM employees WHERE team = ? ORDER BY id LIMIT 10", (team,))


# ── 쓰기 도구: 범위 검사 → 사람 확인 → 다시 범위 검사
def need(tool: str) -> None:
    # 메모리 · stdio 연결에서는 None 이라 언제나 거절된다
    found = get_access_token()
    if found is None or TOOL_SCOPES[tool] not in found.scopes:
        raise ToolError("이 도구에는 " + TOOL_SCOPES[tool] + " 범위가 필요합니다.")


class Confirm(BaseModel):
    ok: bool = Field(description="정말 취소하려면 참")


async def ask_cancel(booking_id: int) -> Elicit[Confirm]:
    # 권한이 없으면 묻지 않는다
    need("cancel_booking")
    if booking_id not in BOOKINGS:
        raise ToolError("그 번호의 예약은 없습니다.")
    # 무엇이 바뀌는지 사람이 알아볼 수 있게 예약 목적까지 적는다
    return Elicit("예약 " + str(booking_id) + "번(" + BOOKINGS[booking_id] + ")을 취소할까요?", Confirm)


@mcp.tool(annotations=CHANGE)
async def cancel_booking(booking_id: Annotated[int, Field(ge=1, description="예약 번호")],
                         answer: Annotated[ElicitationResult[Confirm], Resolve(ask_cancel)]) -> str:
    """회의실 예약 한 건을 취소한다. 실행하기 전에 사용자에게 확인을 받는다."""
    # 바꾸기 직전에 권한을 한 번 더 본다
    need("cancel_booking")
    # 수락하면서 「예」라고 답했을 때만 바꾼다
    if isinstance(answer, AcceptedElicitation) and answer.data.ok and BOOKINGS.pop(booking_id, None):
        return "예약 " + str(booking_id) + "번을 취소했습니다."
    return "취소하지 않았습니다."


# ── 리소스와 프롬프트
@mcp.resource("hanbit://docs")
def doc_index() -> str:
    """사내 문서의 이름 목록."""
    return "\n".join(p.name for p in sorted(labkit.DOCS.glob("*.md")))


@mcp.prompt(title="휴가 문의 답변")
def leave_answer(question: str) -> str:
    """휴가 규정을 근거로 답변 초안을 쓰게 하는 틀."""
    return "휴가 규정(leave.md)을 읽고 아래 질문에 답하는 글을 써 주세요.\n질문: " + question


if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8307)
