/** Lightweight markdown → styled HTML for reports (no extra deps). */

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

export function markdownToHtml(md: string): string {
  const lines = md.split("\n");
  const out: string[] = [];
  let inQuickWins = false;
  let inOl = false;

  const closeOl = () => {
    if (inOl) {
      out.push("</ol>");
      inOl = false;
    }
  };

  for (let raw of lines) {
    const line = raw.trimEnd();
    if (line.startsWith("## ")) {
      closeOl();
      inQuickWins = line.toLowerCase().includes("quick win");
      out.push(`<h2>${inline(escapeHtml(line.slice(3)))}</h2>`);
      continue;
    }
    if (line.startsWith("# ")) {
      closeOl();
      out.push(`<h1>${inline(escapeHtml(line.slice(2)))}</h1>`);
      continue;
    }
    if (line.startsWith("> ")) {
      closeOl();
      const quote = inline(escapeHtml(line.slice(2)));
      const box = "div";
      out.push("<" + box + ' class="anomaly-callout"><p>' + quote + "</p></" + box + ">");
      continue;
    }
    const olMatch = /^\d+\.\s+(.+)$/.exec(line);
    if (olMatch) {
      if (!inOl) {
        out.push('<ol class="action-list">');
        inOl = true;
      }
      out.push(`<li>${inline(escapeHtml(olMatch[1]))}</li>`);
      continue;
    }
    if (line.startsWith("- ") || line.startsWith("* ")) {
      closeOl();
      const cls = inQuickWins ? ' class="quick-wins"' : "";
      out.push(`<p${cls}>• ${inline(escapeHtml(line.slice(2)))}</p>`);
      continue;
    }
    if (!line) {
      closeOl();
      continue;
    }
    closeOl();
    out.push(`<p>${inline(escapeHtml(line))}</p>`);
  }
  closeOl();
  return out.join("\n");
}

function inline(s: string): string {
  return s.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
}

type Props = { markdown: string; className?: string };

export function MarkdownContent({ markdown, className = "report-md" }: Props) {
  const html = markdownToHtml(markdown);
  return (
    <div
      className={className}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
