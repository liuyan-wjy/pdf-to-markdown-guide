#!/usr/bin/env node
import crypto from 'node:crypto';
import { access, mkdir, readFile, stat, writeFile } from 'node:fs/promises';
import path from 'node:path';

const MAX_BYTES = 10 * 1024 * 1024;
const POLL_MS = 2000;
const TIMEOUT_MS = 5 * 60 * 1000;
const MODES = new Set(['standard', 'ocr', 'pdf']);

const [, , inputPath, mode = 'standard'] = process.argv;
let baseUrl = (process.env.PDFTOMD_BASE_URL ?? '').replace(/\/+$/, '');
let apiKey = process.env.PDFTOMD_API_KEY;

if (inputPath === '--self-test') {
  await selfTest();
  process.exit(0);
}

if (!baseUrl || !apiKey || !inputPath || !MODES.has(mode)) {
  console.error(
    'Usage: PDFTOMD_BASE_URL=https://example.com PDFTOMD_API_KEY=key ' +
      'node convert.mjs input.pdf [standard|ocr|pdf]'
  );
  process.exit(1);
}

function authHeaders(extra = {}) {
  return { Authorization: `Bearer ${apiKey}`, ...extra };
}

async function apiFetch(url, options = {}) {
  return await fetch(url, { redirect: 'error', ...options });
}

function safeName(name, fallback = 'file') {
  const cleaned = path
    .basename(name || fallback)
    .replace(/[^a-zA-Z0-9._-]+/g, '_')
    .replace(/^\.+/, '')
    .slice(0, 120);
  return cleaned || fallback;
}

function markdownAssetLinks(asset, assetUrl) {
  const escapedName = asset.name?.replaceAll(')', '%29');
  return [asset.url, assetUrl, `assets/${escapedName}`, escapedName].filter(
    Boolean
  );
}

async function uniquePath(dir, name) {
  const parsed = path.parse(safeName(name));
  let candidate = path.join(dir, `${parsed.name}${parsed.ext}`);
  for (let i = 2; ; i += 1) {
    try {
      await access(candidate);
      candidate = path.join(dir, `${parsed.name}-${i}${parsed.ext}`);
    } catch {
      return candidate;
    }
  }
}

async function readJsonResponse(response) {
  const text = await response.text();
  const data = text ? JSON.parse(text) : {};
  if (!response.ok) {
    const error = data.error ?? {};
    throw new Error(
      `${response.status} ${error.code ?? 'api_error'}: ${
        error.message ?? response.statusText
      }`
    );
  }
  return data;
}

async function selfTest() {
  const originalFetch = globalThis.fetch;
  const calls = [];
  baseUrl = 'https://api.example.test';
  apiKey = 'test-key';
  try {
    globalThis.fetch = async (url, options = {}) => {
      calls.push({ url, options });
      if (options.redirect !== 'error') {
        throw new Error('redirects must be rejected');
      }
      return new Response(
        JSON.stringify({ id: 'job-1', status: 'succeeded' }),
        { headers: { 'content-type': 'application/json' } }
      );
    };
    await apiFetch('https://api.example.test/api/v1/conversions/job-1', {
      headers: authHeaders(),
    });
    if (calls.length !== 1) throw new Error('expected one API call');
    if (assetHeaders('https://cdn.example.test/image.png').Authorization) {
      throw new Error('cross-origin asset received Authorization');
    }
    console.log('self-test passed');
  } finally {
    globalThis.fetch = originalFetch;
  }
}

async function upload(filePath) {
  const info = await stat(filePath);
  if (info.size > MAX_BYTES) {
    throw new Error('Input is larger than the 10 MB cloud upload limit.');
  }

  const bytes = await readFile(filePath);
  const form = new FormData();
  form.append(
    'file',
    new Blob([bytes], { type: 'application/pdf' }),
    path.basename(filePath)
  );

  const response = await apiFetch(`${baseUrl}/api/v1/uploads`, {
    method: 'POST',
    headers: authHeaders(),
    body: form,
  });
  return await readJsonResponse(response);
}

