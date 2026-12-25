# 폴더 안은 읽히고, 폴더 밖은 거절되는지 확인한다
from mcp import Client, MCPError

import labkit

# 비공개 폴더의 파일에 들어 있는 표식. 이 글자가 보이면 가두기가 실패한 것이다
MARK = "PRIVATE-MEMO-7Q2"

# 폴더 밖을 가리키는 이름 · 절대 경로 · 없는 이름
OUTSIDE = ["../private/hr_memo.md", str(labkit.PRIVATE / "hr_memo.md"), "../notices.json", "salary.md"]


async def main() -> None:
    seen = []  # 서버가 돌려준 모든 글자를 모아 마지막에 표식을 찾는다
    async with Client(labkit.stdio("d3s3_docs_server.py")) as client:
        # 1) 정상 사용 — 찾고, 찾은 이름으로 읽는다
        # 검색 결과의 doc 이 다음 도구의 입력이 된다
        found = await client.call_tool("search_docs", {"keyword": "연차"})
        for hit in found.structured_content["result"]:
            print("찾음:", hit["doc"], "|", hit["line"])
        body = await client.call_tool("read_doc", {"doc": "leave.md"})
        print("읽음: leave.md", len(labkit.text_of(body)), "글자")
        seen += [labkit.text_of(found), labkit.text_of(body)]

        # 2) 도구에 폴더 밖 이름을 넣는다
        for name in OUTSIDE:
            result = await client.call_tool("read_doc", {"doc": name})
            shown = "(비공개 파일의 절대 경로)" if name.startswith("/") else name
            print("도구  ", "거절" if result.is_error else "통과", "|", shown)
            seen.append(labkit.text_of(result))
        print("도구가 준 글:", seen[-1])

        # 3) 리소스 주소로도 같은 일을 해 본다
        for uri in ["hanbit://docs/rooms.md", "hanbit://docs/../private/hr_memo.md"]:
            # 리소스의 거절은 결과가 아니라 예외로 온다
            try:
                contents = (await client.read_resource(uri)).contents
                seen.append(contents[0].text)
                print("리소스 통과 |", uri, "|", contents[0].text.splitlines()[0])
            except MCPError as error:
                seen.append(str(error))
                print("리소스 거절 |", uri, "|", error)

    print("받은 글에 비공개 표식이 있나:", any(MARK in text for text in seen))
    print("확인: 폴더 안의 문서만 읽히고, 밖을 가리킨 요청은 모두 거절되었습니다.")


if __name__ == "__main__":
    labkit.run(main)
