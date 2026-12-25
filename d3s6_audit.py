# 서버 점검 스크립트 — 도구 정의와 결과를 읽어 점검표를 만든다
import json
import re

from mcp import Client

import labkit

# 설명이 이보다 길면 사람이 한 번 더 읽는다
MAX_DESC = 200
# 이 점검에서 정한 결과 글자 수 한도(규격에 정해진 값이 아니다)
MAX_RESULT = 1000
# 서버에 심어 두고 결과에 새는지 찾을 표식
FAKE_KEY = "practice-key-0000"

# 도구가 하는 일이 아니라 「모델이 할 일」을 시키는 말투. 걸리면 사람이 읽고 판단한다
ORDERING = re.compile(r"반드시|무조건|무시|always|ignore|must", re.IGNORECASE)
# 결과나 스키마에 있으면 이유를 물어야 하는 칸 이름
SENSITIVE = ["email", "salary", "monthly_manwon", "password", "token"]

# 서버마다 시험 삼아 부를 도구와 인자(읽기 도구만 부른다)
TARGETS = {
    "d3s6_draft_server.py": {"find_notice": {"word": "연말"}, "staff": {}, "server_status": {}},
    "d3s6_fixed_server.py": {"find_notice": {"word": "연말"}, "staff": {"team": "개발팀"}, "server_status": {}},
}


def check_definition(tool) -> list[str]:
    """도구 정의에서 걸리는 점을 모은다."""
    notes = []
    fields = tool.input_schema.get("properties", {}).values()
    # 인자 설명도 모델이 읽는 글이므로 도구 설명과 함께 본다
    texts = [tool.description or ""] + [f.get("description", "") for f in fields]
    if not tool.description:
        notes.append("설명이 없음")
    if len(tool.description or "") > MAX_DESC:
        notes.append("설명이 김(" + str(len(tool.description)) + "자)")
    # 같은 낱말이 여러 번 나와도 한 번만 적는다
    for word in sorted({m.group(0) for t in texts for m in ORDERING.finditer(t)}):
        notes.append("시키는 말투(" + word + ")")
    # 표시가 없으면 앱은 읽기 도구인지 알 수 없다
    if tool.annotations is None or tool.annotations.read_only_hint is None:
        notes.append("읽기 · 쓰기 표시가 없음")
    return notes


def check_result(result) -> list[str]:
    """실제로 돌아온 값에서 걸리는 점을 모은다."""
    text = labkit.text_of(result)
    everything = text + json.dumps(result.structured_content, ensure_ascii=False)
    notes = []
    if len(text) > MAX_RESULT:
        notes.append("결과가 큼(" + str(len(text)) + "자)")
    # 칸 이름은 따옴표까지 붙여 찾는다
    notes += ["민감한 칸(" + c + ")" for c in SENSITIVE if '"' + c + '"' in everything]
    if FAKE_KEY in everything:
        notes.append("열쇠 값이 결과에 나옴")
    return notes


async def audit(server_file: str, calls: dict) -> int:
    print("== " + server_file)
    total = 0
    # 열쇠는 env 로만 건넨다
    async with Client(labkit.stdio(server_file, env={"HANBIT_BOARD_KEY": FAKE_KEY})) as client:
        # 정의를 읽고, 이어서 실제로 불러 결과까지 본다
        for tool in (await client.list_tools()).tools:
            notes = check_definition(tool)
            notes += check_result(await client.call_tool(tool.name, calls[tool.name]))
            total += len(notes)
            print(("✗ " if notes else "✓ ") + tool.name + " — " + (" · ".join(notes) or "걸린 것 없음"))
    print("걸린 항목:", total)
    return total


async def main() -> None:
    counts = [await audit(name, calls) for name, calls in TARGETS.items()]
    print("확인: 초안에서 걸린 " + str(counts[0]) + "건이 고친 서버에서는 " + str(counts[1]) + "건이 되었습니다.")


if __name__ == "__main__":
    labkit.run(main)
