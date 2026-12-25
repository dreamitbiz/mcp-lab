# 경로 검사 세 가지를 나란히 놓고 어느 것이 경계가 되는지 본다
import tempfile
from pathlib import Path

from mcp.shared.path_security import PathEscapeError, safe_join

import labkit


def by_text(base: Path, name: str) -> bool:
    # 글자만 비교한다. 이름이 비슷한 이웃 폴더를 가려내지 못한다
    return str((base / name).resolve()).startswith(str(base))


def by_path(base: Path, name: str) -> bool:
    # 끝까지 풀어 본 경로가 폴더 「안」에 있는지 경로로 비교한다
    return (base / name).resolve().is_relative_to(base)


def by_sdk(base: Path, name: str) -> bool:
    # SDK 의 safe_join. 밖이면 예외가 난다
    try:
        safe_join(base, name)
        return True
    except PathEscapeError:
        return False


async def main() -> None:
    # 예제 자료를 건드리지 않게 임시 폴더에서 해 본다
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        for folder in ["docs", "docs_old", "private"]:
            (root / folder).mkdir()
            (root / folder / "memo.md").write_text("# " + folder, encoding="utf-8")
        # 열어 줄 폴더는 docs 하나다
        base = root / "docs"
        # 폴더 안에 있지만 바깥 파일로 이어지는 바로 가기(심볼릭 링크)
        (base / "link.md").symlink_to(root / "private" / "memo.md")

        names = ["memo.md", "../private/memo.md", "../docs_old/memo.md", "link.md"]
        # 허용이면 그 이름의 파일을 열어 주게 된다
        print("이름 | 글자 비교 | is_relative_to | safe_join")
        for name in names:
            marks = ["허용" if check(base, name) else "거절" for check in (by_text, by_path, by_sdk)]
            print(" | ".join([name] + marks))

    print("확인: 글자 비교는 docs_old 를 허용하지만, 경로를 풀어 비교한 두 방법은 거절합니다.")


if __name__ == "__main__":
    labkit.run(main)
