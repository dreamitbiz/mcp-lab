# 프로젝트 6 — 진행을 알리는 문서 색인 서버를 HTTP 로
# 파일 하나가 두 역할을 한다. HANBIT_ROLE 이 server 이면 HTTP 서버로, 아니면 확인하는 쪽으로 돈다.
import os
from pathlib import Path

import anyio
from pydantic import BaseModel, Field

from mcp import Client
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

import labkit

PORT = 8906
mcp = MCPServer("hanbit-index", log_level="WARNING")


# ── 1. 결과의 모양 — 이 클래스가 출력 스키마가 된다 ──
class IndexReport(BaseModel):
    documents: int = Field(description="색인한 문서 수")
    sections: int = Field(description="색인한 절의 수")


class Section(BaseModel):
    doc: str
    heading: str


# 색인은 서버가 떠 있는 동안 메모리에만 둔다
INDEX: list[tuple[Section, str]] = []


# ── 2. 오래 걸리는 도구 — 문서마다 진행을 알린다 ──
@mcp.tool()
async def build_index(ctx: Context) -> IndexReport:
    """사내 문서를 절 단위로 나눠 색인한다. find_sections 를 쓰기 전에 한 번 부른다."""
    files = sorted(labkit.DOCS.glob("*.md"))
    # 다시 불러도 두 번 쌓이지 않게 비우고 시작한다
    INDEX.clear()
    for done, path in enumerate(files, start=1):
        # 첫 조각은 문서 제목이라 버리고, 나머지가 절이다
        for part in path.read_text(encoding="utf-8").split("\n## ")[1:]:
            heading, body = part.split("\n", 1)
            INDEX.append((Section(doc=path.name, heading=heading), body))
        # 듣는 쪽이 없어도 부른다. 그때는 아무 일도 하지 않는다
        await ctx.report_progress(done, total=len(files), message=path.name)
    return IndexReport(documents=len(files), sections=len(INDEX))


@mcp.tool()
def find_sections(word: str) -> list[Section]:
    """색인에서 낱말이 들어 있는 절의 문서 이름과 제목을 돌려준다."""
    if not INDEX:
        # 무엇을 먼저 해야 하는지 적어 모델이 순서를 고칠 수 있게 한다
        raise ToolError("색인이 비어 있습니다. build_index 를 먼저 불러 주세요.")
    return [section for section, body in INDEX if word in section.heading + body]


# ── 3. 확인 — HTTP 로 띄워 부른다 ──
async def main() -> None:
    seen: list[str] = []

    # 진행 알림이 올 때마다 불린다. 숫자는 1.0 꼴로 올 수 있어 int 로 바꾼다
    async def on_progress(progress: float, total: float | None, message: str | None) -> None:
        seen.append(str(int(progress)) + "/" + str(int(total or 0)) + " " + str(message))

    # 이 파일을 서버 역할로 한 번 더 띄운다. 블록이 끝나면 꺼진다
    with labkit.http_server(Path(__file__).name, PORT, env={"HANBIT_ROLE": "server"}) as url:
        async with Client(url) as client:
            # 순서를 어기고 찾기부터 불러 본다
            labkit.show("색인 전", await client.call_tool("find_sections", {"word": "팀장"}))
            report = await client.call_tool("build_index", {}, progress_callback=on_progress)
            # 알림과 응답은 따로 온다. 마지막 알림이 닿을 때까지 잠깐(길어도 5초) 기다린다
            with anyio.move_on_after(5):
                while len(seen) < 8:
                    await anyio.sleep(0.02)
            print("진행:", seen[0], "…", seen[-1], "· 알림", len(seen), "개")
            print("색인 결과:", report.structured_content)

        # 새로 접속해도 같은 서버 프로세스이므로 색인이 남아 있다
        async with Client(url) as client:
            found = await client.call_tool("find_sections", {"word": "팀장"})
            for item in found.structured_content["result"]:
                print("찾음:", item["doc"], "·", item["heading"])

    print("확인: 진행 알림 8개가 오고, 새로 접속한 클라이언트도 만들어 둔 색인에서 절을 찾습니다.")


if __name__ == "__main__":
    if os.environ.get("HANBIT_ROLE") == "server":
        mcp.run(transport="streamable-http", port=PORT)
    else:
        labkit.run(main)
