# 프로젝트 4 — 회의실 예약을 주소로 읽는 리소스 서버
# 도구는 모델이, 리소스는 앱이 고른다. 「늘 같은 주소로 읽는 자료」를 리소스로 내놓는다.
import datetime
import json
import sqlite3

from mcp import Client, MCPError
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceNotFoundError

import labkit

mcp = MCPServer("hanbit-room-calendar", log_level="WARNING")


def query(sql: str, args: tuple = ()) -> list[dict]:
    # 읽기 전용으로 열고 값은 ? 자리에 따로 건넨다. 이 함수는 그대로 쓰면 된다
    con = sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, args)]
    finally:
        con.close()


# ── 1. 고정 주소 — 목록에 바로 나온다 ──
@mcp.resource("hanbit://rooms", title="회의실 목록", mime_type="application/json")
def room_list() -> list[dict]:
    """회의실의 이름 · 층 · 좌석 수와, 예약을 읽을 주소."""
    rows = query("SELECT name, floor, seats FROM rooms ORDER BY id")
    # 다음에 읽을 주소를 함께 주면 앱이 주소를 지어내지 않아도 된다
    return [dict(row, uri="hanbit://rooms/" + row["name"]) for row in rows]


# ── 2. 템플릿 — 중괄호 자리가 함수의 인자가 된다 ──
@mcp.resource("hanbit://rooms/{name}", title="회의실별 예약", mime_type="text/plain")
def room_bookings(name: str) -> str:
    """회의실 한 곳의 예약을 날짜와 시간 순서로 적은 글."""
    if not query("SELECT id FROM rooms WHERE name = ?", (name,)):
        # 예약이 없는 것과 회의실이 없는 것은 다르다. 없는 회의실만 오류로 알린다
        raise ResourceNotFoundError("「" + name + "」 회의실은 없습니다. hanbit://rooms 를 확인해 주세요.")
    rows = query("SELECT v.day, v.start, v.end, v.purpose FROM reservations v "
                 "JOIN rooms r ON r.id = v.room_id WHERE r.name = ? ORDER BY v.day, v.start", (name,))
    return "\n".join(r["day"] + " " + r["start"] + "~" + r["end"] + " " + r["purpose"] for r in rows)


@mcp.resource("hanbit://days/{day}", title="날짜별 예약", mime_type="text/plain")
def day_bookings(day: str) -> str:
    """하루의 모든 회의실 예약을 시간 순서로 적은 글. day 는 2026-12-15 꼴."""
    try:
        # 날짜 꼴이 아니면 DB 까지 가지 않고 여기서 되돌린다
        datetime.date.fromisoformat(day)
    except ValueError:
        raise ResourceNotFoundError("날짜는 2026-12-15 꼴로 적어 주세요.")
    rows = query("SELECT r.name, v.start, v.purpose FROM reservations v "
                 "JOIN rooms r ON r.id = v.room_id WHERE v.day = ? ORDER BY v.start", (day,))
    # 예약이 없는 날은 빈 글 대신 없다고 적는다
    return "\n".join(r["start"] + " " + r["name"] + " " + r["purpose"] for r in rows) or "예약이 없습니다."


# ── 3. 확인 — 목록에서 주소를 얻어 차례로 읽는다 ──
async def main() -> None:
    async with Client(mcp) as client:
        print("고정 주소:", [str(r.uri) for r in (await client.list_resources()).resources])
        # 자리가 있는 주소는 다른 목록에서 받는다
        templates = (await client.list_resource_templates()).resource_templates
        print("템플릿:", [t.uri_template for t in templates])

        # dict 의 list 를 돌려준 리소스는 JSON 글자로 온다
        # 목록을 읽고, 거기 적힌 주소를 그대로 따라간다
        listing = (await client.read_resource("hanbit://rooms")).contents[0].text
        for room in json.loads(listing):
            text = (await client.read_resource(room["uri"])).contents[0].text
            print(room["name"], str(room["seats"]) + "명 · 예약", len(text.splitlines()), "건")

        print("12월 15일:", (await client.read_resource("hanbit://days/2026-12-15")).contents[0].text.splitlines())
        # 앞은 성공, 뒤의 둘은 오류다. 리소스의 오류는 예외로 온다
        for uri in ("hanbit://days/2026-12-25", "hanbit://days/soon", "hanbit://rooms/바다"):
            try:
                print(uri, "→", (await client.read_resource(uri)).contents[0].text)
            except MCPError as error:
                print(uri, "→", error.code, error.message)

    print("확인: 네 회의실의 예약을 더하면 8건이고, 예약 없는 날은 성공 · 없는 회의실은 -32602 입니다.")


if __name__ == "__main__":
    labkit.run(main)
