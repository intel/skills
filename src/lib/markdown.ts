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
 * Ensures visible "Intel" brand mentions carry the ® mark, skipping URLs,
 * slash-delimited paths, and occurrences that already carry ® / ™ / (R) / (TM).
 */
export function addIntelTrademark(text: string): string {
  return text
    .split(/(https?:\/\/\S+)/g)
    .map((segment, index) => {
      // Odd indices are captured URLs; leave them untouched.
      if (index % 2 === 1) return segment;
      return segment.replace(
        /(?<![/\w\\])Intel(?![/\w\\])(?!\s*(?:®|™|\((?:R|r|TM|tm)\)))/g,
        'Intel®',
      );
    })
    .join('');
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
