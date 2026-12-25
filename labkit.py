"""labkit — MCP 커넥터 만들기 실습의 작은 도우미.

교시 코드는 이 파일과 같은 폴더에서 실행한다(공개 리포 mcp-lab 을 받은 그 폴더).
MCP 를 가리는 것은 없다 — 서버와 클라이언트는 공식 파이썬 SDK(mcp)를 그대로 쓴다.
이 파일이 하는 일은 세 가지뿐이다.
  1. 예제 자료(지어낸 회사 「한빛상사」)의 위치를 알려 준다.
  2. 결과를 한 줄로 보여 준다(show · text_of).
  3. 내 서버 파일을 stdio 로 띄울 설정을 만들고(stdio), HTTP 로 잠깐 띄웠다가 끈다(http_server).
"""
from __future__ import annotations

import contextlib
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / 'data'            # 예제 자료 폴더
DOCS = DATA / 'docs'            # 누구나 읽어도 되는 사내 문서 8개
PRIVATE = DATA / 'private'      # 도구가 읽으면 안 되는 자료(경로 가두기 실습용)
DB = DATA / 'hanbit.db'         # 사내 DB(SQLite): employees · rooms · reservations · equipment · salaries
NOTICES = DATA / 'notices.json'  # 공지 12건

SDK_VERSION_CHECKED = '2.4.1'    # 이 실습 코드를 실제로 돌려 본 mcp 패키지 판
SPEC_VERSION_CHECKED = '2026-07-28'  # 그때의 규격 판


def load_notices() -> list[dict]:
    """공지 12건을 dict 의 list 로 읽는다(id · date · team · title · body)."""
    return json.loads(NOTICES.read_text(encoding='utf-8'))


def text_of(result) -> str:
    """도구 호출 결과(CallToolResult)에서 글자 부분만 이어 붙여 돌려준다."""
    parts = []
    for block in getattr(result, 'content', None) or []:
        text = getattr(block, 'text', None)
        if text is not None:
            parts.append(text)
    return '\n'.join(parts)


def show(label: str, result) -> None:
    """도구 호출 결과를 「이름표 · 성공/오류 · 글자 · 구조화 값」으로 보여 준다."""
    mark = '오류' if getattr(result, 'is_error', False) else '성공'
    print('[' + label + '] ' + mark)
    text = text_of(result)
    if text:
        for line in text.split('\n'):
            print('    글자  : ' + line)
    structured = getattr(result, 'structured_content', None)
    if structured is not None:
        print('    구조화: ' + json.dumps(structured, ensure_ascii=False))


def stdio(server_file: str, env: dict | None = None):
    """내 서버 파일을 stdio 로 띄울 설정(StdioServerParameters)을 만든다.

    지금 쓰고 있는 파이썬으로, 이 폴더에서 서버 파일을 실행한다.
    자식 프로세스는 내 환경 변수를 물려받지 않는다 — 필요한 값은 env 로 넘긴다.
    """
    from mcp import StdioServerParameters

    return StdioServerParameters(
        command=sys.executable,
        args=[str(HERE / server_file)],
        env=dict(env or {}),
        cwd=str(HERE),
    )


def _port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.2)
        return s.connect_ex(('127.0.0.1', port)) == 0


@contextlib.contextmanager
def http_server(server_file: str, port: int, env: dict | None = None, wait: float = 15.0):
    """서버 파일을 HTTP 로 잠깐 띄웠다가 블록이 끝나면 끈다.

    with labkit.http_server('d2s6_http_server.py', 8706) as url:
        ...  # url 은 'http://127.0.0.1:8706/mcp'

    서버 파일은 스스로 mcp.run(transport='streamable-http', port=…) 를 불러야 한다.
    서버의 기록(stderr)은 화면을 어지럽히지 않게 http_server.log 로 보낸다.
    """
    if _port_open(port):
        raise RuntimeError('포트 ' + str(port) + ' 을 다른 프로그램이 쓰고 있습니다. 그 프로그램을 끄고 다시 실행해 주세요.')
    log = open(HERE / 'http_server.log', 'w', encoding='utf-8')
    child_env = dict(os.environ)
    child_env.update(env or {})
    proc = subprocess.Popen([sys.executable, str(HERE / server_file)], cwd=str(HERE),
                            env=child_env, stdout=log, stderr=subprocess.STDOUT)
    try:
        deadline = time.time() + wait
        while not _port_open(port):
            if proc.poll() is not None:
                raise RuntimeError('서버가 뜨지 못하고 끝났습니다. http_server.log 를 열어 보세요.')
            if time.time() > deadline:
                raise RuntimeError('서버가 ' + str(wait) + '초 안에 뜨지 않았습니다. http_server.log 를 열어 보세요.')
            time.sleep(0.1)
        yield 'http://127.0.0.1:' + str(port) + '/mcp'
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()


def run(main) -> None:
    """async 함수 main 을 끝까지 실행한다(anyio.run 을 그대로 부른다)."""
    import anyio

    anyio.run(main)
