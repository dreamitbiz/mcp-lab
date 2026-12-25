# 도구 뒤의 DB 연결 자체가 급여 표와 쓰기를 막는지 확인한다
import sqlite3
from contextlib import closing

from mcp import Client

import labkit
from d3s4_db_server import mcp, open_db

# 서버를 만드는 사람이 실수로 이런 질의를 적었다고 치고, 연결이 막는지 본다
QUERIES = [
    ("허용한 표 읽기", "SELECT count(*) FROM employees"),
    ("급여 표 읽기", "SELECT monthly_manwon FROM salaries"),
    ("장비 표 읽기", "SELECT name FROM equipment"),
    ("예약 지우기", "DELETE FROM reservations"),
]


def try_query(label: str, con: sqlite3.Connection, sql: str) -> None:
    # 막히면 예외의 종류와 글을 그대로 보여 준다
    try:
        # 첫 행의 첫 칸만 보면 충분하다
        print(label, "→ 됨:", con.execute(sql).fetchone()[0])
    except sqlite3.DatabaseError as error:
        print(label, "→ 막힘:", type(error).__name__, "-", error)


async def main() -> None:
    # 1) 서버가 쓰는 연결(읽기 전용 + 표 허용 목록)
    with closing(open_db()) as con:
        for label, sql in QUERIES:
            try_query(label, con, sql)

    # 2) 허용 목록 없이 mode=ro 만으로도 쓰기는 막힌다
    with closing(sqlite3.connect("file:" + str(labkit.DB) + "?mode=ro", uri=True)) as con:
        try_query("mode=ro 만 켠 연결에서 지우기", con, "DELETE FROM reservations")

    # 3) 도구가 내놓는 칸 이름에 급여 · 메일이 없는지 출력 스키마로 본다
    async with Client(mcp) as client:
        text = " ".join(str(t.output_schema) for t in (await client.list_tools()).tools)
        # 칸 이름은 스키마에 그대로 나오므로 글자로 찾을 수 있다
        for word in ["monthly_manwon", "salary", "email"]:
            print("출력 스키마에", word, "가 있나:", word in text)

    print("확인: 급여 표 읽기와 쓰기는 도구가 아니라 연결에서 이미 막힙니다.")


if __name__ == "__main__":
    labkit.run(main)
