// Tool files, in the order of their buttons. Each file exports register(app); see main.js for what app offers.
// A file that does not exist yet, or that throws, leaves its button switched off and nothing else changes.
// needs: a file of the module folder without which the tool cannot work.
// group: where its button stands (look, check, change). home: only at home, on the public link the tool is not there at all.
// api: the files wb/api_<name>.py it asks. If the server could not load one of them, the button is switched off and the page says why.
export const TOOLS = [
  { id: "section", file: "section.js", label: "Cắt lớp", group: "look", api: ["section"] },
  { id: "measure", file: "measure.js", label: "Đo", group: "look", api: ["bore", "section"] },
  { id: "explode", file: "explode.js", label: "Tách rời", group: "look", api: ["section"] },
  { id: "steps", file: "steps.js", label: "Bước lắp", group: "look", needs: "build-order.json", api: ["steps"] },
  { id: "notes", file: "notes.js", label: "Ghi chú", group: "change", home: true, api: ["notes"] },
  { id: "concept", file: "concept.js", label: "Concept", group: "look", api: ["concept"] },
  { id: "params", file: "params.js", label: "Thông số", group: "change", home: true, api: ["params"] },
  { id: "versions", file: "versions.js", label: "Bản lưu", group: "change", home: true, api: ["versions"] },
  { id: "edits", file: "edits.js", label: "Sửa tay", group: "change", home: true, api: ["edits"] },
  { id: "bed", file: "bed.js", label: "Bàn in", group: "check", home: true, api: ["bed"] },
  { id: "stress", file: "stress.js", label: "Độ bền", group: "check", home: true, api: ["stress"] },
];

// What the server and the browser could not load -> [{id, label, why}], id null for a file that belongs to no tool. files, broken_api: answer of /api/tools
export function missing({ files, broken_api }, tools = TOOLS) {
  const out = [], known = new Set(tools.flatMap((t) => t.api));
  for (const t of tools) {
    const why = [...(files.includes(t.file) ? [] : [`thiếu file web/js/${t.file}`]), ...t.api.filter((a) => `api_${a}` in broken_api).map((a) => `máy chủ không nạp được wb/api_${a}.py (${broken_api[`api_${a}`]})`)];
    if (why.length) out.push({ id: t.id, label: t.label, why: why.join("; ") });
  }
  for (const [n, why] of Object.entries(broken_api)) if (!known.has(n.replace(/^api_/, ""))) out.push({ id: null, label: `wb/${n}.py`, why: `máy chủ không nạp được file này (${why})` });
  return out;
}
