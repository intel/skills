/**
 * Skill descriptions are Markdown-flavoured plain text: a few of them lean on
 * `code spans` and **bold** for emphasis. Rendering them literally would show the
 * backticks and asterisks, so this converts just those two inline forms and
 * escapes everything else.
 */

const HTML_ESCAPES: Record<string, string> = {
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;',
};

export function escapeHtml(text: string): string {
  return text.replace(/[&<>"']/g, (char) => HTML_ESCAPES[char]!);
}

/**
 * Ensures every visible "Intel" carries the ® mark (R-3.4), skipping code spans
 * and occurrences that already have ®.
 */
export function addIntelTrademark(text: string): string {
  return text.replace(/\bIntel\b(?!®)/g, 'Intel®');
}

export function renderInline(text: string): string {
  // Split on backtick code spans so `Intel` inside inline code is left untouched.
  const parts = text.split(/(`[^`]+`)/g);
  return parts
    .map((part) => {
      if (part.startsWith('`') && part.endsWith('`') && part.length >= 2) {
        return `<code>${escapeHtml(part.slice(1, -1))}</code>`;
      }
      return escapeHtml(addIntelTrademark(part)).replace(
        /\*\*([^*]+)\*\*/g,
        '<strong>$1</strong>',
      );
    })
    .join('');
}
