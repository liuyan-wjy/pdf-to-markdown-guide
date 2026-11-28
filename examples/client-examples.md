# Client Examples

These examples use the public PDF to Markdown API with a Better Auth API key.
Results stay private for 24 hours and must be read with the same API key.

```bash
export PDFTOMD_BASE_URL="https://your-domain.example"
export PDFTOMD_API_KEY="your_api_key"
```

The cloud upload limit is 10 MB. All API errors return:

```json
{
  "error": {
    "code": "file_too_large",
    "message": "Cloud conversion accepts files up to 10 MB."
  }
}
```

## JavaScript

Requires Node.js 22 or newer:

```bash
node public/examples/convert.mjs ./sample.pdf standard
node public/examples/convert.mjs ./scan.pdf ocr
node public/examples/convert.mjs ./document.md pdf
```

## Python

Uses only the Python standard library:

```bash
python3 public/examples/convert.py ./sample.pdf standard
python3 public/examples/convert.py ./scan.pdf ocr
python3 public/examples/convert.py ./document.md pdf
```

Both scripts upload the input file, create a conversion, poll for up to five
minutes, save Markdown or PDF output, and download returned assets into an
`assets/` subdirectory. They reject redirects and send Authorization only to the
API host, so a cross-origin asset URL never receives your API key.

## curl

This flow uses `curl` plus the Python standard library to parse JSON, so it
does not require `jq`.

```bash
node public/examples/convert.mjs --self-test
python3 public/examples/convert.py --self-test
```

```bash
file="./sample.pdf"
mode="standard"
idem_key="pdftomd-$(date +%s)-$$"

upload_json="$(
  curl -sS -X POST "$PDFTOMD_BASE_URL/api/v1/uploads" \
    -H "Authorization: Bearer $PDFTOMD_API_KEY" \
    -F "file=@${file}"
)"

upload_id="$(
  UPLOAD_JSON="$upload_json" python3 -c \
    'import json, os; print(json.loads(os.environ["UPLOAD_JSON"])["id"])'
)"

job_json="$(
  curl -sS -X POST "$PDFTOMD_BASE_URL/api/v1/conversions" \
    -H "Authorization: Bearer $PDFTOMD_API_KEY" \
    -H "Content-Type: application/json" \
    -H "Idempotency-Key: $idem_key" \
    -d "{\"uploadId\":\"$upload_id\",\"mode\":\"$mode\"}"
)"

job_id="$(
  JOB_JSON="$job_json" python3 -c \
    'import json, os; print(json.loads(os.environ["JOB_JSON"])["id"])'
)"

deadline=$((SECONDS + 300))
while [ "$SECONDS" -lt "$deadline" ]; do
  status_json="$(
    curl -sS "$PDFTOMD_BASE_URL/api/v1/conversions/$job_id" \
      -H "Authorization: Bearer $PDFTOMD_API_KEY"
  )"
  status="$(
    STATUS_JSON="$status_json" python3 -c \
      'import json, os; print(json.loads(os.environ["STATUS_JSON"])["status"])'
  )"
  case "$status" in
    succeeded) break ;;
    failed|cancelled)
      echo "$status_json" >&2
      exit 1
      ;;
  esac
  sleep 2
done

if [ "$status" != "succeeded" ]; then
  echo "Timed out waiting for conversion after 5 minutes." >&2
  exit 1
fi

content_type="$(
  curl -sS -D /tmp/pdftomd-headers.txt \
    -o /tmp/pdftomd-result \
    "$PDFTOMD_BASE_URL/api/v1/conversions/$job_id/result" \
    -H "Authorization: Bearer $PDFTOMD_API_KEY" >/dev/null
  python3 -c 'from email.parser import Parser
headers = Parser().parsestr(open("/tmp/pdftomd-headers.txt").read())
print(headers.get("content-type", ""))'
)"

if printf '%s' "$content_type" | grep -qi 'application/pdf'; then
  mv /tmp/pdftomd-result "${job_id}.pdf"
else
  python3 -c 'import json, pathlib
data = json.loads(pathlib.Path("/tmp/pdftomd-result").read_text())
pathlib.Path("'"$job_id"'.md").write_text(data.get("markdown", ""), encoding="utf-8")
for warning in data.get("warnings", []):
    print(f"warning: {warning}")'
fi
```

The Markdown result shape is:

```json
{
  "markdown": "# Extracted document",
  "assets": [
    {
      "name": "page-1-image-1.png",
      "mimeType": "image/png",
      "url": "https://your-domain.example/api/v1/conversions/assets?key=..."
    }
  ],
  "warnings": []
}
```

PDF export mode returns `application/pdf` from the result endpoint.

Usage is available at:

```bash
curl -sS "$PDFTOMD_BASE_URL/api/v1/usage" \
  -H "Authorization: Bearer $PDFTOMD_API_KEY"
```

```json
{
  "plan": "free",
  "ocr": 5,
  "standard": 100,
  "export": 5
}
```

## MCP

The MCP endpoint is `https://your-domain.example/mcp` over Streamable HTTP and
uses the same Bearer API key. It exposes:

- `upload_remote_file`
- `create_conversion`
- `get_conversion`
- `read_result`
- `get_usage`

MCP accepts remote HTTPS URLs or existing `uploadId` values only. It cannot read
local file paths from Claude Code or Cursor.

### Claude Code

Claude Code's official MCP docs show remote HTTP servers with
`claude mcp add --transport http` and static headers. Add this server with:

```bash
claude mcp add --transport http pdf-to-markdown \
  "$PDFTOMD_BASE_URL/mcp" \
  --header "Authorization: Bearer $PDFTOMD_API_KEY"
```

For a project `.mcp.json`, Claude Code accepts `type: "http"` for Streamable
HTTP and expands environment variables in `url` and `headers`:

```json
{
  "mcpServers": {
    "pdf-to-markdown": {
      "type": "http",
      "url": "${PDFTOMD_BASE_URL}/mcp",
      "headers": {
        "Authorization": "Bearer ${PDFTOMD_API_KEY}"
      }
    }
  }
}
```

Check the connection in Claude Code with:

```bash
claude mcp get pdf-to-markdown
```

Reference: https://code.claude.com/docs/en/mcp

### Cursor

Cursor's official MCP docs use `.cursor/mcp.json` for project config or
`~/.cursor/mcp.json` for global config. Remote servers use `url`, and auth goes
under `headers`:

```json
{
  "mcpServers": {
    "pdf-to-markdown": {
      "url": "https://your-domain.example/mcp",
      "headers": {
        "Authorization": "Bearer your_api_key"
      }
    }
  }
}
```

Save the file and restart Cursor. Cursor will list the tools in Agent chat when
the server connects.

Reference: https://docs.cursor.com/context/model-context-protocol
