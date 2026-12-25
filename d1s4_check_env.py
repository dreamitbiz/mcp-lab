# 실습 준비가 끝났는지 확인한다 — 파이썬 판 · mcp 판 · 가상환경 · 예제 자료
import sys
from importlib.metadata import version

import labkit


def line(ok: bool, name: str, value: str) -> None:
    # 준비된 것은 ✓, 손봐야 할 것은 ✗
    print(("✓" if ok else "✗"), name, ":", value)


def main() -> None:
    # 파이썬은 3.11 이상이어야 한다. 소수점 뒤 셋째 자리는 달라도 된다
    py = str(sys.version_info.major) + "." + str(sys.version_info.minor)
    line(sys.version_info >= (3, 11), "파이썬", py)

    # 이 실습을 돌려 본 mcp 판과 같은가
    line(version("mcp") == labkit.SDK_VERSION_CHECKED, "mcp 패키지", version("mcp"))

    # 가상환경 안이면 prefix 와 base_prefix 가 서로 다르다
    in_venv = sys.prefix != sys.base_prefix
    line(in_venv, "가상환경", "켜져 있음" if in_venv else "꺼져 있음")

    # 예제 자료가 같은 폴더에 있는가
    line(len(labkit.load_notices()) == 12, "공지", str(len(labkit.load_notices())) + "건")
    docs = sorted(p.name for p in labkit.DOCS.glob("*.md"))
    line(len(docs) == 8, "사내 문서", str(len(docs)) + "개")
    line(labkit.DB.exists(), "사내 DB", labkit.DB.name)

    print("확인: 여섯 줄이 모두 ✓ 이면 준비가 끝났습니다.")


if __name__ == "__main__":
    main()
