// "Thông số": type a size, build a new version, see its report; the source folder stays as it is.
import { numberField } from "./numbers.js";

export function register(app) {
  const p = app.panel({ id: "params", title: "Thông số" });
  const el = (tag, text = "", cls = "", more = {}) => Object.assign(document.createElement(tag), { textContent: text, className: cls }, more);
  const num = (v) => String(+(+v).toFixed(4)).replace(".", ",");
  let asked = 0, busy = false, state = null, fields = new Map();                       // fields: name -> input

  const problem = el("p", "", "bad", { hidden: true, role: "alert" });
  problem.style.cssText = "white-space: pre-wrap; overflow-wrap: anywhere; max-height: 220px; overflow-y: auto";
  const where = el("div"), form = el("form", "", "", { noValidate: true }), result = el("div");
  p.body.append(where, form, problem, result);
  const say = (text) => { problem.textContent = text; problem.hidden = !text; };

  const changed = () => [...fields].filter(([n, f]) => f.number !== state.params[n].value);
  function mark() {
    const c = new Set(changed().map(([n]) => n));
    for (const [n, f] of fields) {
      const { min, max } = state.params[n], bad = !(f.number >= min && f.number <= max);
      f.setAttribute("aria-invalid", bad);
      f.style.borderColor = bad ? "var(--bad)" : ""; f.style.background = bad ? "var(--bad-soft)" : c.has(n) ? "var(--act-soft)" : "";
      f.disabled = busy;
    }
    const b = form.querySelector("[type=submit]");
    if (b) { b.disabled = busy || !c.size; b.textContent = busy ? "Đang dựng và kiểm tra…" : "Dựng bản mới"; }
    const back = where.querySelector("button");
    if (back) back.disabled = busy;
  }

  function list(title, rows, cls = "") {
    if (!rows.length) return [];
    const ul = el("ul", "", cls);
    ul.style.cssText = "margin: 2px 0 0; padding-left: 16px; overflow-wrap: anywhere";
    ul.append(...rows.map((r) => el("li", r)));
    return [el("h3", `${title}: ${rows.length}`), ul];
  }
  function show() {
    const { params, reason, version, report, source_values: base } = state;
    where.replaceChildren(); form.replaceChildren(); result.replaceChildren(); fields = new Map();
    if (version) {
      const back = el("button", "Về bản gốc", "", { type: "button", onclick: () => act("/api/build/source", {}, "Đã mở lại bản gốc.") });
      const name = el("p", `Đang xem bản dựng ${version}.`);
      name.style.overflowWrap = "anywhere"; back.style.margin = "4px 0";
      where.append(name, back);
    }
    if (!params) { form.append(el("p", reason, "soft")); return; }
    for (const [n, s] of Object.entries(params)) {
      const row = el("label"), text = el("span", s.label), f = numberField({ step: 0.1, min: s.min, max: s.max, value: s.value, name: n, oninput: mark });
      row.style.cssText = "display: grid; grid-template-columns: minmax(0, 1fr) 68px 24px; align-items: center; gap: 0 6px; margin-bottom: 5px";
      const range = el("small", `${num(s.min)} đến ${num(s.max)}` + (base[n] !== s.value ? `, bản gốc ${num(base[n])}` : ""), "soft");
      range.style.display = "block"; text.append(range);
      row.append(text, f, el("span", s.unit, "soft"));
      fields.set(n, f); form.append(row);
    }
    form.append(el("button", "", "", { type: "submit" }), el("p", "Bản gốc không bị sửa. Bản cũ nhất tự xóa khi bộ nhớ đệm đầy.", "soft"));
    if (report) {
      const verdict = el("p", report.ok ? `Kiểm tra nhanh: không thấy lỗi${report.but ? `, nhưng ${report.but}` : ""}.` : `Kiểm tra nhanh: ${report.problems.length} lỗi.`, report.ok && !report.but ? "" : "bad");
      verdict.style.fontWeight = 600;
      const { tested, remembered } = report.pairs;
      result.append(el("h3", "Báo cáo bản này"), verdict, el("p", `Ước tính trên máy, ${report.note}. ${report.parts} mảnh, tính ${tested} cặp, dùng lại ${remembered} cặp.`, "soft"),
        ...list("Lỗi", report.problems, "bad"), ...list("Chỉ giữ bằng ma sát", report.escape.no_positive_catch, "bad"), ...list("Chưa kiểm tra", report.not_tested));
    }
    mark();
  }

  async function refresh() {
    const mine = ++asked;
    try {
      const s = await app.api.get("/api/params");
      if (mine !== asked) return;
      state = s; say(""); show();
    } catch (e) { if (mine === asked) say(e.message); }
  }
  async function act(path, body, done) {
    if (busy) return;
    busy = true; say(""); mark();
    app.status("Đang làm, có thể mất tới vài phút…");
    try {
      await app.api.post(path, body);
      await app.load();                                                                // its "model" event fetches the sizes and the report
      if (!document.getElementById("status").classList.contains("bad")) app.status(done);
    } catch (e) { say(e.message); app.status(""); } finally { busy = false; mark(); }
  }
  form.onsubmit = (e) => {
    e.preventDefault();
    const params = {};
    for (const [n, f] of changed()) {
      const { label, min, max, unit } = state.params[n];
      if (!(f.number >= min && f.number <= max)) { say(`${label}: cần một số từ ${num(min)} đến ${num(max)} ${unit}`); f.focus(); return; }
      params[n] = f.number;
    }
    if (Object.keys(params).length) act("/api/build", { params }, "Đã dựng và mở bản mới.");
  };
  app.on("model", refresh);
}
