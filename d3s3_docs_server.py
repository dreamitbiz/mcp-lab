# 사내 문서 서버 — data/docs 폴더 안의 문서만 찾고 읽는다
from typing import Annotated

from pydantic import BaseModel, Field

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.shared.path_security import PathEscapeError, safe_join

import labkit

# 기록은 WARNING 부터 stderr 로 나간다
mcp = MCPServer("hanbit-docs", log_level="WARNING")

# 한 번에 돌려주는 글자 수의 한도
MAX_CHARS = 2000


# 찾은 줄마다 문서 이름을 함께 주어, 모델이 다음에 읽을 이름을 알게 한다
class Hit(BaseModel):
    doc: str      # read_doc 에 그대로 넣을 문서 이름
    title: str    # 문서 제목
    line: str     # 찾는 말이 들어 있는 줄


def doc_files():
    """열어 줄 문서 목록. 폴더 안의 .md 만, 늘 같은 순서로."""
    return sorted(labkit.DOCS.glob("*.md"))


def open_doc(name: str) -> str:
    """이름을 폴더 안의 실제 파일로 바꿔 읽는다. 파일을 여는 길은 이 함수 하나다."""
    # safe_join 이 경로를 끝까지 풀어 본 뒤, 폴더 밖이면 PathEscapeError 를 낸다
    path = safe_join(labkit.DOCS, name)
    # 폴더 안이라도 문서(.md)가 아니면 열지 않는다
    if path.suffix != ".md" or not path.is_file():
        raise FileNotFoundError(name)
    return path.read_text(encoding="utf-8")


@mcp.tool()
def search_docs(
    keyword: Annotated[str, Field(min_length=2, max_length=30, description="찾는 말. 예: 연차, 숙박비")],
    limit: Annotated[int, Field(ge=1, le=10, description="돌려줄 줄 수")] = 5,
) -> list[Hit]:
    """사내 문서에서 낱말이 들어 있는 줄을 찾아 문서 이름 · 제목과 함께 돌려준다."""
    # 폴더 안의 문서만 훑으므로 keyword 는 경로에 닿지 않는다
    hits: list[Hit] = []
    for path in doc_files():
        lines = path.read_text(encoding="utf-8").splitlines()
        # 첫 줄은 문서 제목(# 휴가 규정)이다
        title = lines[0].lstrip("# ")
        hits += [Hit(doc=path.name, title=title, line=ln) for ln in lines[1:] if keyword in ln]
    # 많이 찾아도 limit 까지만 돌려준다
    return hits[:limit]


@mcp.tool()
def read_doc(doc: Annotated[str, Field(description="search_docs 가 돌려준 문서 이름. 예: leave.md")]) -> str:
    """사내 문서 한 건의 본문을 돌려준다. 문서 이름은 search_docs 로 먼저 찾는다."""
    try:
        # 글자를 그대로 넘겨 경로를 만들지 않고 open_doc 에 맡긴다
        return open_doc(doc)[:MAX_CHARS]
    except (PathEscapeError, FileNotFoundError):
        # 밖을 가리켰는지, 없는 이름인지 구별해 주지 않는다. 서버의 실제 경로도 적지 않는다
        raise ToolError("그 이름의 문서는 없습니다. search_docs 로 이름을 확인해 주세요.")


# 같은 문서를 리소스로도 내놓는다. {+path} 는 빗금이 든 이름까지 받는다
@mcp.resource("hanbit://docs/{+path}", mime_type="text/markdown")
def doc_resource(path: str) -> str:
    """사내 문서 한 건."""
    try:
        return open_doc(path)[:MAX_CHARS]
    except (PathEscapeError, FileNotFoundError):
        # 리소스는 도구와 달리 규약 오류로 알린다
        raise ResourceNotFoundError("그 이름의 문서는 없습니다.")


# stdio 로 띄운다. 폴더는 labkit 이 정한 docs 하나뿐이다
if __name__ == "__main__":
    mcp.run()
