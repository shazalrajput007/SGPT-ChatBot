const { marked, DOMPurify, hljs } = window;

marked.setOptions({ gfm: true, breaks: true });

export function renderMarkdown(text) {
  const rawHtml = marked.parse(text);

  // LLM ka output untrusted hai, isliye HTML ko sanitize karna zaroori hai (XSS se bachao)
  const cleanHtml = DOMPurify.sanitize(rawHtml);

  const tpl = document.createElement("template");
  tpl.innerHTML = cleanHtml;

  tpl.content.querySelectorAll("pre code").forEach((el) => hljs.highlightElement(el));
  tpl.content.querySelectorAll("a").forEach((a) => {
    a.target = "_blank";
    a.rel = "noopener noreferrer";
  });

  return tpl.innerHTML;
}