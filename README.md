# PDF to Markdown: Practical Guide, API Examples & Remote MCP

[![PDF to MD MCP connector](https://glama.ai/mcp/connectors/io.github.liuyan-wjy/pdf-to-md/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.liuyan-wjy/pdf-to-md)

Convert PDFs, Word (`.docx`), HTML, images, and public web URLs into clean, structured Markdown for **Obsidian**, **Notion**, documentation, and **LLM / RAG** workflows — plus local browser **Markdown to Word (`.docx`)** export.

- **Web App (Free Local Mode, No Sign-In):** [https://pdf-to-md.app/](https://pdf-to-md.app/)
- **URL to Markdown (Webpage → LLM-Ready MD):** [https://pdf-to-md.app/url-to-markdown](https://pdf-to-md.app/url-to-markdown)
- **Markdown to Word (`.docx`, 100% Local):** [https://pdf-to-md.app/markdown-to-word](https://pdf-to-md.app/markdown-to-word)
- **Chrome Extension:** [PDF to Markdown on Chrome Web Store](https://chromewebstore.google.com/detail/pdf-to-markdown-pdf-to-md/efgofcdfaipiigoeemlmkgelcnicamgk)
- **Converter Benchmarks & Comparison:** [Best PDF to Markdown Converters Compared](https://pdf-to-md.app/guides/best-pdf-to-markdown-converter)
- **Developer Docs & OpenAPI:** [https://pdf-to-md.app/developers](https://pdf-to-md.app/developers) · [OpenAPI JSON](https://pdf-to-md.app/openapi.json)

## Tools at a Glance

| Workflow | Mode & Privacy | Direct Link |
| --- | --- | --- |
| **PDF to Markdown** (text PDFs, up to 50 MB / 500 pages) | 100% local in browser Web Worker (no upload, no login) | [pdf-to-md.app](https://pdf-to-md.app/) |
| **Scanned PDF / Image OCR to Markdown** (up to 10 MB / 100 pages) | Cloud layout-aware OCR (5 free pages on sign-up) | [Scanned PDF OCR](https://pdf-to-md.app/scanned-pdf-to-markdown) · [Image to MD](https://pdf-to-md.app/image-to-markdown) |
| **Batch PDF to Markdown (ZIP)** | Per-file isolation, retry, and ZIP export | [Batch PDF to MD](https://pdf-to-md.app/batch-pdf-to-markdown) |
| **URL to Markdown** | Public HTTPS extraction, YAML frontmatter, optional JS rendering & token count | [URL to Markdown](https://pdf-to-md.app/url-to-markdown) |
| **Markdown to Word (`.docx`)** | 100% local OpenXML generation in browser (no upload, no login) | [Markdown to Word](https://pdf-to-md.app/markdown-to-word) |
| **Word (`.docx`) & HTML to Markdown** | 100% local in browser (scripts stripped, no remote fetches) | [Word to MD](https://pdf-to-md.app/word-to-markdown) · [HTML to MD](https://pdf-to-md.app/html-to-markdown) |

## Remote MCP Server (Streamable HTTP)

PDF to MD is published in the Official MCP Registry as `io.github.liuyan-wjy/pdf-to-md` (manifest in [`mcp/server.json`](./mcp/server.json)) and listed as a verified [Glama MCP Connector](https://glama.ai/mcp/connectors/io.github.liuyan-wjy/pdf-to-md).

- **Endpoint:** `https://pdf-to-md.app/mcp`
- **Transport:** Streamable HTTP
- **Auth:** `Authorization: Bearer <PDFTOMD_API_KEY>` (create a key in [API Keys settings](https://pdf-to-md.app/settings/apikeys); new accounts include 5 free OCR pages and 100 monthly standard conversions)
- **Tools:** `upload_remote_file`, `create_conversion`, `get_conversion`, `read_result`, `get_usage`

### MCP Client Configuration (Claude Desktop, Cursor, VS Code)

```json
{
  "mcpServers": {
    "pdf-to-md": {
      "url": "https://pdf-to-md.app/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_PDFTOMD_API_KEY"
      }
    }
  }
}
```

### Synchronous URL-to-Markdown API

Extract clean Markdown with YAML frontmatter and token estimates from any public HTTPS page in one request:

```bash
curl -sS -X POST "https://pdf-to-md.app/api/v1/url-to-markdown" \
  -H "Authorization: Bearer $PDFTOMD_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://pdf-to-md.app/guides/pdf-to-markdown-for-llm","mainOnly":true,"includeFrontmatter":true,"renderJs":false}'
```

## Runnable Zero-Dependency API Clients

This repository includes self-testing, zero-dependency CLI clients for the REST API:

- **Python 3 (`examples/convert.py`)** — standard library only, supports `standard`, `ocr`, and `pdf` modes, idempotency keys, polling, and local asset rewriting:
  ```bash
  # Verify locally against the built-in HTTP stub (no API key required)
  python3 examples/convert.py --self-test

  # Convert a real PDF via the hosted API
  PDFTOMD_BASE_URL=https://pdf-to-md.app PDFTOMD_API_KEY=your_key \
    python3 examples/convert.py document.pdf ocr
  ```
- **Node.js 22+ (`examples/convert.mjs`)** — zero npm dependencies:
  ```bash
  node examples/convert.mjs --self-test

  PDFTOMD_BASE_URL=https://pdf-to-md.app PDFTOMD_API_KEY=your_key \
    node examples/convert.mjs document.pdf standard
  ```

## Privacy Boundary & Verification Checklist

- **Local mode (PDF, DOCX, HTML, Markdown → Word):** runs completely inside your browser; file bytes never leave your device.
- **Cloud mode (OCR, API, MCP, Markdown → PDF):** uploads only the files needed for that job, deletes originals after processing, and expires downloadable results after 24 hours. See the [Privacy Policy](https://pdf-to-md.app/privacy).
- **Workflow guides:** [Obsidian](https://pdf-to-md.app/guides/obsidian-pdf-to-markdown) · [Notion](https://pdf-to-md.app/guides/notion-pdf-to-markdown) · [LLMs & RAG](https://pdf-to-md.app/guides/pdf-to-markdown-for-llm) · [Claude & NotebookLM](https://pdf-to-md.app/guides/pdf-to-markdown-for-claude-notebooklm) · [Tables to Markdown](https://pdf-to-md.app/guides/pdf-table-to-markdown-table) · [Pricing](https://pdf-to-md.app/pricing)
