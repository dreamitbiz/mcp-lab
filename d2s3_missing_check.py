# 읽을 수 없는 주소 네 가지 — 리소스의 오류는 예외(MCPError)로 온다
from mcp import Client, MCPError

import labkit
from d2s3_docs_server import mcp


async def main() -> None:
    # 앞의 하나는 내 함수가, 뒤의 셋은 SDK 가 거절한다
    cases = [
        ("문서 표에 없는 이름", "hanbit://docs/salary"),
        ("어느 틀에도 맞지 않는 주소", "hanbit://nope"),
        ("한 마디를 넘는 주소", "hanbit://docs/leave/old"),
        ("상위 폴더를 가리키는 주소", "hanbit://docs/.."),
    ]
    # 메모리 연결로 네 주소를 차례로 읽어 본다
    async with Client(mcp) as client:
        for label, uri in cases:
            # 도구와 달리 is_error 가 없다. try 로 받는다
            try:
                await client.read_resource(uri)
                print("[" + label + "] 읽힘")
            except MCPError as e:
                # code 는 오류 번호, message 는 까닭이다
                print("[" + label + "]", e.error.code, "·", e.error.message)

    print("확인: 네 주소 모두 내용 대신 -32602 오류가 옵니다.")


if __name__ == "__main__":
    labkit.run(main)
