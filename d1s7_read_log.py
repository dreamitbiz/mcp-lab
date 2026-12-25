# 서버의 기록은 결과가 아니라 stderr 로 나온다 — 화면에서 둘을 갈라 읽는다
from mcp import Client

import labkit


async def main() -> None:
    # HANBIT_LOG=INFO 로 띄우면 평소보다 자세히 남긴다
    target = labkit.stdio("d1s7_errors_server.py", env={"HANBIT_LOG": "INFO"})
    async with Client(target) as client:
        # 1) 성공 — 결과에는 제목만, 기록에는 「찾습니다」 한 줄
        labkit.show("8번", await client.call_tool("notice_title", {"notice_id": 8}))

        # 2) 예상하지 못한 예외 — 결과는 짧고, 자세한 까닭은 기록에만 남는다
        labkit.show("홍보팀 평균", await client.call_tool("average_length", {"team": "홍보팀"}))

        # 3) 버그를 비켜 간 팀은 멀쩡히 돈다 — 서버는 앞의 실패로 멈추지 않았다
        labkit.show("인사팀 평균", await client.call_tool("average_length", {"team": "인사팀"}))

    # 기록만 파일로 모으려면: python d1s7_read_log.py 2> server.log
    print("확인: 결과에는 까닭이 없고, 화면에 섞여 나온 서버 기록에 ZeroDivisionError 가 있습니다.")


if __name__ == "__main__":
    labkit.run(main)
