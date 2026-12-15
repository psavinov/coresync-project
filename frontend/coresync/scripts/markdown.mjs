// Build-time Markdown → HTML for the help center (I-14.14). A deliberately small subset, enough for short help
// pages written in this repo: `#`–`###` headings, paragraphs, `-` / `1.` lists, **bold**, *italic*, `code` and
// [links](url). Everything is HTML-escaped first, so the output contains only the tags generated here; link
// targets must be relative (`/help/…`, `#…`), https, or `mailto:` a plain address.

const ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
const escape = (text) => text.replace(/[&<>"']/g, (c) => ESCAPES[c]);

function slugify(text) {
  return text.toLowerCase().replace(/<[^>]+>/g, '').replace(/&[a-z#0-9]+;/g, '').trim()
    .replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '');
}

function inline(text) {
  return escape(text)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([^*]+)\*/g, '<em>$1</em>')
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (match, label, href) => {
      // B-120: mailto: too, for a plain address only (no ?subject= or other parameters)
      if (!/^(\/|#|https:\/\/|mailto:[\w.+-]+@[\w-]+(\.[\w-]+)+$)/.test(href)) throw new Error(`help markdown: link target not allowed: ${href}`);
      return `<a href="${href}">${label}</a>`;
    });
}

/** `{title, html, links}`: the first `# ` heading is the title (not repeated in html); `links` are the /help/ targets. */
export function renderMarkdown(source) {
  const lines = source.replace(/\r\n?/g, '\n').split('\n');
  const out = [];
  let title = null;
  let paragraph = [];
  let list = null;   // {tag, items}
  const flushParagraph = () => {
    if (paragraph.length) out.push(`<p>${inline(paragraph.join(' '))}</p>`);
    paragraph = [];
  };
  const flushList = () => {
    if (list) out.push(`<${list.tag}>${list.items.map((item) => `<li>${inline(item)}</li>`).join('')}</${list.tag}>`);
    list = null;
  };
  for (const raw of lines) {
    const line = raw.trimEnd();
    const heading = /^(#{1,3})\s+(.+)$/.exec(line);
    const bullet = /^[-*]\s+(.+)$/.exec(line);
    const numbered = /^\d+\.\s+(.+)$/.exec(line);
    if (heading) {
      flushParagraph(); flushList();
      const level = heading[1].length;
      if (level === 1 && title === null) { title = heading[2].trim(); continue; }
      const html = inline(heading[2].trim());
      out.push(`<h${level} id="${slugify(html)}">${html}</h${level}>`);
    } else if (bullet || numbered) {
      flushParagraph();
      const tag = bullet ? 'ul' : 'ol';
      if (list && list.tag !== tag) flushList();
      if (!list) list = { tag, items: [] };
      list.items.push((bullet || numbered)[1]);
    } else if (!line.trim()) {
      flushParagraph(); flushList();
    } else if (list && /^\s{2,}\S/.test(raw)) {
      list.items[list.items.length - 1] += ` ${line.trim()}`;   // continuation of a list item
    } else {
      flushList();
      paragraph.push(line.trim());
    }
  }
  flushParagraph(); flushList();
  const html = out.join('\n');
  const links = [...html.matchAll(/href="\/help\/([^"#]*)/g)].map((m) => m[1]);
  return { title: title || '', html, links };
}

/** Vite plugin: `import page from './x.md'` → `{title, html, links}` rendered at build time. */
export function helpMarkdown() {
  return {
    name: 'help-markdown',
    transform(code, id) {
      if (!id.endsWith('.md')) return null;
      return { code: `export default ${JSON.stringify(renderMarkdown(code))};`, map: null };
    },
  };
}
