import DOMPurify from "dompurify";
import { marked } from "marked";

marked.setOptions({ breaks: true, gfm: true });

// The Writer cites passages as literal "[S1]", "[S2]"... in final_answer.
// Markdown has no native syntax for that, so turn each marker into a link
// to the matching entry in the Sources panel (id="source-S1") before
// handing the text to marked - this runs on the raw markdown source, not
// on sanitized HTML, so the only attributes it introduces are the ones
// explicitly allow-listed below.
function linkifyCitations(source: string): string {
  return source.replace(/\[S(\d+)\]/g, (match, num) => {
    const label = `S${num}`;
    return `<a href="#source-${label}" class="citation-link" data-citation="${label}">${match}</a>`;
  });
}

// final_answer is LLM-generated text grounded in retrieved document/web
// content - which can itself contain adversarial text (prompt injection
// attempts, stray HTML). Rendering it as Markdown must go through a
// sanitizer; raw dangerouslySetInnerHTML on unsanitized model output would
// be a stored-XSS vector.
export function renderSafeMarkdown(source: string): string {
  const html = marked.parse(linkifyCitations(source), { async: false });
  return DOMPurify.sanitize(html, {
    ALLOWED_TAGS: [
      "p", "br", "strong", "em", "ul", "ol", "li", "blockquote",
      "code", "pre", "h1", "h2", "h3", "h4", "a", "table", "thead",
      "tbody", "tr", "th", "td", "hr",
    ],
    ALLOWED_ATTR: ["href", "class", "data-citation"],
  });
}
