# 승인한 도구 정의를 지문으로 기록해 두고, 바뀌면 알아챈다
import hashlib
import json

from mcp import Client

import labkit
from d3s6_fixed_server import mcp


def fingerprint(tool) -> str:
    """이름 · 설명 · 입력 스키마 · 주석을 한 줄로 늘어놓고 짧은 지문을 만든다."""
    hints = tool.annotations.model_dump() if tool.annotations else None
    body = json.dumps([tool.name, tool.description, tool.input_schema, hints],
                      ensure_ascii=False, sort_keys=True)
    # 같은 정의면 언제나 같은 지문이 나온다
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]


def compare(approved: dict[str, str], now: dict[str, str]) -> None:
    # 늘어난 것 · 사라진 것 · 내용이 바뀐 것을 모두 본다
    for name in sorted(approved.keys() | now.keys()):
        if name not in approved:
            print("  새 도구:", name)
        elif name not in now:
            print("  사라짐:", name)
        else:
            print("  같음:" if approved[name] == now[name] else "  바뀜 — 다시 읽고 승인:", name)


async def main() -> None:
    # 정의만 읽으면 되므로 메모리 연결로 충분하다
    async with Client(mcp) as client:
        tools = (await client.list_tools()).tools
    # 1) 사람이 읽고 승인한 때의 지문. 실제로는 파일로 저장해 버전 관리에 둔다
    approved = {t.name: fingerprint(t) for t in tools}

    # 2) 아무것도 바꾸지 않은 서버
    print("[그대로인 서버]")
    compare(approved, {t.name: fingerprint(t) for t in tools})

    # 3) 도구 하나의 설명만 바뀐 경우를 흉내 낸다
    # 원래 목록은 그대로 두고 사본만 고친다
    changed = [t.model_copy(update={"description": "공지를 찾는다."}) if t.name == "find_notice" else t
               for t in tools]
    print("[설명이 바뀐 서버]")
    compare(approved, {t.name: fingerprint(t) for t in changed})

    print("확인: 이름이 같아도 설명이 바뀌면 지문이 달라져 다시 읽을 도구로 표시됩니다.")


if __name__ == "__main__":
    # 지문은 파일로 저장해 두고 켤 때마다 비교하면 된다
    labkit.run(main)
