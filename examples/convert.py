#!/usr/bin/env python3
import json
import mimetypes
import os
from pathlib import Path
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import subprocess
import sys
import tempfile
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urljoin, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4

MAX_BYTES = 10 * 1024 * 1024
POLL_SECONDS = 2
TIMEOUT_SECONDS = 5 * 60
MODES = {"standard", "ocr", "pdf"}


class NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise HTTPError(req.full_url, code, msg, headers, fp)


OPENER = build_opener(NoRedirectHandler)


def die(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def safe_name(name, fallback="file"):
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", Path(name or fallback).name)
    cleaned = cleaned.lstrip(".")[:120]
    return cleaned or fallback


def markdown_asset_links(asset, asset_url):
    escaped_name = asset.get("name", "").replace(")", "%29")
    return [
        link
        for link in (asset.get("url"), asset_url, f"assets/{escaped_name}")
        if link
    ]


def unique_path(directory, name):
    parsed = Path(safe_name(name))
    candidate = directory / parsed.name
    stem = parsed.stem
    suffix = parsed.suffix
    index = 2
    while candidate.exists():
        candidate = directory / f"{stem}-{index}{suffix}"
        index += 1
    return candidate


def auth_headers(base_url, api_key, url=None):
    if url:
        target = urlparse(urljoin(base_url, url))
        base = urlparse(base_url)
        if (target.scheme, target.netloc) != (base.scheme, base.netloc):
            return {}
    return {"Authorization": f"Bearer {api_key}"}


def api_json(request):
    try:
        with OPENER.open(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8") or "{}")
    except HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        try:
            payload = json.loads(body)
            detail = payload.get("error", {})
            message = detail.get("message", error.reason)
            code = detail.get("code", "api_error")
        except json.JSONDecodeError:
            message = body or error.reason
            code = "api_error"
        raise RuntimeError(f"{error.code} {code}: {message}") from error


class StubApi(BaseHTTPRequestHandler):
    server_version = "PDFToMDStub/1.0"

    def log_message(self, format, *args):
        pass

    def send_json(self, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_body(self):
        length = int(self.headers.get("content-length", "0"))
        return self.rfile.read(length)

    def assert_auth(self):
        if self.headers.get("authorization") != "Bearer stub-key":
            self.send_error(401)
            raise RuntimeError("missing Authorization")

    def do_POST(self):
        try:
            self.assert_auth()
        except RuntimeError:
            return
        body = self.read_body()
        if self.path == "/api/v1/uploads":
            if b"filename=\"sample.pdf\"" not in body:
                self.send_error(400)
                return
            self.send_json({"id": "upload-1"})
            return
        if self.path == "/api/v1/conversions":
            payload = json.loads(body.decode("utf-8"))
            if (
                payload != {"uploadId": "upload-1", "mode": "standard"}
                or not self.headers.get("idempotency-key")
            ):
                self.send_error(400)
                return
            self.send_json({"id": "job-1", "status": "queued"})
            return
        self.send_error(404)

    def do_GET(self):
        try:
            self.assert_auth()
        except RuntimeError:
            return
        if self.path == "/api/v1/conversions/job-1":
            self.send_json({"id": "job-1", "status": "succeeded"})
            return
        if self.path == "/api/v1/conversions/job-1/result":
            self.send_json(
                {
                    "markdown": "# Stub result\n\n![Chart](/assets/chart.png)\n",
                    "assets": [{"name": "chart.png", "url": "/assets/chart.png"}],
                }
            )
            return
        if self.path == "/assets/chart.png":
            body = b"stub-image"
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)


def self_test():
    base_url = "https://api.example.test"
    api_key = "test-key"
    if auth_headers(base_url, api_key, "https://cdn.example.test/image.png"):
        raise AssertionError("cross-origin asset received Authorization")
    request = Request(f"{base_url}/api/v1/conversions/job-1/result")
    try:
        NoRedirectHandler().redirect_request(
            request,
            None,
            302,
            "Found",
            {"Location": "https://cdn.example.test/result"},
            "https://cdn.example.test/result",
        )
    except HTTPError:
        run_stub_cli_test()
        print("self-test passed (local HTTP stub; no live API)")
        return
    raise AssertionError("redirect was not rejected")


def run_stub_cli_test():
    server = ThreadingHTTPServer(("127.0.0.1", 0), StubApi)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            input_path = Path(tmp) / "sample.pdf"
            input_path.write_bytes(b"%PDF-1.4\n% stub\n")
            env = {
                **os.environ,
                "PDFTOMD_BASE_URL": f"http://127.0.0.1:{server.server_port}",
                "PDFTOMD_API_KEY": "stub-key",
            }
            run = subprocess.run(
                [sys.executable, str(Path(__file__).resolve()), str(input_path)],
                check=False,
                capture_output=True,
                env=env,
                text=True,
                timeout=15,
            )
            if run.returncode != 0:
                raise AssertionError(run.stderr or run.stdout)
            markdown_path = input_path.parent / "sample-job-1" / "sample.md"
            asset_path = input_path.parent / "sample-job-1" / "assets" / "chart.png"
            if markdown_path.read_text(encoding="utf-8") != (
                "# Stub result\n\n![Chart](assets/chart.png)\n"
            ):
                raise AssertionError("Markdown result was not saved correctly")
            if asset_path.read_bytes() != b"stub-image":
                raise AssertionError("Asset result was not saved correctly")
    finally:
        server.shutdown()
        thread.join(timeout=5)


def upload(base_url, api_key, input_path):
    if input_path.stat().st_size > MAX_BYTES:
        die("Input is larger than the 10 MB cloud upload limit.")

    boundary = f"----pdftomd-{uuid4().hex}"
    filename = safe_name(input_path.name)
    content_type = mimetypes.guess_type(filename)[0] or "application/pdf"
    body = b"".join(
        [
            f"--{boundary}\r\n".encode(),
            (
                'Content-Disposition: form-data; name="file"; '
                f'filename="{filename}"\r\n'
            ).encode(),
            f"Content-Type: {content_type}\r\n\r\n".encode(),
            input_path.read_bytes(),
            f"\r\n--{boundary}--\r\n".encode(),
        ]
    )
    request = Request(
        f"{base_url}/api/v1/uploads",
        data=body,
        method="POST",
        headers={
            **auth_headers(base_url, api_key),
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    return api_json(request)


def create_conversion(base_url, api_key, upload_id, mode):
    body = json.dumps({"uploadId": upload_id, "mode": mode}).encode()
    request = Request(
        f"{base_url}/api/v1/conversions",
        data=body,
        method="POST",
        headers={
            **auth_headers(base_url, api_key),
            "Content-Type": "application/json",
            "Idempotency-Key": f"pdftomd-{uuid4()}",
        },
    )
    return api_json(request)


def poll(base_url, api_key, job_id):
    deadline = time.monotonic() + TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        request = Request(
            f"{base_url}/api/v1/conversions/{job_id}",
            headers=auth_headers(base_url, api_key),
        )
        job = api_json(request)
        if job.get("status") in {"succeeded", "failed", "cancelled"}:
            return job
        time.sleep(POLL_SECONDS)
    raise RuntimeError("Timed out waiting for conversion after 5 minutes.")


def save_result(base_url, api_key, job_id, input_path):
    request = Request(
        f"{base_url}/api/v1/conversions/{job_id}/result",
        headers=auth_headers(base_url, api_key),
    )
    try:
        response = OPENER.open(request, timeout=60)
    except HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        try:
            payload = json.loads(body)
            detail = payload.get("error", {})
            message = detail.get("message", error.reason)
            code = detail.get("code", "api_error")
        except json.JSONDecodeError:
            message = body or error.reason
            code = "api_error"
        raise RuntimeError(f"{error.code} {code}: {message}") from error

    out_dir = input_path.parent / f"{safe_name(input_path.stem, 'conversion')}-{safe_name(job_id)}"
    out_dir.mkdir(parents=True, exist_ok=True)
    content_type = response.headers.get("content-type", "")
    body = response.read()

    if "application/pdf" in content_type:
        result_path = unique_path(out_dir, f"{input_path.stem}.pdf")
        result_path.write_bytes(body)
        return result_path, []

    result = json.loads(body.decode("utf-8"))
    asset_dir = out_dir / "assets"
    asset_dir.mkdir(exist_ok=True)
    markdown = result.get("markdown", "")
    saved_assets = []

    for asset in result.get("assets", []):
        if not asset.get("url"):
            continue
        asset_url = urljoin(base_url, asset["url"])
        asset_request = Request(
            asset_url,
            headers=auth_headers(base_url, api_key, asset_url),
        )
        try:
            with OPENER.open(asset_request, timeout=60) as asset_response:
                asset_body = asset_response.read()
        except HTTPError as error:
            print(f"Skipping asset {asset.get('name')}: {error.code}", file=sys.stderr)
            continue
        asset_path = unique_path(asset_dir, safe_name(asset.get("name"), "asset"))
        asset_path.write_bytes(asset_body)
        relative = f"assets/{asset_path.name}"
        for link in markdown_asset_links(asset, asset_url):
            markdown = markdown.replace(link, relative)
        saved_assets.append(asset_path)

    markdown_path = unique_path(out_dir, f"{input_path.stem}.md")
    markdown_path.write_text(markdown, encoding="utf-8")
    return markdown_path, saved_assets


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--self-test":
        self_test()
        return

    if len(sys.argv) not in {2, 3}:
        die(
            "Usage: PDFTOMD_BASE_URL=https://example.com PDFTOMD_API_KEY=key "
            "python3 convert.py input.pdf [standard|ocr|pdf]"
        )

    base_url = os.environ.get("PDFTOMD_BASE_URL", "").rstrip("/")
    api_key = os.environ.get("PDFTOMD_API_KEY")
    mode = sys.argv[2] if len(sys.argv) == 3 else "standard"
    if not base_url or not api_key or mode not in MODES:
        die(
            "Set PDFTOMD_BASE_URL and PDFTOMD_API_KEY; mode must be "
            "standard, ocr, or pdf."
        )

    input_path = Path(sys.argv[1])
    upload_result = upload(base_url, api_key, input_path)
    job = create_conversion(base_url, api_key, upload_result["id"], mode)
    finished = poll(base_url, api_key, job["id"])
    if finished.get("status") != "succeeded":
        die(f"Conversion {finished.get('id')} ended with {finished.get('status')}.")
    result_path, assets = save_result(base_url, api_key, finished["id"], input_path)
    print(f"Saved result: {result_path}")
    for asset in assets:
        print(f"Saved asset: {asset}")


if __name__ == "__main__":
    main()
