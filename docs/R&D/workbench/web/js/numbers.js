// Number fields that read 2,5 and 2.5 alike in every browser. A field of type "number" drops the comma without a word where the browser is not Vietnamese: 2,5 became 25.
export const decimal = (text) => (/^\s*[-+\u2212]?(\d+([.,]\d*)?|[.,]\d+)\s*$/.test(text) ? +text.trim().replace("\u2212", "-").replace(",", ".") : NaN);
export const written = (v) => (v === "" || Number.isNaN(v) ? "" : String(+(+v).toFixed(6)).replace(".", ","));

// "2026-12-24 06:54" of the server -> "24/12/2026 06:54"
export const day = (text) => text.replace(/^(\d{4})-(\d\d)-(\d\d)/, "$3/$2/$1");

// An input with .number, NaN if it does not hold one. A number typed with a point stands there with a comma as soon as the field is left. Arrow up and down change it by `step`, within min and max.
export function numberField({ value = "", min = -Infinity, max = Infinity, step = 1, ...more } = {}) {
  const f = Object.assign(document.createElement("input"), { type: "text", inputMode: "decimal", autocomplete: "off", value: written(value), ...more });
  Object.defineProperty(f, "number", { get: () => decimal(f.value), set: (v) => { f.value = written(v); } });
  f.addEventListener("change", () => { if (!Number.isNaN(f.number)) f.number = f.number; });
  f.addEventListener("keydown", (e) => {
    if ((e.key !== "ArrowUp" && e.key !== "ArrowDown") || !(f.number === f.number)) return;
    e.preventDefault();
    f.number = Math.min(max, Math.max(min, f.number + (e.key === "ArrowUp" ? step : -step)));
    for (const x of ["input", "change"]) f.dispatchEvent(new Event(x, { bubbles: true }));
  });
  return f;
}
