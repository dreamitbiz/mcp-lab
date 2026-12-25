# 토큰을 검사하는 문서함 서버 — 리소스 서버가 할 일만 한다
import logging

from pydantic import AnyHttpUrl

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError

logger = logging.getLogger(__name__)

# 클라이언트가 접속하는 주소. 토큰의 resource 와 이 글자를 비교한다
RESOURCE = "http://127.0.0.1:8302/mcp"
# 다른 서버의 주소(실제로 띄우지 않는다)
OTHER = "http://127.0.0.1:8352/mcp"


def make(name: str, client: str, scopes: list[str], resource: str = RESOURCE,
         expires_at: int | None = None) -> AccessToken:
    return AccessToken(token=name, client_id=client, scopes=scopes, resource=resource, expires_at=expires_at)


# 실습용 고정 표 — 이름만 보아도 가짜인 토큰 다섯 개
KNOWN_TOKENS = {t.token: t for t in [
    make("reader-token", "reader", ["docs:read"]),
    make("writer-token", "writer", ["docs:read", "docs:write"]),
    # 필요한 범위(docs:read)가 없는 토큰
    make("guest-token", "guest", ["rooms:read"]),
    # 범위는 맞지만 다른 서버용으로 발급된 토큰
    make("other-server-token", "reader", ["docs:read"], resource=OTHER),
    # 쓸 수 있는 기한이 2001년에 끝난 토큰(초로 센 시각)
    make("expired-token", "reader", ["docs:read"], expires_at=1000000000),
]}


class StaticTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        found = KNOWN_TOKENS.get(token)
        if found is None:
            # 토큰 글자는 기록에 남기지 않는다
            logger.warning("모르는 토큰을 거절했습니다")
        return found


mcp = MCPServer(
    "hanbit-notes",
    log_level="WARNING",
    token_verifier=StaticTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl("https://auth.example.com"),
        resource_server_url=AnyHttpUrl(RESOURCE),
        # 모든 요청에 필요한 범위
        required_scopes=["docs:read"],
        # 클라이언트에 알리기만 하는 범위 목록
        scopes_supported=["docs:read", "docs:write"],
        # 이 서버용으로 발급된 토큰만 받는다
        validate_token_resource=True,
    ),
)

# 메모는 메모리에만 둔다. 서버를 끄면 사라진다
NOTES: list[str] = []


@mcp.tool()
def whoami() -> str:
    """지금 요청을 보낸 클라이언트의 이름과 권한 범위를 돌려준다."""
    token = get_access_token()
    if token is None:
        return "토큰 없는 연결"
    return token.client_id + " / " + ", ".join(token.scopes)


@mcp.tool()
def add_note(text: str) -> str:
    """메모 한 줄을 추가하고 지금까지의 메모 수를 돌려준다. docs:write 범위가 필요하다."""
    token = get_access_token()
    # SDK 는 required_scopes 만 본다. 도구별 범위는 도구가 직접 검사한다
    if token is None or "docs:write" not in token.scopes:
        raise ToolError("이 도구에는 docs:write 범위가 필요합니다.")
    # 여기까지 왔으면 권한이 확인된 요청이다
    NOTES.append(text)
    return "메모 " + str(len(NOTES)) + "건"


if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8302)
