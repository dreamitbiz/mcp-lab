# 연결을 몇 개 만들어야 하는가 — 따로 잇기와 표준 하나로 잇기를 세어 비교한다
import labkit


def one_by_one(apps: int, sources: int) -> int:
    # 표준이 없으면 앱마다 자료마다 연결 코드를 따로 쓴다
    return apps * sources


def with_standard(apps: int, sources: int) -> int:
    # 표준이 있으면 앱은 클라이언트를 한 번, 자료는 서버를 한 번 만든다
    return apps + sources


async def main() -> None:
    # 앱 수와 자료 수는 예를 들어 정한 값이다
    cases = [(1, 1), (2, 3), (3, 5), (5, 8), (10, 20)]
    print("앱 | 자료 | 따로 잇기 | 표준으로 잇기")
    for apps, sources in cases:
        print(apps, "|", sources, "|", one_by_one(apps, sources), "|", with_standard(apps, sources))

    # 앱이 5개일 때 사내 자료를 하나 더 붙이면 일이 얼마나 느는가
    more_each = one_by_one(5, 9) - one_by_one(5, 8)
    more_std = with_standard(5, 9) - with_standard(5, 8)
    print("앱 5개에 자료 1개 추가: 따로", more_each, "개 · 표준", more_std, "개")

    print("확인: 앱과 자료가 늘수록 곱하기와 더하기의 차이가 벌어집니다.")


if __name__ == "__main__":
    labkit.run(main)
