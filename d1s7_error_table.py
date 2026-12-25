# 실패 다섯 가지를 차례로 내고, 어떤 모양으로 돌아오는지 표로 만든다
from mcp import Client, MCPError

import labkit

# 이름표 · 부를 도구 · 넘길 값. 없는 도구는 이름을 일부러 틀리게 적었다
CASES = [
    ("정상", "notice_title", {"notice_id": 8}),
    ("ToolError", "notice_title", {"notice_id": 50}),
    ("그 밖의 예외", "average_length", {"team": "홍보팀"}),
    ("잘못된 인자", "notice_title", {"notice_id": "여덟"}),
    ("없는 도구", "notice_titel", {"notice_id": 8}),
    ("MCPError", "closed_board", {}),
]


async def main() -> None:
    async with Client(labkit.stdio("d1s7_errors_server.py")) as client:
        for label, name, args in CASES:
            # 대부분은 결과로 돌아오므로 is_error 를 본다
            try:
                result = await client.call_tool(name, args)
            except MCPError as e:
                # MCPError 만 예외로 튀어나온다 — async with 안에서 바로 잡는다
                print(label, "| 예외", type(e).__name__, "|", e.code, e.message)
                continue
            kind = "결과 is_error=" + str(result.is_error)
            # 검증 오류는 여러 줄이라 앞의 세 줄만 한 줄로 잇는다
            text = " / ".join(s.strip() for s in labkit.text_of(result).split("\n")[:3])
            # 표 한 줄 = 이름표 | 돌아온 모양 | 글자
            print(label, "|", kind, "|", text)

    print("확인: 다섯 가지 실패 가운데 예외로 온 것은 MCPError 하나뿐입니다.")


if __name__ == "__main__":
    labkit.run(main)
