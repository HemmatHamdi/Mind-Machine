// Insert only text and supported formatting. Model-provided attributes are discarded.
const allowedTags = new Set('p strong em del h1 h2 h3 h4 h5 h6 ul ol li blockquote table thead tbody tr th td a br hr code pre'.split(' '));
function formattedNode(node, arabic) {
  if (node.nodeType === Node.TEXT_NODE) return document.createTextNode(node.textContent);
  const tag = node.localName;
  if (!tag || ['script', 'style', 'template'].includes(tag)) return document.createDocumentFragment();
  const element = allowedTags.has(tag) ? document.createElement(tag) : document.createDocumentFragment();
  for (const child of node.childNodes) element.append(formattedNode(child, arabic));
  if (tag === 'a') {
    let url;
    try { url = new URL(node.getAttribute('href')); } catch { return element; }
    if (['https:', 'http:'].includes(url.protocol)) {
      element.href = url.href;
      element.target = '_blank';
      element.rel = 'noopener noreferrer';
      if (element.textContent.trim() === node.getAttribute('href')) {
        element.textContent = (arabic ? 'فتح المصدر · ' : 'Open source · ') + url.hostname.replace(/^www\./, '');
      }
    }
  }
  if (tag === 'th') element.scope = 'col';
  if (tag === 'table') {
    const wrap = document.createElement('div');
    wrap.className = 'table-wrap';
    wrap.append(element);
    return wrap;
  }
  return element;
}

function renderReply(output, reply) {
  // Direction follows the language most of the text is in, so an English reply that
  // quotes a few Arabic names (in brackets) still reads left-to-right.
  const arabicLetters = (reply.match(/[\u0621-\u064a]/g) || []).length;
  const latinLetters = (reply.match(/[A-Za-z]/g) || []).length;
  const arabic = arabicLetters > latinLetters;
  output.dir = arabic ? 'rtl' : 'ltr';
  output.lang = arabic ? 'ar' : 'en';
  const template = document.createElement('template');
  template.innerHTML = marked.parse(reply, {gfm: true, breaks: true});
  const fragment = document.createDocumentFragment();
  for (const node of template.content.childNodes) fragment.append(formattedNode(node, arabic));
  output.replaceChildren(fragment);
}
