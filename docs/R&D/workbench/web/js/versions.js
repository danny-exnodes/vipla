// "Bản lưu": save the open folder, compare two versions (parts that differ are orange), restore as a new folder, go back to a temporary version that was left; mesh files in and out.
import { day } from "./numbers.js";

const ORANGE = "#e0781a", OPEN = "open";
const el = (tag, text = "", cls = "", more = {}) => Object.assign(document.createElement(tag), { textContent: text, className: cls }, more);
const comma = (n) => String(n).replace(".", ",");
const mega = (n) => (n < 0.1 ? "dưới 0,1 MB" : `${comma(n)} MB`);
const FRONT = [-0.55, 1, 0.22];                                                        // the first look of the page

export function register(app) {
  const view = app.scene, dimmed = new Set();                                          // solids this tool made see-through
  let state = null, busy = false, round = 0;
  const p = app.panel({ id: "versions", title: "Bản lưu", open: () => refresh(), close: clear });

  const said = el("p", "", "bad", { hidden: true, role: "alert" });
  said.style.cssText = "overflow-wrap: anywhere; white-space: pre-wrap";
  const say = (text) => { said.textContent = text; said.hidden = !text; };
  const block = (title) => { const s = el("section"); s.append(el("h3", title)); return s; };
  const button = (text, f, more = {}) => { const b = el("button", text, "", { type: "button", onclick: f, ...more }); return b; };
  const wide = (e) => { e.style.cssText = "width: 100%; min-width: 0"; return e; };

  // ---------------------------------------------------------------- the panel
  const back = el("p"), form = el("form", "", "row"), label = el("input", "", "", { type: "text", maxLength: 100, placeholder: "Tên bản lưu, ví dụ: trước khi sửa vai", ariaLabel: "Tên bản lưu" });
  const save = el("button", "Lưu bản đang mở", "", { type: "submit" }), room = el("p", "", "soft");
  wide(label); form.append(label, save);

  const comparing = block("So hai bản"), first = wide(el("select", "", "", { ariaLabel: "Bản thứ nhất" })), second = wide(el("select", "", "", { ariaLabel: "Bản thứ hai" })), result = el("div", "", "", { role: "status" });
  const compareRow = el("div", "", "row"), go = button("So sánh", compare), stop = button("Bỏ tô màu", clear, { hidden: true });
  compareRow.append(go, stop); compareRow.style.margin = "4px 0";
  comparing.append(first, second, compareRow, result);
  second.style.marginTop = "4px";

  const saved = block("Các bản đã lưu"), list = el("div");
  saved.append(list);
  const lately = block("Bản tạm gần đây"), late = el("div");
  lately.append(el("p", "Bản sửa tay, dựng lại, khôi phục hoặc nhập, kể cả bản vừa rời khi bấm Hoàn tác. Bản cũ nhất tự xóa khi hết chỗ; muốn giữ thì mở ra rồi lưu.", "soft"), late);

  const bring = block("Nhập lưới"), file = el("input", "", "", { type: "file", accept: ".stl,.obj,.3mf", hidden: true }), told = el("div", "", "", { role: "status" });
  const pickFile = button("Mở file STL, OBJ, 3MF…", () => file.click());
  bring.append(pickFile, file, el("p", "Mở thành cụm mới, tối đa 32 MB. File gốc và cụm đang xem không đổi.", "soft"), told);

  const take = block("Xuất file in"), format = el("select", "", "", { ariaLabel: "Định dạng file" }), scope = el("select", "", "", { ariaLabel: "Xuất những khối nào" }), out = el("div", "", "", { role: "status" });
  format.append(new Option("3MF, một file", "3mf"), new Option("STL, mỗi khối một file", "stl"));
  const takeRow = el("div", "", "row"), write = button("Xuất", exportNow);
  takeRow.append(format, scope, write);
  take.append(takeRow, el("p", "Khối bên phải là hình đối xứng, xuất thành khối riêng. Đơn vị mm.", "soft"), out);
  p.body.append(said, back, form, room, comparing, saved, lately, bring, take);

  const name = (v) => `${v.label || "không tên"} (${v.module}, ${day(v.created)})`;
  function show() {
    const { versions, broken, back: before, used_mb, limit_mb } = state;
    back.style.marginBottom = before ? "6px" : "";
    back.replaceChildren(...(before ? [button(`Về cụm trước: ${before}`, () => act("/api/versions/back", {}, "Đã mở lại cụm trước.", "POST", true), { style: "white-space: normal; text-align: left" })] : []));
    room.textContent = `Đang dùng ${used_mb} trên ${limit_mb} MB. Khi hết chỗ, bản dựng, bản nhập và bản xuất cũ nhất tự xóa; bản lưu thì không.`;
    const here = versions.filter((v) => v.module === state.module), away = versions.filter((v) => v.module !== state.module), own = [...here, ...away];
    for (const [s, extra] of [[first, here.length ? [] : [new Option("Chọn một bản…", "")]], [second, [new Option("Bản đang mở", OPEN)]]]) {      // a version of another module is offered, but never chosen by itself
      const was = s.value, group = el("optgroup", "", "", { label: "Của cụm khác" });
      group.append(...away.map((v) => new Option(name(v), v.id)));
      s.replaceChildren(...extra, ...here.map((v) => new Option(name(v), v.id)), ...(away.length ? [group] : []));
      if ([...s.options].some((o) => o.value === was)) s.value = was;
    }
    late.replaceChildren(...state.recent.map((r) => {
      const row = el("div", "", "row"), text = el("span", `${r.name}, ${day(r.created)}${r.open ? " · đang mở" : ""}`);
      row.style.cssText = "flex-wrap: nowrap; align-items: center; justify-content: space-between; margin-top: 3px"; text.style.cssText = "min-width: 0; overflow-wrap: anywhere";
      row.append(text);
      if (!r.open) row.append(button("Mở", () => act("/api/versions/open", { id: r.id }, "Đã mở lại bản tạm.", "POST", true), { ariaLabel: `Mở ${r.name}, ${day(r.created)}` }));
      return row;
    }));
    if (!state.recent.length) late.append(el("p", "Chưa có bản tạm nào.", "soft"));
    if (state.older) late.append(el("p", `Còn ${state.older} bản tạm cũ hơn không hiện ở đây.`, "soft"));
    list.replaceChildren(...own.map(card), ...broken.map((f) => el("p", `Bản ghi ${f} bị hỏng, không mở được.`, "bad")));
    if (!versions.length && !broken.length) list.append(el("p", "Chưa có bản lưu nào.", "soft"));
    free();
  }
  function card(v) {
    const box = el("article"), title = el("p", v.label || "không tên"), row = el("div", "", "row"), drop = button("Xóa", null);
    box.style.cssText = "border-top: 1px solid var(--line); padding: 5px 0; margin-top: 5px"; title.style.cssText = "font-weight: 600; overflow-wrap: anywhere"; row.style.marginTop = "3px";
    let sure = false;
    drop.onblur = () => { sure = false; drop.textContent = "Xóa"; drop.setAttribute("aria-label", `Xóa bản lưu ${name(v)}`); };
    drop.onblur();
    drop.onclick = () => {
      if (!sure) { sure = true; drop.textContent = "Bấm lần nữa để xóa hẳn"; drop.removeAttribute("aria-label"); return; }
      act(`/api/versions/${v.id}`, null, "Đã xóa bản lưu.", "DELETE");
    };
    row.append(button("Khôi phục", () => act(`/api/versions/${v.id}/restore`, {}, "Đã mở bản lưu trong một thư mục mới. Cụm gốc không đổi.", "POST", v.module !== state.module), { title: "Mở bản này trong một thư mục mới, cụm gốc không bị ghi đè" }), drop);
    box.append(title, el("p", `${v.module} · ${day(v.created)} · ${v.parts} mảnh, ${v.solids} khối · ${mega(v.mb)}, xóa thì bớt ${mega(v.own_mb)}${v.same ? " · giống hệt bản đang mở" : ""}`, "soft"));
    if (v.damaged.length) box.append(el("p", `Hỏng, không khôi phục được: ${v.damaged.slice(0, 5).join(", ")}${v.damaged.length > 5 ? ` và ${v.damaged.length - 5} file nữa` : ""}. Nếu cụm đang mở còn các file này thì lưu lại một bản sẽ sửa được.`, "bad"));
    box.append(row);
    return box;
  }
  function free() {                                                                    // which buttons can be used now
    for (const b of p.body.querySelectorAll("button")) b.disabled = busy;
    go.disabled = busy || !first.value;
    const n = app.selection.length, was = scope.value;
    scope.replaceChildren(new Option("Mọi mảnh in", "all"), new Option(`Đang chọn (${n} khối)`, "chosen", false, false));
    scope.options[1].disabled = !n;
    scope.value = was === "chosen" && n ? "chosen" : "all";
  }

  // ---------------------------------------------------------------- work
  async function refresh() {
    const mine = ++round;
    try {
      const s = await app.api.get("/api/versions");
      if (mine === round) { state = s; show(); }
    } catch (e) { if (mine === round) say(e.message); }
  }
  async function work(text, f) {
    if (busy) return;
    busy = true; say(""); free(); app.status(text);
    try { await f(); } catch (e) { say(e.message); said.scrollIntoView({ block: "nearest" }); app.status(""); } finally { busy = false; free(); }
  }
  const act = (path, body, done, method = "POST", other = false) => work("Đang làm…", async () => {
    await app.api.call(method, path, body || undefined);
    if (method === "POST" && path !== "/api/versions") { await app.load(); if (other) view.fit(null, FRONT); if (document.getElementById("status").classList.contains("bad")) return; } else await refresh();
    app.status(done);
  });
  form.onsubmit = (e) => { e.preventDefault(); act("/api/versions", { label: label.value }, "Đã lưu bản đang mở.").then(() => { if (said.hidden) label.value = ""; }); };

  file.onchange = () => {
    const f = file.files[0];
    file.value = "";
    if (!f) return;
    told.replaceChildren();
    if (f.size > 32 * 1024 * 1024) { say(`${f.name} nặng ${comma((f.size / 1048576).toFixed(1))} MB, quá 32 MB nên trang không nhận. Hãy giảm số tam giác hoặc tách file.`); return; }
    work(`Đang đọc ${f.name}…`, async () => {
      const answer = await fetch(`/api/import?name=${encodeURIComponent(f.name)}`, { method: "POST", body: f }).catch(() => { throw new Error("không liên lạc được với máy chủ của trang. Cửa sổ lệnh chạy trang có thể đã đóng: mở lại nó rồi tải lại trang này"); });
      const r = await answer.json();
      if (!answer.ok) throw new Error(r.error);
      await app.load();
      view.fit(null, FRONT);
      const some = r.parts.slice(0, 12).map((x) => `${x.name}: ${x.size_mm.map(comma).join(" × ")} mm${x.problem ? `, ${x.problem}` : ""}`);
      told.replaceChildren(el("p", `Đã nhập ${r.parts.length} mảnh từ ${f.name}. Kiểm tra lại kích thước:`), ...items(some, r.parts.length - some.length), ...r.notes.map((t) => el("p", t, "note")));
      if (r.not_testable.length) told.append(el("p", `Không kiểm tra được ${r.not_testable.length} mảnh: ${r.not_testable.slice(0, 20).join(", ")}. Các phép thử bỏ qua những mảnh này, không có nghĩa là chúng ổn.`, "bad"));
      app.status(r.not_testable.length ? `Đã nhập, nhưng ${r.not_testable.length} mảnh không kiểm tra được.` : "Đã nhập và mở cụm mới.", r.not_testable.length > 0);
    });
  };

  function exportNow() {
    out.replaceChildren();
    const names = scope.value === "chosen" ? app.selection : null;
    work("Đang xuất…", async () => {
      const r = await app.api.post("/api/export", { format: format.value, names });
      const link = el("a", `Tải về ${r.files > 1 ? "file zip" : "file"}`, "", { href: r.url, download: "" }), where = el("p", `Thư mục: ${r.folder}`, "soft");
      where.style.overflowWrap = "anywhere"; link.style.cssText = "color: var(--act); font-weight: 600";
      out.replaceChildren(el("p", `Đã xuất ${r.solids} khối, ${r.files} file, ${mega(r.mb)}.`), link, where, el("p", "Vị trí như lúc robot đứng thẳng, chưa xếp lên khay in.", "soft"));
      if (r.left_out.length) out.append(el("p", `Đã bỏ ra ${r.left_out.length} đồ mua sẵn, không in: ${r.left_out.join(", ")}. Muốn có file của món nào thì chọn món đó rồi xuất phần đang chọn.`, "note"));
      if (r.bought.length) out.append(el("p", `Trong đó có đồ mua sẵn, đừng in: ${r.bought.join(", ")}.`, "bad"));
      if (r.not_closed.length) out.append(el("p", `Lưới không kín, phần mềm cắt lớp có thể in sai: ${r.not_closed.join(", ")}`, "bad"));
      app.status("Đã xuất xong.");
      await refresh();
    });
  }

  // ---------------------------------------------------------------- compare
  function items(rows, more = 0) {
    const ul = el("ul");
    ul.style.cssText = "margin: 2px 0 0; padding-left: 16px; overflow-wrap: anywhere";
    ul.append(...rows.map((r) => (r instanceof Node ? r : el("li", r))), ...(more > 0 ? [el("li", `và ${more} mảnh nữa`)] : []));
    return [ul];
  }
  function clear() {
    result.replaceChildren(); stop.hidden = true;
    for (const n of dimmed) view.ghosts.delete(n);
    if (dimmed.size) app.emit("look");
    dimmed.clear();
    view.highlight([], "", "versions");
  }
  function compare() {
    clear();
    const module = (i) => (i === OPEN ? state.module : state.versions.find((v) => v.id === i)?.module), a = module(first.value), b = module(second.value);
    work("Đang so…", async () => {
      const d = await app.api.get(`/api/versions/${first.value}/diff/${second.value}`), solids = (parts) => app.model.solids.filter((s) => parts.includes(s.part)).map((s) => s.name);
      app.status("");
      const seen = [...d.changed, ...(d.shown === "b" ? d.added : d.shown === "a" ? d.removed : [])], marked = d.shown ? solids(seen) : [];
      if (a !== b) result.append(el("p", `Hai bản này thuộc hai cụm khác nhau (${a} và ${b}) nên khác nhau nhiều là bình thường.`, "note"));
      const rows = [["Khác hình hoặc số bản", d.changed], ["Chỉ có ở bản thứ hai", d.added], ["Chỉ có ở bản thứ nhất", d.removed]].filter(([, names]) => names.length);
      for (const [title, names] of rows) result.append(el("p", `${title}: ${names.length} mảnh`), ...items(names.map((n) => {
        if (!d.shown || !solids([n]).length) return el("li", n);
        const li = el("li"), b = button(n, () => view.fit(solids([n])), { title: "Đưa vào giữa khung" });
        b.style.cssText = "border: 0; background: transparent; padding: 0 2px; min-height: 20px; text-decoration: underline; white-space: normal; text-align: left";
        li.append(b);
        return li;
      })));
      if (!rows.length) result.append(el("p", `Hình của ${app.model.parts.length ? "mọi mảnh" : "các mảnh"} giống nhau.`));
      if (d.files.length) result.append(el("p", `File khác cũng đổi: ${d.files.join(", ")}`, "soft"));
      else if (!rows.length) result.append(el("p", "Mọi file khác cũng giống nhau.", "soft"));
      if (marked.length) {
        result.append(el("p", `Hình đang hiện ${d.shown === "b" ? "bản thứ hai" : "bản thứ nhất"}: mảnh khác tô cam cả mảnh, mảnh giống nhau làm mờ. Chỗ khác trên từng mảnh thì hình không chỉ ra.`, "note"));
        for (const n of view.meshes.keys()) if (!marked.includes(n) && !view.ghosts.has(n)) { view.ghosts.add(n); dimmed.add(n); }
        view.highlight(marked, ORANGE, "versions");
        app.emit("look");
        stop.hidden = false;
      } else if (rows.length) result.append(el("p", d.shown ? "Mảnh khác nhau không có trong bản đang mở nên không tô được trên hình." : "Hình đang hiện một bản khác hai bản này nên không tô màu. Muốn thấy, hãy khôi phục một trong hai.", "note"));
    });
  }
  first.onchange = second.onchange = () => { clear(); free(); };

  app.on("model", () => { clear(); out.replaceChildren(); told.replaceChildren(); refresh(); });
  app.on("select", free);
}
