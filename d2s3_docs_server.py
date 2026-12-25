# 한빛상사 문서 리소스 서버 — 고정 주소 하나와 템플릿 두 개
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceNotFoundError

import labkit

# 서버 이름은 클라이언트가 연결할 때 받는다
mcp = MCPServer("hanbit-docs", log_level="WARNING")


def doc_files() -> dict:
    # 이름 → 파일. 이 표에 있는 이름만 열어 준다(받은 글자로 경로를 만들지 않는다)
    return {p.stem: p for p in sorted(labkit.DOCS.glob("*.md"))}


# 1) 고정 주소 — resources/list 에 나온다. dict 의 list 를 돌려주면 JSON 글자가 된다
@mcp.resource("hanbit://docs", title="사내 문서 목록", mime_type="application/json")
def list_docs() -> list[dict[str, str]]:
    """읽을 수 있는 사내 문서의 주소와 제목."""
    result = []
    for name, path in doc_files().items():
        # 문서의 첫 줄은 「# 제목」 꼴이다. 앞의 기호를 떼고 제목만 쓴다
        first_line = path.read_text(encoding="utf-8").split("\n")[0]
        result.append({"uri": "hanbit://docs/" + name, "title": first_line.removeprefix("# ")})
    return result


# 2) 템플릿 — 중괄호 안의 이름과 함수 인자의 이름이 같아야 한다
@mcp.resource("hanbit://docs/{name}", title="사내 문서 한 건", mime_type="text/markdown")
def read_doc(name: str) -> str:
    """사내 문서 한 건의 본문. name 은 문서 목록에 있는 이름이다."""
    path = doc_files().get(name)
    if path is None:
        # 없는 자료는 빈 글로 얼버무리지 않고 없다고 알린다
        raise ResourceNotFoundError("문서 " + name + " 은(는) 없습니다. hanbit://docs 에서 이름을 확인해 주세요.")
    return path.read_text(encoding="utf-8")


# 3) 인자를 int 로 적으면 주소 속 글자를 정수로 바꿔 준다
@mcp.resource("hanbit://notices/{notice_id}", title="공지 한 건", mime_type="text/plain")
def read_notice(notice_id: int) -> str:
    """공지 한 건의 날짜 · 제목 · 본문."""
    for n in labkit.load_notices():
        if n["id"] == notice_id:
            return n["date"] + " " + n["title"] + "\n" + n["body"]
    raise ResourceNotFoundError("공지 " + str(notice_id) + "번은 없습니다.")


if __name__ == "__main__":
    mcp.run()
