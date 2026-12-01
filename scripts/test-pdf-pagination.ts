// Poppler validates the finished PDF independently of the PDFKit renderer.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { test } from "node:test";
import { renderMarkdownToPdf } from "../server/shared/pdf/render.ts";

function readPages(pdf: Buffer): string[] {
  const result = spawnSync("pdftotext", ["-layout", "-", "-"], { input: pdf, encoding: "utf8" });
  if (result.error) throw result.error;
  assert.equal(result.status, 0, result.stderr);
  // Poppler can report a graphics-state error even when extraction succeeds.
  assert.equal(result.stderr, "");
  return result.stdout.replace(/\f$/, "").split("\f");
}

test("a single-sentence dashboard draft fits on one clean page", async () => {
  const sentence = "Sample patient-free appeal for review.";
  const pages = readPages(await renderMarkdownToPdf(sentence, { page_header: "draft_document" }));
  assert.equal(pages.length, 1);
  assert.deepEqual(pages[0].trim().split(/\s*\n\s*/), ["draft_document", sentence, "Page 1"]);
});

test("long drafts keep body content and a numbered footer on each page", async () => {
  const paragraphs = Array.from({ length: 80 }, (_, i) => `Sample paragraph ${i + 1}.`);
  const pages = readPages(await renderMarkdownToPdf(paragraphs.join("\n\n"), {
    page_header: "Draft review",
    page_footer: "Synthetic sample",
  }));
  assert.ok(pages.length > 1);
  for (const [i, page] of pages.entries()) {
    assert.match(page, /Draft review/);
    assert.match(page, /Sample paragraph/);
    assert.match(page, new RegExp(`Synthetic sample\\s+Page ${i + 1}\\s*$`));
  }
  assert.deepEqual(pages.join("").match(/Sample paragraph \d+\./g), paragraphs);
});
