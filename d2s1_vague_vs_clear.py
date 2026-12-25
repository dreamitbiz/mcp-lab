# 같은 일을 하는 도구 두 개 — 모델에게 보이는 정보가 얼마나 다른지 비교한다
import json
from typing import Annotated

from pydantic import Field

from mcp import Client
from mcp.server import MCPServer

import labkit

# 비교만 할 서버라서 도구의 몸통은 비워 두다시피 했다
demo = MCPServer("compare-tools", log_level="WARNING")


# 나쁜 예: 이름이 넓고, 인자가 한 글자이고, 언제 쓰는지 적혀 있지 않다
@demo.tool()
def search(q: str, n: int = 5) -> str:
    """검색한다."""
    return "나쁜 예의 결과"


# 좋은 예: 무엇을 찾는지 이름에 있고, 설명과 인자에 쓰임이 적혀 있다
@demo.tool()
def search_notices(
    keyword: Annotated[str, Field(description="제목과 본문에서 찾을 낱말 하나. 예: 휴무")],
    limit: Annotated[int, Field(ge=1, le=10, description="돌려줄 공지의 최대 건수.")] = 5,
) -> str:
    """한빛상사 사내 공지를 낱말로 찾는다. 회사 일정이나 휴무를 물을 때 쓴다."""
    return "좋은 예의 결과"


async def main() -> None:
    # 메모리 연결로 도구 목록만 받는다. 도구를 부르지는 않는다
    async with Client(demo) as client:
        for tool in (await client.list_tools()).tools:
            # 모델이 도구를 고를 때 읽는 것은 아래 세 가지다(함수의 몸통은 보이지 않는다)
            print("이름:", tool.name)
            print("  설명:", tool.description)
            # 인자 이름마다 어떤 정보가 실렸는지 그대로 찍는다
            props = tool.input_schema["properties"]
            print("  인자:", json.dumps(props, ensure_ascii=False))
            # description 이 있는 인자만 골라 센다
            described = [k for k, v in props.items() if "description" in v]
            print("  설명이 붙은 인자:", len(described), "/", len(props))

    print("확인: 두 도구의 인자는 모두 두 개인데, 설명이 붙은 인자는 0개와 2개로 다릅니다.")


if __name__ == "__main__":
    labkit.run(main)
