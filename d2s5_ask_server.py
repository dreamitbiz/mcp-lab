# 되묻는 도구와 진행을 알리는 도구 — 실행 중에 클라이언트와 주고받는다
import sqlite3
from typing import Annotated

from pydantic import BaseModel, Field

from mcp.server import MCPServer
from mcp.server.mcpserver import (AcceptedElicitation, CancelledElicitation, Context, DeclinedElicitation,
                                  Elicit, ElicitationResult, Resolve)
from mcp.server.mcpserver.exceptions import ToolError

import labkit

# 서버 이름은 클라이언트가 연결할 때 받는다
mcp = MCPServer("hanbit-rooms-ask", log_level="WARNING")


def load_reservations() -> dict[int, str]:
    # 예약을 메모리로 옮겨 온다. 취소는 이 사본에만 하고 예제 DB 는 고치지 않는다
    con = sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)
    try:
        rows = con.execute("SELECT v.id, r.name, v.day, v.start, v.purpose FROM reservations v "
                           "JOIN rooms r ON r.id = v.room_id ORDER BY v.id").fetchall()
    finally:
        con.close()
    # 예약 번호 → 「회의실 날짜 시작 시각 쓰임」 한 줄
    return {r[0]: r[1] + " " + r[2] + " " + r[3] + " " + r[4] for r in rows}


# 서버가 떠 있는 동안 쓰는 사본
RESERVATIONS = load_reservations()


# 되물을 때 받을 답의 모양 — 한 겹짜리, 기본형만
class Confirm(BaseModel):
    ok: bool = Field(description="정말 취소할까요?")


# 리졸버: 도구보다 먼저 돈다. 도구의 인자 reservation_id 를 같은 이름으로 받는다
async def confirm_cancel(reservation_id: int) -> Confirm | Elicit[Confirm]:
    if reservation_id not in RESERVATIONS:
        return Confirm(ok=True)      # 취소할 것이 없으니 묻지 않는다. 오류는 도구가 알린다
    return Elicit("예약 「" + RESERVATIONS[reservation_id] + "」 을 취소할까요?", Confirm)


@mcp.tool()
async def cancel_reservation(
    reservation_id: int,
    answer: Annotated[ElicitationResult[Confirm], Resolve(confirm_cancel)],
) -> str:
    """회의실 예약을 번호로 취소한다. 취소하기 전에 사용자에게 확인을 받는다."""
    if reservation_id not in RESERVATIONS:
        # 없는 번호는 모델이 고쳐 부를 수 있는 오류로 알린다
        raise ToolError("예약 " + str(reservation_id) + "번은 없습니다.")
    match answer:
        case AcceptedElicitation(data=Confirm(ok=True)):
            # 수락했고 ok 도 켰을 때만 지운다
            return "취소했습니다: " + RESERVATIONS.pop(reservation_id)
        case AcceptedElicitation():
            # 수락했지만 ok 를 끈 채로 보낸 경우
            return "취소하지 않았습니다(확인 칸이 꺼져 있음)."
        case DeclinedElicitation():
            # 거절은 오류가 아니라 보통의 결과다
            return "취소하지 않았습니다(사용자가 거절함)."
        case CancelledElicitation():
            return "취소하지 않았습니다(사용자가 답하지 않고 닫음)."


@mcp.tool()
async def index_documents(ctx: Context) -> str:
    """사내 문서를 차례로 읽어 절 제목의 수를 센다. 문서마다 진행을 알린다."""
    # 문서가 몇 건인지 먼저 알아야 전체 수를 알릴 수 있다
    files = sorted(labkit.DOCS.glob("*.md"))
    sections = 0
    for done, path in enumerate(files, start=1):
        sections += path.read_text(encoding="utf-8").count("\n## ")
        # 듣는 쪽이 없어도 부른다 — 그때는 아무 일도 하지 않는다
        await ctx.report_progress(done, total=len(files), message=path.stem)
    return "문서 " + str(len(files)) + "건 · 절 " + str(sections) + "개"


if __name__ == "__main__":
    mcp.run()
