import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { readFile } from "node:fs/promises";

const manifest = JSON.parse(
  await readFile(new URL("./voiceos.integration.json", import.meta.url), "utf8"),
);
const server = new McpServer({ name: manifest.id, version: manifest.version });
const apiUrl = "http://127.0.0.1:8000";

const result = (value) => ({
  content: [{ type: "text", text: JSON.stringify(value) }],
});
const error = (message) => ({
  isError: true,
  content: [{ type: "text", text: message }],
});

async function request(path, options) {
  const response = await fetch(apiUrl + path, {
    ...options,
    signal: AbortSignal.timeout(6000),
  });
  if (!response.ok) throw new Error(String(response.status));
  return response.json();
}

server.registerTool(
  "inspect_expense_files",
  { description: manifest.tools[0].description, inputSchema: {} },
  async () => {
    try {
      const { files } = await request("/api/state");
      return result({
        files: files.map(({ id, row_count }) => ({ id, row_count })),
        total_rows: files.reduce((total, file) => total + file.row_count, 0),
      });
    } catch {
      return error("Could not check the uploaded files. Check that the local report service is running.");
    }
  },
);

server.registerTool(
  "build_monthly_expense_report",
  {
    description: manifest.tools[1].description,
    inputSchema: {
      month: z.string().regex(/^\d{4}-(0[1-9]|1[0-2])$/),
      approved_only: z.boolean().optional(),
    },
  },
  async ({ month, approved_only = true }) => {
    try {
      const report = await request("/api/report", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ month, approved_only }),
      });
      return result({
        status: "ready",
        month: report.month,
        included_rows: report.included_rows,
        excluded_draft_rows: report.excluded_draft_rows,
      });
    } catch (failure) {
      if (failure.message === "409") return error("Upload the expense files before creating a report.");
      return error("Could not build the report. Check the uploaded files and the local report service.");
    }
  },
);

await server.connect(new StdioServerTransport());
