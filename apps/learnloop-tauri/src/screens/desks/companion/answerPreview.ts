// The start of a companion answer, as the pad copy's preview shows it.
//
// The preview is rendered by the same Markdown and maths renderer as the reply, so it must be Markdown that renders
// on its own: it is made of whole blocks from the start of the reply, never of cut lines. A block ends at a blank
// line, except inside a fenced code block or a display equation ($$ … $$, \[ … \], \begin{…} … \end{…}), which stays
// one block however many lines and blank lines it holds; cutting one in two leaves an environment unclosed, which the
// renderer shows as a parse error in red. The reply's own lines are kept as written (indentation makes a nested list).

/** How much of the reply the preview shows: the six lines it always has. A first block longer than that is kept
 *  whole, because half an equation says less than a longer preview. */
const PREVIEW_LINES = 6;

/** What closes the display block a line opens, or null when it opens none (or closes it on the same line). */
function opensDisplay(line: string): string | null {
  const fence = /^(`{3,}|~{3,})/.exec(line);
  if (fence) return fence[1];
  if (line.startsWith("$$") && !line.slice(2).includes("$$")) return "$$";
  if (line.startsWith("\\[") && !line.includes("\\]")) return "\\]";
  const environment = /^\\begin\{([^}]+)\}/.exec(line);
  if (environment && !line.includes(`\\end{${environment[1]}}`)) return `\\end{${environment[1]}}`;
  return null;
}

function blocksOf(markdown: string): string[][] {
  const blocks: string[][] = [];
  let current: string[] = [];
  let closer: string | null = null;
  for (const line of markdown.replace(/\r\n?/g, "\n").split("\n")) {
    const bare = line.trim();
    if (closer !== null) {
      current.push(line);
      if (bare.includes(closer)) closer = null;
      continue;
    }
    if (!bare) {
      if (current.length) blocks.push(current);
      current = [];
      continue;
    }
    current.push(line);
    closer = opensDisplay(bare);
  }
  if (current.length) blocks.push(current);
  return blocks;
}

export function answerPreview(answerMd: string): string {
  const taken: string[][] = [];
  let lines = 0;
  for (const block of blocksOf(answerMd)) {
    const size = block.filter((line) => line.trim()).length;
    if (taken.length > 0 && lines + size > PREVIEW_LINES) break;
    taken.push(block);
    lines += size;
  }
  return taken.map((block) => block.join("\n")).join("\n\n");
}
