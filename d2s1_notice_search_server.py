# 한빛상사 공지 검색 서버 — 이름 · 설명 · 입력 스키마를 다듬은 도구 하나
from typing import Annotated, Literal

from pydantic import Field

from mcp.server import MCPServer

import labkit

# 서버 이름은 클라이언트가 연결할 때 받는다. 기록은 경고부터만 남긴다
mcp = MCPServer("hanbit-notice-search", log_level="WARNING")

# 고를 수 있는 값이 정해져 있으면 Literal 로 적는다 — 스키마에 enum 으로 실린다
Team = Literal["총무팀", "인사팀", "개발팀", "영업팀"]


@mcp.tool()
def search_notices(
    # 필수 인자: 기본값이 없다. 빈 글자는 받지 않는다
    keyword: Annotated[
        str,
        Field(min_length=1, max_length=30, description="제목과 본문에서 찾을 낱말 하나. 예: 휴무, 회의실"),
    ],
    # 선택 인자: 기본값이 있으면 required 에서 빠진다
    team: Annotated[Team | None, Field(description="공지를 낸 팀. 비워 두면 모든 팀에서 찾는다.")] = None,
    # 숫자에는 범위를 준다 — ge 는 이상, le 는 이하
    limit: Annotated[int, Field(ge=1, le=10, description="돌려줄 공지의 최대 건수.")] = 5,
) -> str:
    """한빛상사 사내 공지를 낱말로 찾아 번호 · 날짜 · 팀 · 제목을 최신순으로 돌려준다.

    일정 · 휴무 · 공사처럼 회사가 알린 소식을 물을 때 쓴다. 본문 전체는 돌려주지 않는다.
    """
    found = []
    for n in labkit.load_notices():
        if team is not None and n["team"] != team:
            continue
        # 제목이나 본문 어느 쪽에 있어도 찾은 것으로 본다
        if keyword in n["title"] or keyword in n["body"]:
            found.append(n)
    # 날짜 글자는 연-월-일 순서라서 글자 그대로 정렬해도 최신순이 된다
    found.sort(key=lambda n: n["date"], reverse=True)
    if not found:
        return "찾은 공지가 없습니다. 더 짧은 낱말로 다시 찾아 주세요."
    lines = [str(n["id"]) + "번 · " + n["date"] + " · " + n["team"] + " · " + n["title"] for n in found[:limit]]
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run()
