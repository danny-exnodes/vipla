// Search of the part list. The names come from the module files and are English; the words below stand for the pieces of a name, so that a Vietnamese word finds it.
const VI = {
  abdomen: "bụng", ankle: "cổ chân", arch: "vòm", arm: "tay đòn cánh tay", ball: "cầu", bar: "thanh", barrel: "ống", base: "đế nền", bearing: "ổ bi vòng bi", belt: "đai thắt lưng", black: "đen", block: "khối", bone: "xương khung", box: "hộp",
  buttock: "mông", calf: "bắp chân", cap: "nắp chụp", carbon: "tấm carbon", carrier: "giá đỡ", cheek: "má bên", chest: "ngực", clamp: "kẹp", clip: "kẹp", collar: "cổ áo vòng", column: "cột", core: "lõi", cover: "nắp ốp", crank: "tay quay", crest: "mào", cross: "chữ thập", crotch: "háng", crunch: "bụng gập",
  disc: "đĩa", dowel: "chốt", drum: "trống", elbow: "khuỷu tay", flange: "mặt bích", foot: "bàn chân", forearm: "cẳng tay", frame: "khung", front: "trước", gap: "khe", gold: "vàng", hand: "bàn tay", head: "đầu", heel: "gót", hinge: "bản lề", hip: "hông", horn: "tay servo", hub: "moay ơ",
  in: "trong", inner: "trong", insert: "miếng chèn", instep: "mu bàn chân", key: "then", knee: "gối", lid: "nắp", liner: "lót", link: "thanh nối", lo: "dưới", lock: "khóa", lower: "dưới", mid: "giữa", neck: "cổ", out: "ngoài",
  outer: "ngoài", outsole: "đế ngoài", peg: "chốt", pelvis: "xương chậu hông", pin: "chốt", piston: "pít tông", pitch: "gập", plate: "tấm", plug: "nút", post: "trụ", rear: "sau", rim: "vành", ring: "vòng khóa", riser: "cột nâng", rod: "thanh", roll: "dang lật",
  servo: "servo", shaft: "trục", shell: "ốp vỏ giáp", shin: "ống chân", shoulder: "vai", side: "bên", skirt: "ốp viền", skull: "sọ đầu", slide: "trượt", slot: "rãnh", sole: "đế", spacer: "đệm", spear: "giáo", spine: "xương sống", stand: "chân đế", stop: "chặn", strap: "đai", strip: "dải",
  strut: "thanh chống", stud: "chốt", tab: "tai", thigh: "đùi", toe: "mũi chân", top: "trên", tube: "ống", twist: "bắp tay xoay", up: "trên", upper: "trên", waist: "eo", well: "hốc", welt: "viền", white: "trắng", wire: "dây", wires: "dây", wrist: "cổ tay", yaw: "xoay", yoke: "càng",
};
const low = (s) => s.normalize("NFC").toLowerCase();
const plain = (s) => s.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/g, "d");

export function entry(name, what, module, label) {
  const text = low([name, what, module, label, ...name.split(/[_\d]+/).map((w) => VI[w] || "")].join(" "));
  return { text, plain: plain(text) };
}
// Every word of the question must be there. Typed with marks it must have them, typed without it finds both.
export const found = (e, question) => low(question).split(/\s+/).filter(Boolean).every((w) => e.text.includes(w) || e.plain.includes(w));

// Text under the search field when nothing was found
export const nothing = (asked, hits) => (asked && !hits ? `Không có mảnh nào khớp với “${asked}”.` : "");
