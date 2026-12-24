// Which face of the page: "show" (Trình diễn) or "work" (Kỹ thuật). Each one is loaded when it is first wanted.
// <html data-public> is written by the gate of the public link: it opens with the show. At home the page opens with the workbench.
const root = document.documentElement, $ = (id) => document.getElementById(id), NAMES = { show: "#trinh-dien", work: "#ky-thuat" };
let show = null, work = null, ask = 0;

async function face(which) {
  const mine = ++ask;
  root.dataset.face = which;
  if (which === "show") {
    document.title = "VPII Tusker, VIPLA";
    show ??= import("./show.js");
    const s = await show;
    if (mine === ask) s.start();
  } else {
    if (show) (await show).stop();
    work ??= import("./main.js");
    const w = await work;
    if (mine === ask) w.shown?.();
  }
}
function turn(which) { history.replaceState(null, "", NAMES[which]); face(which); (which === "show" ? $("to-work") : $("to-show")).focus({ preventScroll: true }); }
$("to-work").onclick = () => turn("work");
$("to-show").onclick = () => turn("show");
face(location.hash === NAMES.show ? "show" : location.hash === NAMES.work ? "work" : "public" in root.dataset ? "show" : "work");
