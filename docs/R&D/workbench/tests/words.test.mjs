// node --test "docs/R&D/workbench/tests/words.test.mjs"
import assert from "node:assert/strict";
import test from "node:test";
import { entry, found, nothing } from "../web/js/words.js";

const cap = entry("knee_cap", "tough resin; two hexagonal press pegs", "core", "Khối gối, trái"), shell = entry("R_thigh_shell_outer", "tough resin", "leg", "Đùi, phải"), pin = entry("link_pin", "steel pin 3 x 9", "leg", "Tay servo gối, trái");

test("Vietnamese words find parts with English names", () => {
  for (const q of ["gối", "nắp gối", "NẮP", "khối gối", "nap goi", "knee", "cap knee"]) assert.ok(found(cap, q), q);
  for (const q of ["ốp", "đùi phải", "dui", "vỏ"]) assert.ok(found(shell, q), q);
  assert.ok(found(pin, "chốt") && found(pin, "steel"));
});

test("a word with its marks is not taken for another one, and all words must fit", () => {
  assert.ok(!found(cap, "ốp") && !found(shell, "gối") && !found(cap, "nắp đùi") && !found(pin, "nắp"));
  assert.ok(!found(entry("top_plate", "stop", "", "Hông"), "ốp"), "ốp is not the end of 'top'");
  assert.ok(found(cap, "") && found(cap, "  "));
});

test("a search without a hit says so with the word that was asked, an empty field says nothing", () => {
  assert.equal(nothing("zzz", 0), "Không có mảnh nào khớp với “zzz”.");
  assert.equal(nothing("zzz", 2), ""); assert.equal(nothing("", 0), "");
});
