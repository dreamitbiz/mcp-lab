# 회의실 예약 서버 — 읽기와 쓰기를 나누고, 쓰기는 사람에게 확인받는다
import logging
import sqlite3
from contextlib import closing
from typing import Annotated

from pydantic import AnyHttpUrl, BaseModel, Field

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import AcceptedElicitation, Elicit, ElicitationResult, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

import labkit

logger = logging.getLogger(__name__)
RESOURCE = "http://127.0.0.1:8305/mcp"

# 읽기만 되는 토큰과 쓰기까지 되는 토큰
KNOWN_TOKENS = {
    "reader-token": AccessToken(token="reader-token", client_id="reader",
                                scopes=["rooms:read"], resource=RESOURCE),
    "writer-token": AccessToken(token="writer-token", client_id="writer",
                                scopes=["rooms:read", "rooms:write"], resource=RESOURCE),
}


# 아는 토큰이면 내용을, 모르면 None 을 돌려준다
class StaticTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        return KNOWN_TOKENS.get(token)


# 인증 설정은 서버를 만들 때, 전송 설정은 run() 에 준다
mcp = MCPServer(
    "hanbit-rooms",
    log_level="WARNING",
    token_verifier=StaticTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl("https://auth.example.com"),
        resource_server_url=AnyHttpUrl(RESOURCE),
        # 들어오는 데 필요한 최소 범위
        required_scopes=["rooms:read"],
        # 알리는 범위도 두 개뿐. 통째 범위(all)는 두지 않는다
        scopes_supported=["rooms:read", "rooms:write"],
        validate_token_resource=True,
    ),
)


def load_bookings() -> dict[int, dict]:
    """예약 표를 메모리로 옮겨 온다. 실습의 취소는 이 사본에만 반영된다."""
    with closing(sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)) as con:
        con.row_factory = sqlite3.Row
        found = con.execute("SELECT id, day, start, end, purpose FROM reservations ORDER BY id")
        return {r["id"]: dict(r) for r in found}


# 서버가 뜰 때 한 번 읽어 둔다
BOOKINGS = load_bookings()


# 되묻기 양식은 평평한 기본 타입만 쓴다
class Confirm(BaseModel):
    ok: bool = Field(description="정말 취소하려면 참")


def need_scope(scope: str) -> str:
    """지금 요청의 토큰에 그 범위가 있는지 보고, 있으면 클라이언트 이름을 돌려준다."""
    token = get_access_token()
    # 메모리 · stdio 연결에서는 None 이라 언제나 거절된다
    if token is None or scope not in token.scopes:
        raise ToolError("이 도구에는 " + scope + " 범위가 필요합니다.")
    return token.client_id


async def ask_cancel(booking_id: int) -> Elicit[Confirm]:
    # 권한부터 본다. 권한이 없는 사람에게는 묻지도 않는다
    need_scope("rooms:write")
    # 없는 번호도 묻기 전에 알린다
    booking = BOOKINGS.get(booking_id)
    if booking is None:
        raise ToolError("예약 " + str(booking_id) + "번은 없습니다. list_bookings 로 번호를 확인해 주세요.")
    # 무엇이 지워지는지 사람이 알아볼 수 있게 적는다
    what = booking["day"] + " " + booking["start"] + " " + booking["purpose"]
    return Elicit("예약 " + str(booking_id) + "번(" + what + ")을 취소할까요?", Confirm)


# 읽기 도구 — 들어올 때 확인한 rooms:read 면 충분하다
@mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
def list_bookings(day: Annotated[str, Field(description="날짜. 예: 2026-12-15")]) -> list[dict[str, str | int]]:
    """그 날짜의 회의실 예약 번호 · 시간 · 목적을 돌려준다."""
    return [b for b in BOOKINGS.values() if b["day"] == day]


# 쓰기 도구 — answer 는 모델이 아니라 ask_cancel 이 채운다
@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True, open_world_hint=False))
async def cancel_booking(
    booking_id: Annotated[int, Field(ge=1, description="list_bookings 가 돌려준 예약 번호")],
    answer: Annotated[ElicitationResult[Confirm], Resolve(ask_cancel)],
) -> str:
    """회의실 예약 한 건을 취소한다. 실행하기 전에 사용자에게 확인을 받는다."""
    # 바꾸기 직전에 권한을 한 번 더 본다
    client = need_scope("rooms:write")
    match answer:
        # 양식을 보냈고, 그 안에서 「예」를 골랐을 때만 바꾼다
        case AcceptedElicitation(data=Confirm(ok=True)):
            # 묻는 사이에 다른 요청이 먼저 지웠을 수도 있다
            if BOOKINGS.pop(booking_id, None) is None:
                raise ToolError("이미 취소된 예약입니다.")
            # 누가 무엇을 바꿨는지 남긴다(토큰 글자는 남기지 않는다)
            logger.warning("예약 취소: 번호=%d 클라이언트=%s", booking_id, client)
            return "예약 " + str(booking_id) + "번을 취소했습니다."
        case _:
            # 거절 · 닫기 · 「아니요」는 모두 그대로 두는 쪽으로 모은다
            return "취소하지 않았습니다. 예약은 그대로입니다."


# 기본으로 127.0.0.1 에서만 받는다
if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8305)