async function createConversion(uploadId) {
  const response = await apiFetch(`${baseUrl}/api/v1/conversions`, {
    method: 'POST',
    headers: authHeaders({
      'Content-Type': 'application/json',
      'Idempotency-Key': `pdftomd-${crypto.randomUUID()}`,
    }),
    body: JSON.stringify({ uploadId, mode }),
  });
  return await readJsonResponse(response);
}

async function poll(jobId) {
  const deadline = Date.now() + TIMEOUT_MS;
  while (Date.now() < deadline) {
    const response = await apiFetch(`${baseUrl}/api/v1/conversions/${jobId}`, {
      headers: authHeaders(),
    });
    const job = await readJsonResponse(response);
    if (['succeeded', 'failed', 'cancelled'].includes(job.status)) return job;
    await new Promise((resolve) => setTimeout(resolve, POLL_MS));
  }
  throw new Error('Timed out waiting for conversion after 5 minutes.');
}

function assetHeaders(assetUrl) {
  return new URL(assetUrl, baseUrl).origin === new URL(baseUrl).origin
    ? authHeaders()
    : {};
}

async function saveResult(jobId, originalPath) {
  const response = await apiFetch(
    `${baseUrl}/api/v1/conversions/${jobId}/result`,
    {
      headers: authHeaders(),
    }
  );
  if (!response.ok) await readJsonResponse(response);

  const outDir = path.join(
    path.dirname(originalPath),
    `${safeName(path.parse(originalPath).name, 'conversion')}-${safeName(jobId)}`
  );
  await mkdir(outDir, { recursive: true });

  const contentType = response.headers.get('content-type') ?? '';
  if (contentType.includes('application/pdf')) {
    const file = await uniquePath(
      outDir,
      `${path.parse(originalPath).name}.pdf`
    );
    await writeFile(file, new Uint8Array(await response.arrayBuffer()));
    return { result: file, assets: [] };
  }

  const result = await response.json();
  const assetDir = path.join(outDir, 'assets');
  await mkdir(assetDir, { recursive: true });

  let markdown = result.markdown ?? '';
  const savedAssets = [];
  for (const asset of result.assets ?? []) {
    if (!asset.url) continue;
    const assetUrl = new URL(asset.url, baseUrl).href;
    const response = await apiFetch(assetUrl, {
      headers: assetHeaders(assetUrl),
    });
    if (!response.ok) {
      console.warn(`Skipping asset ${asset.name}: ${response.status}`);
      continue;
    }
    const filename = path.basename(
      await uniquePath(assetDir, safeName(asset.name, 'asset'))
    );
    const file = path.join(assetDir, filename);
    await writeFile(file, new Uint8Array(await response.arrayBuffer()));
    const relative = `assets/${filename}`;
    for (const link of markdownAssetLinks(asset, assetUrl)) {
      markdown = markdown.split(link).join(relative);
    }
    savedAssets.push(file);
  }

  const markdownFile = await uniquePath(
    outDir,
    `${path.parse(originalPath).name}.md`
  );
  await writeFile(markdownFile, markdown);
  return { result: markdownFile, assets: savedAssets };
}

try {
  const uploadResult = await upload(inputPath);
  const job = await createConversion(uploadResult.id);
  const finished = await poll(job.id);
  if (finished.status !== 'succeeded') {
    throw new Error(`Conversion ${finished.id} ended with ${finished.status}.`);
  }
  const saved = await saveResult(finished.id, inputPath);
  console.log(`Saved result: ${saved.result}`);
  for (const asset of saved.assets) console.log(`Saved asset: ${asset}`);
} catch (error) {
  console.error(error instanceof Error ? error.message : String(error));
  process.exit(1);
}
