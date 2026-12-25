// 한빛상사 공지 서버 — 파이썬 판과 같은 도구 하나를 TypeScript SDK 로 만든다
import { readFileSync } from "node:fs";
import { McpServer } from "@modelcontextprotocol/server";
import { serveStdio } from "@modelcontextprotocol/server/stdio";
import { z } from "zod";

interface Notice { id: number; title: string; body: string }

// 공지 파일의 위치는 실행할 때 첫 인자로 받는다
const noticesPath = process.argv[2];

function createServer() {
  const server = new McpServer({ name: "hanbit-notices", version: "1.0.0" });

  server.registerTool(
    "get_notice",
    {
      description: "공지 번호로 한빛상사 공지 한 건의 제목과 본문을 돌려준다.",
      inputSchema: z.object({
        notice_id: z.number().int().describe("공지 번호"),
      }),
    },
    async ({ notice_id }) => {
      const notices: Notice[] = JSON.parse(readFileSync(noticesPath, "utf-8"));
      const found = notices.find((n) => n.id === notice_id);
      if (!found) {
        // 모델이 번호를 고쳐 다시 부를 수 있도록 isError 로 알린다
        return {
          content: [{ type: "text", text: "공지 " + notice_id + "번은 없습니다. 1 ~ 12 사이의 번호로 다시 불러 주세요." }],
          isError: true,
        };
      }
      return { content: [{ type: "text", text: found.title + "\n" + found.body }] };
    },
  );
  return server;
}

serveStdio(createServer, {
  onerror: (error) => console.error("server error:", error),
});
