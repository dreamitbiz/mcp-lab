# mcp-lab — 「MCP · 커넥터 만들기」 실습 코드

학습 사이트 [mcp.dreamitbiz.com](https://mcp.dreamitbiz.com) 의 3부 21교시 실습 파일입니다.
MCP 서버를 직접 만들어 내 컴퓨터에서 띄우고, 클라이언트 코드로 불러 봅니다.

- 기준: MCP 규격 2026-07-28 판 · 파이썬 SDK `mcp` 2.4.1 (2026-12-25 에 모든 파일을 실제로 실행해 확인)
- 열쇠 · 계정 · 요금이 필요 없습니다. AI 앱 대신 SDK 의 `Client` 가 서버를 부릅니다.
- 회사 「한빛상사」와 사원 · 규정 · 공지 · 급여는 **모두 지어낸 것**입니다. 예제의 토큰(`reader-token` 등)과 열쇠(`practice-key-0000`)도 가짜 값입니다.

## 준비

파이썬 3.11 이상이 필요합니다.

```sh
python3 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python check_setup.py              # 마지막 줄이 「확인: 준비가 끝났습니다」면 성공
```

Windows 에서는 실행해 보지 않았습니다.

## 파일

| 파일 | 내용 |
|---|---|
| `d{부}s{교시}_….py` | 교시 실습 파일. 예: `d1s4_…` = 1부 4교시 |
| `…_server.py` | 서버 파일. 직접 실행하지 않아도 같은 교시의 다른 파일이 띄워서 부릅니다 |
| `p0N_sol_….py` | 미니 프로젝트 8종의 완성본 |
| `labkit.py` | 도우미 — 예제 자료 위치, 결과 출력, 서버를 잠깐 띄웠다 끄기 |
| `data/` | 예제 자료 — 사내 문서 8개, 공지 12건, SQLite DB(`hanbit.db`) |
| `make_data.py` | 예제 자료를 처음 상태로 다시 만듭니다 |
| `check_setup.py` | 준비 확인 |
| `ts/` | 심화학습의 TypeScript 판 서버(본문 21교시에는 쓰지 않습니다) |

## 실행

교시 화면에 적힌 명령을 그대로 실행합니다. 서버 파일이 아닌 파일을 실행하면 됩니다.

```sh
python d1s4_call_first.py
```

- 모든 실습은 「확인:」으로 시작하는 줄로 끝납니다.
- 교시마다 혼자 끝까지 실행됩니다. 앞 교시를 먼저 실행하지 않아도 됩니다.
- HTTP 실습은 `127.0.0.1` 의 8206 ~ 8357 번(프로젝트는 8906 · 8907 번) 포트를 잠깐 씁니다.
- `d1s7_error_table.py` 는 서버 기록(stderr)의 긴 Traceback 을 함께 보여 줍니다. 오류를 일부러 일으키는 실습이며 실패가 아닙니다.
- `d3s6_draft_server.py` 는 **결함을 일부러 남긴 점검 연습용 초안**입니다. 그대로 가져다 쓰지 마세요. 고친 판은 `d3s6_fixed_server.py` 입니다.

## TypeScript 판 (선택)

Node.js 20 이상이 필요합니다.

```sh
cd ts
npm install
npx tsc
python call_ts.py ../data/notices.json   # 가상 환경을 켠 터미널에서
```

## 확인하지 않은 것

실제 AI 앱(Claude 등)에 등록하기, 실제 인가 서버와 로그인, 공개 주소 배포, Windows 는 이 리포에서 확인하지 않았습니다. 해당 교시 본문이 공식 문서를 가리킵니다.

규격과 SDK 는 바뀝니다. 판이 다르면 공식 문서를 먼저 확인하세요.

© 드림아이티비즈(DreamIT Biz)
