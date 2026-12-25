# 생성된 입력 스키마를 읽고, 옳은 입력과 거절되는 입력을 차례로 보낸다
import json

from mcp import Client

import labkit
from d2s1_notice_search_server import mcp


async def main() -> None:
    # 메모리 연결 — 서버 객체에 바로 붙으니 프로세스도 포트도 없다
    async with Client(mcp) as client:
        # 1) 모델에게 가는 정보 — 이름 · 설명 · 입력 스키마
        tool = (await client.list_tools()).tools[0]
        print("이름:", tool.name)
        print("설명 첫 줄:", (tool.description or "").split("\n")[0])
        print("필수 인자:", tool.input_schema["required"])
        for name, prop in tool.input_schema["properties"].items():
            print(" ", name, "→", json.dumps(prop, ensure_ascii=False))

        # 2) 옳은 입력 — 선택 인자는 빼도 된다
        labkit.show("회의실", await client.call_tool("search_notices", {"keyword": "회의실"}))
        labkit.show("총무팀만 2건", await client.call_tool("search_notices", {"keyword": "월", "team": "총무팀", "limit": 2}))

        # 3) 거절되는 입력 — 함수가 실행되기 전에 SDK 가 막는다
        wrong = [
            ("범위 밖의 수", {"keyword": "휴무", "limit": 99}),
            ("없는 팀", {"keyword": "휴무", "team": "기획팀"}),
            ("빈 낱말", {"keyword": ""}),
            ("필수 인자 없음", {"team": "총무팀"}),
        ]
        for label, args in wrong:
            # 거절돼도 예외가 나지 않는다. 결과의 is_error 를 읽는다
            result = await client.call_tool("search_notices", args)
            # 오류 글의 셋째 줄에 까닭이 적혀 있다. 대괄호 뒤의 자세한 표기는 자른다
            reason = labkit.text_of(result).split("\n")[2].split(" [type=")[0].strip()
            print("[" + label + "] is_error =", result.is_error, "·", reason)

    print("확인: Field 와 Literal 이 스키마에 실리고, 어긋난 입력 네 가지가 모두 오류로 돌아옵니다.")


if __name__ == "__main__":
    labkit.run(main)
