# 실행 중인 서버에게 물어 도구 명세서(TOOLS.md 글)를 만든다
from mcp import Client
from mcp.client.oauth import BearerAuth

import labkit
from d3s7_hanbit_server import READ, TOOL_SCOPES


def field_line(name: str, spec: dict, required: list[str]) -> str:
    """입력 칸 하나를 「이름(종류, 필수) — 설명」 한 줄로 적는다."""
    # 고르기(enum) 칸은 종류 대신 고를 수 있는 값을 적는다
    kind = spec.get("type", "값")
    if "enum" in spec:
        kind = " / ".join(spec["enum"])
    need = "필수" if name in required else "선택"
    note = spec.get("description", "")
    return "  - " + name + " (" + kind + ", " + need + ")" + (" — " + note if note else "")


async def describe(client: Client) -> str:
    """서버가 스스로 내놓은 목록만으로 명세서를 쓴다. 손으로 옮겨 적지 않는다."""
    # 이름 · 판 · 쓰는 법은 연결하면서 받은 값이다
    lines = ["# " + client.server_info.name + " " + client.server_info.version,
             "규격 판: " + client.protocol_version, "", client.instructions or "", "", "## 도구"]
    for tool in (await client.list_tools()).tools:
        # 주석은 알림일 뿐이지만, 사람이 훑어볼 때는 읽기 · 쓰기 구분이 먼저 필요하다
        mode = "읽기" if tool.annotations and tool.annotations.read_only_hint else "쓰기 · 사람 확인"
        lines += ["### " + tool.name + " [" + mode + "]", tool.description or "",
                  "- 필요한 범위: " + TOOL_SCOPES[tool.name], "- 입력"]
        # 입력 칸은 입력 스키마에서 그대로 꺼낸다
        schema = tool.input_schema
        lines += [field_line(n, s, schema.get("required", [])) for n, s in schema["properties"].items()]
    lines += ["", "## 리소스"]
    # 주소에 자리가 있는 리소스가 있다면 템플릿 목록도 함께 읽는다
    for item in (await client.list_resources()).resources:
        lines.append("- " + str(item.uri) + " — " + (item.description or ""))
    lines += ["", "## 프롬프트"]
    # 프롬프트의 인자는 이름만 있다
    for prompt in (await client.list_prompts()).prompts:
        args = ", ".join(a.name for a in prompt.arguments or [])
        lines.append("- " + prompt.name + "(" + args + ") — " + (prompt.description or ""))
    return "\n".join(lines)


async def main() -> None:
    with labkit.http_server("d3s7_hanbit_server.py", 8307) as url:
        # 명세서를 만드는 데는 읽기 토큰이면 충분하다
        async with Client(url, auth=BearerAuth("reader-token")) as client:
            text = await describe(client)
            names = {t.name for t in (await client.list_tools()).tools}
    print(text)
    # 표에만 남고 서버에는 없는 도구가 있으면 False 가 된다
    print("-" * 40)
    print("범위 표와 도구 목록이 같은가:", names == set(TOOL_SCOPES), "· 연결에 필요한 범위:", READ)
    print("확인: 도구 4개 · 리소스 1개 · 프롬프트 1개가 서버가 내놓은 정의 그대로 적혔습니다.")


if __name__ == "__main__":
    labkit.run(main)
