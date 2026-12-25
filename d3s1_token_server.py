# 같은 공지 도구를 HTTP 로 — 토큰이 있어야 들어온다
from pydantic import AnyHttpUrl

from mcp.server import MCPServer
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings

import labkit

# 클라이언트가 접속하는 바로 그 주소. 토큰이 「어디용인지」를 이 글자로 비교한다
RESOURCE = "http://127.0.0.1:8301/mcp"

# 실습용 고정 표. 실제 서버는 서명 검증이나 인가 서버에 묻는 방법을 쓴다
KNOWN_TOKENS = {
    "reader-token": AccessToken(token="reader-token", client_id="reader",
                                scopes=["notices:read"], resource=RESOURCE),
}


class StaticTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        # 아는 토큰이면 내용을, 모르면 None 을 돌려준다(None 이면 401)
        return KNOWN_TOKENS.get(token)


# token_verifier 와 auth 는 언제나 함께 준다
mcp = MCPServer(
    "hanbit-board-http",
    log_level="WARNING",
    token_verifier=StaticTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl("https://auth.example.com"),  # 예시 주소 — 실제로는 없다
        resource_server_url=AnyHttpUrl(RESOURCE),
        # 들어오는 토큰이 모두 갖춰야 하는 범위
        required_scopes=["notices:read"],
        # 다른 서버용으로 발급된 토큰은 받지 않는다
        validate_token_resource=True,
    ),
)


@mcp.tool()
def team_notices(team: str) -> list[str]:
    """팀 이름(예: 총무팀)으로 그 팀이 올린 공지의 제목 목록을 돌려준다."""
    return [n["title"] for n in labkit.load_notices() if n["team"] == team]


# 전송 방식과 포트는 생성자가 아니라 run() 에 준다
if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8301)
