# 도구 목록과 스키마를 JSON 으로 펼친다 — Inspector CLI 의 tools/list 와 나란히 읽는다
import json

from mcp import Client

import labkit


async def main() -> None:
    # 서버 파일을 stdio 로 띄운다 — 점검 도구가 하는 일과 같다
    async with Client(labkit.stdio("d1s5_two_tools_server.py")) as client:
        tools = (await client.list_tools()).tools
        print("도구 수:", len(tools))

        # 서버가 등록한 순서대로 온다
        for tool in tools:
            # 규격의 이름(inputSchema)으로 바꿔 적는다. 파이썬에서는 input_schema 다
            card = {"name": tool.name, "description": tool.description, "inputSchema": tool.input_schema}
            print(json.dumps(card, ensure_ascii=False, indent=2))

        # 사람이 빨리 훑을 수 있게 꼭 필요한 값만 다시 뽑는다
        for tool in tools:
            required = tool.input_schema.get("required", [])
            optional = [k for k in tool.input_schema["properties"] if k not in required]
            print(tool.name, "· 꼭 필요:", required, "· 없어도 됨:", optional)

    print("확인: 기본값이 있는 limit 만 required 에서 빠졌습니다.")


if __name__ == "__main__":
    labkit.run(main)
