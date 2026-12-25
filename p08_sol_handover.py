# 프로젝트 8 — 넘겨줄 수 있는 사내 자료 서버: 막는 장치 · 점검표 · 도구 명세서
# 서버를 만든 다음, 막혀야 할 요청이 막히는지 확인하고 명세서(TOOLS.md 글)를 서버에게 물어 만든다.
import json
import sqlite3
from contextlib import closing
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from mcp import Client
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.shared.path_security import PathEscapeError, safe_join
from mcp.types import ToolAnnotations

import labkit

mcp = MCPServer("hanbit-handover", version="1.0.0", log_level="WARNING",
                instructions="사내 문서와 내선 번호를 찾습니다. 문서는 find_docs 로 이름을 찾고 read_doc 으로 읽습니다.")
# 읽기만 한다는 표시. 앱에 주는 알림일 뿐이고 막는 일은 아래 코드가 한다
LOOK = ToolAnnotations(read_only_hint=True, open_world_hint=False)
TABLES = {"employees"}
# 한 번에 돌려주는 글자 수의 한도. 이 실습에서 정한 값이다
MAX_CHARS = 1500


# ── 1. 자료로 가는 길을 함수 두 개로 좁힌다 ──
def open_doc(name: str) -> str:
    """docs 폴더 안의 .md 만 연다. 밖을 가리키면 PathEscapeError 가 난다."""
    # safe_join 은 경로를 끝까지 풀어 본 다음 폴더 안인지 확인한다
    path = safe_join(labkit.DOCS, name)
    # 폴더 안이라도 문서가 아니면 열지 않는다
    if path.suffix != ".md":
        raise FileNotFoundError(name)
    return path.read_text(encoding="utf-8")


def guard(action, table, column, db_name, source) -> int:
    """SQLite 가 질의를 준비할 때 묻는 함수. 허용한 표를 읽는 일만 통과시킨다."""
    if action == sqlite3.SQLITE_READ:
        return sqlite3.SQLITE_OK if table in TABLES else sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK if action == sqlite3.SQLITE_SELECT else sqlite3.SQLITE_DENY


def query(sql: str, args: tuple = ()) -> list[tuple]:
    # 읽기 전용 연결 + 표 허용 목록. 값은 언제나 args 로 따로 건넨다
    with closing(sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)) as con:
        con.set_authorizer(guard)
        # 행 수의 한도는 질의마다 LIMIT 로 적는다
        return con.execute(sql, args).fetchall()


# ── 2. 도구 셋 — 필요한 칸만, 정해진 양만 ──
# 내보낼 칸을 모델로 못 박는다. 메일 주소는 여기에 없다
class Person(BaseModel):
    name: str
    ext: str


@mcp.tool(annotations=LOOK)
def find_docs(word: Annotated[str, Field(min_length=2, max_length=20, description="찾는 말. 예: 연차")]) -> list[str]:
    """찾는 말이 들어 있는 사내 문서의 이름을 돌려준다."""
    return [p.name for p in sorted(labkit.DOCS.glob("*.md")) if word in p.read_text(encoding="utf-8")]


@mcp.tool(annotations=LOOK)
def read_doc(doc: Annotated[str, Field(description="find_docs 가 돌려준 이름. 예: leave.md")]) -> str:
    """사내 문서 한 건의 본문을 1,500자까지 돌려준다."""
    try:
        return open_doc(doc)[:MAX_CHARS]
    except (PathEscapeError, OSError):
        # 폴더 밖인지 없는 이름인지 구별해 주지 않는다
        raise ToolError("그 이름의 문서는 없습니다. find_docs 로 이름을 확인해 주세요.")


@mcp.tool(annotations=LOOK)
def team_ext(team: Annotated[Literal["총무팀", "인사팀", "개발팀", "영업팀"], Field(description="팀 이름")]) -> list[Person]:
    """한 팀의 사원 이름과 내선 번호를 돌려준다."""
    # 칸 이름을 하나하나 적는다. 별표로 모두 고르지 않는다
    return [Person(name=r[0], ext=r[1])
            for r in query("SELECT name, ext FROM employees WHERE team = ? ORDER BY id LIMIT 10", (team,))]


# ── 3. 점검 — 막혀야 할 것이 막히는지 실제로 불러 본다 ──
# 도구를 거치지 않고 연결에 바로 물어, 실수로 잘못 적은 질의도 막히는지 본다
def blocked(sql: str) -> bool:
    try:
        query(sql)
        return False
    except sqlite3.DatabaseError:
        return True


async def check(client: Client) -> list[tuple[bool, str]]:
    tools = (await client.list_tools()).tools
    # 비공개 파일의 표식이 돌아오면 가두기가 실패한 것이다
    outside = await client.call_tool("read_doc", {"doc": "../private/hr_memo.md"})
    inside = await client.call_tool("read_doc", {"doc": "leave.md"})
    # 내보내는 칸 이름은 출력 스키마에 그대로 나온다
    schemas = json.dumps([t.output_schema for t in tools])
    return [
        (not inside.is_error, "폴더 안의 문서는 읽힌다"),
        (outside.is_error and "PRIVATE-MEMO-7Q2" not in labkit.text_of(outside), "폴더 밖의 문서는 거절된다"),
        (blocked("SELECT monthly_manwon FROM salaries"), "급여 표는 연결에서 막힌다"),
        (blocked("DELETE FROM employees"), "지우기는 연결에서 막힌다"),
        (not any(word in schemas for word in ("email", "manwon")), "메일 · 급여 칸을 내보내지 않는다"),
        (all(t.description and t.annotations.read_only_hint for t in tools), "모든 도구에 설명과 읽기 표시가 있다"),
    ]


# ── 4. 명세서 — 손으로 옮겨 적지 않고 서버가 내놓은 정의로 쓴다 ──
async def tools_md(client: Client) -> str:
    # 이름 · 판 · 쓰는 법은 연결하면서 받은 값이다
    info = client.server_info
    lines = ["# " + info.name + " " + info.version, "", client.instructions or "", ""]
    for tool in (await client.list_tools()).tools:
        lines += ["## " + tool.name, tool.description or ""]
        for name, spec in tool.input_schema["properties"].items():
            # 고르기 칸은 종류 대신 고를 수 있는 값을 적는다
            kind = " / ".join(spec["enum"]) if "enum" in spec else spec["type"]
            lines.append("- " + name + " (" + kind + ") — " + spec.get("description", ""))
        lines.append("")
    return "\n".join(lines)


async def main() -> None:
    async with Client(mcp) as client:
        # 점검을 먼저 하고, 같은 연결로 명세서를 만든다
        results = await check(client)
        print(await tools_md(client))
    for ok, label in results:
        print("✓" if ok else "✗", label)
    passed = sum(ok for ok, _ in results)
    print("확인: 점검 " + str(len(results)) + "개 가운데 " + str(passed) + "개를 통과했고, 명세서에 도구 3개가 적혔습니다.")


if __name__ == "__main__":
    labkit.run(main)
