# 리소스 목록 · 템플릿 목록을 받고, 주소로 내용을 읽는다
import json

from mcp import Client

import labkit
from d2s3_docs_server import mcp


async def main() -> None:
    # 메모리 연결 — 서버 객체에 바로 붙는다
    async with Client(mcp) as client:
        # 1) 고정 주소와 템플릿은 서로 다른 목록에 나온다
        for r in (await client.list_resources()).resources:
            print("리소스:", r.uri, "·", r.title, "·", r.mime_type)
        for t in (await client.list_resource_templates()).resource_templates:
            print("템플릿:", t.uri_template, "·", t.title, "·", t.mime_type)

        # 2) 문서 목록을 읽는다 — JSON 글자로 온다
        listing = (await client.read_resource("hanbit://docs")).contents[0]
        docs = json.loads(listing.text)
        print("문서", len(docs), "건 · 첫 건:", docs[0])

        # 3) 목록에서 고른 주소를 그대로 읽는다(앱이 하는 일을 흉내 낸다)
        chosen = next(d["uri"] for d in docs if d["title"] == "휴가 규정")
        doc = (await client.read_resource(chosen)).contents[0]
        print("읽은 주소:", doc.uri, "· 종류:", doc.mime_type, "·", len(doc.text), "자")
        print("첫 줄:", doc.text.split("\n")[0])

        # 4) 정수로 바뀌는 템플릿
        notice = (await client.read_resource("hanbit://notices/12")).contents[0]
        print("공지 12:", notice.text.split("\n")[0])

    print("확인: 고정 주소 1개와 템플릿 2개가 다른 목록에 나오고, 응답의 주소는 실제로 읽은 주소입니다.")


if __name__ == "__main__":
    labkit.run(main)
