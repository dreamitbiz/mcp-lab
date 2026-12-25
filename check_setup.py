# 준비 확인 — 파이썬 판, SDK 판, 예제 자료를 보고 서버 하나를 불러 본다
import sys
from importlib.metadata import PackageNotFoundError, version

# 1) 파이썬 판 — SDK 가 3.11 이상을 요구한다
py = sys.version_info
print("파이썬:", str(py.major) + "." + str(py.minor) + "." + str(py.micro))
if py < (3, 11):
    sys.exit("멈춤: 파이썬 3.11 이상이 필요합니다. 환경설정 화면의 1번을 다시 보세요.")

# 2) SDK 판 — 가상 환경을 켜지 않았으면 여기서 멈춘다
try:
    sdk = version("mcp")
except PackageNotFoundError:
    sys.exit("멈춤: mcp 가 없습니다. 가상 환경을 켠 다음 pip install -r requirements.txt 를 실행하세요.")
print("SDK(mcp):", sdk)

import labkit
from mcp import Client
from mcp.server import MCPServer

if sdk != labkit.SDK_VERSION_CHECKED:
    print("알림: 실습 코드는 mcp " + labkit.SDK_VERSION_CHECKED + " 로 확인했습니다. 판이 다르면 결과가 다를 수 있습니다.")

# 3) 예제 자료 — 없으면 make_data.py 로 다시 만든다
missing = [p.name for p in (labkit.DOCS, labkit.NOTICES, labkit.DB) if not p.exists()]
if missing:
    sys.exit("멈춤: 예제 자료가 없습니다(" + ", ".join(missing) + "). python make_data.py 를 실행하세요.")
print("예제 자료: 문서", len(list(labkit.DOCS.glob("*.md"))), "개 · 공지", len(labkit.load_notices()), "건")

# 4) 도구 하나짜리 서버를 만들어 메모리 연결로 불러 본다
mcp = MCPServer("setup-check", log_level="WARNING")


@mcp.tool()
def count_notices() -> int:
    """한빛상사 공지가 모두 몇 건인지 돌려준다."""
    return len(labkit.load_notices())


async def main() -> None:
    async with Client(mcp) as client:
        result = await client.call_tool("count_notices", {})
        print("규격 판:", client.protocol_version, "· 도구 결과:", labkit.text_of(result))
    print("확인: 준비가 끝났습니다. 강의안 1부 1교시부터 시작하세요.")


if __name__ == "__main__":
    labkit.run(main)
