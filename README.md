# PDF to Markdown: A Practical Guide for Obsidian, Notion, and AI Workflows

PDFs are convenient to share, but less convenient to turn into working notes. Copying a report into a text editor can leave broken lines, repeated page headers, and tables that no longer make sense. Markdown gives you an editable text file that you can organize, search, and use in a note-taking or documentation workflow.

[**PDF to MD**](https://pdf-to-md.app/) is a browser-based converter for that step. Start with free local conversion for PDFs that contain selectable text, review the result, and copy or download the Markdown. Scanned documents have a separate cloud OCR option.

This repository is a product guide for PDF to MD.

## Start by checking what kind of PDF you have

Try selecting a sentence in your PDF reader. If you can select readable text, local conversion is a reasonable starting point. If the page is an image of text, it needs optical character recognition (OCR).

| Document | Starting point | What to check afterward |
| --- | --- | --- |
| A report with selectable text | Local PDF conversion | Headings, paragraph breaks, and page headers |
| A scanned book or photographed page | Cloud OCR | Recognition errors, numbers, and punctuation |
| A paper with columns, tables, or formulas | Try local conversion, then consider OCR | Reading order, table cells, and mathematical notation |
| A document with an available Word source | DOCX to Markdown | Lists, tables, and links |

Neither mode guarantees a perfect reconstruction of a complicated page. Keep the original document beside the result when accuracy matters.

## Convert a PDF in a few steps

1. Open the [PDF to Markdown converter](https://pdf-to-md.app/).
2. Choose **Local** for a PDF with selectable text, then select or drop your file.
3. Review the generated Markdown. Check headings and paragraph order before looking at tables and formulas.
4. Edit the result as needed, then copy it or download the `.md` file. For multiple documents, use the ZIP download.
5. If a scan produces no readable text, choose the cloud OCR mode and check its upload limits and available credits before proceeding.

Local mode supports files up to **50 MB** and PDFs up to **500 pages**. Cloud conversion accepts files up to **10 MB** and PDFs up to **100 pages**. Split larger documents before using the relevant mode.

## Put the result to work

### Obsidian

Save the `.md` file in your vault, give it a useful name, and add your own links or tags. Keep the source PDF nearby so you can verify quotations, figures, and page references later. The [Obsidian guide](https://pdf-to-md.app/guides/obsidian-pdf-to-markdown) walks through the workflow.

### Notion

Import the Markdown file into Notion, then check the resulting blocks. Tables and nested lists deserve a closer look before sharing the page. See the [Notion guide](https://pdf-to-md.app/guides/notion-pdf-to-markdown).

### Documentation and AI workflows

Markdown is useful as an intermediate format for documentation, search, and retrieval-augmented generation (RAG). Review the extracted text before indexing it: an incorrect number or scrambled paragraph remains incorrect after it enters a knowledge base.

For repeatable cloud conversions, PDF to MD provides a REST API and a remote MCP endpoint. These use account quotas shared with the website. The [developer documentation](https://pdf-to-md.app/developers) covers the integration entry points.

## Understand the privacy boundary

In local mode, document content stays in your browser. Ordinary PDF, DOCX, and HTML conversion can use this path without spending cloud credits.

Cloud OCR, cloud API conversion, and PDF export require uploading the document for processing. According to the site's published policy, original uploads are deleted after processing and generated results remain available for download for 24 hours. Read the [privacy policy](https://pdf-to-md.app/privacy) before choosing a mode for sensitive documents.

## What still needs a human check

Conversion preserves editable content rather than the exact appearance of the PDF. Multi-column pages can lose their reading order, table-like text can flatten into paragraphs, and formulas may need correction. Local PDF conversion does not extract embedded PDF images.

The tool does not translate, summarize, or rewrite your document. For difficult material, compare both the local and OCR results against the source instead of assuming that a different engine has fixed every problem.

A useful final check is simple: review one representative page, one table, and any important numbers or formulas before relying on the converted document.

## Try it with a document you know

Start with a short text PDF whose contents you can verify. Convert it, inspect the output, and save the Markdown into your usual workflow.

[**Open PDF to MD →**](https://pdf-to-md.app/)

For current plans and cloud allowances, see [pricing](https://pdf-to-md.app/pricing).
