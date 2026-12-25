# 파이썬 클라이언트로 TypeScript 서버를 부른다 — 언어가 달라도 규격이 같으면 붙는다
import json, sys
import anyio
from mcp import Client, StdioServerParameters

async def main():
    params = StdioServerParameters(command="node", args=["build/index.js", sys.argv[1]])
    async with Client(params) as client:
        print("판:", client.protocol_version, "· 서버:", client.server_info.name, client.server_info.version)
        for t in (await client.list_tools()).tools:
            print("도구:", t.name, "|", t.description)
            print(json.dumps(t.input_schema, ensure_ascii=False))
        for n in (12, 99):
            r = await client.call_tool("get_notice", {"notice_id": n})
            print(n, "is_error=", r.is_error, "|", r.content[0].text.replace("\n", " / "), "| structured=", r.structured_content)
        r = await client.call_tool("get_notice", {"notice_id": "열둘"})
        print("잘못된 인자 is_error=", r.is_error, "|", r.content[0].text[:200].replace("\n", " "))
anyio.run(main)
