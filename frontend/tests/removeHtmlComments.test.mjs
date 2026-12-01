import test from "node:test";
import assert from "node:assert/strict";
import { removeHtmlComments } from "../lib/removeHtmlComments.mjs";

test("comment removal cannot join tag fragments into an HTML element", () => {
  const result = removeHtmlComments("<scr<!--x-->ipt>alert(1)</scr<!--x-->ipt>");
  assert.equal(result, "<scr ipt>alert(1)</scr ipt>");
  assert.doesNotMatch(result, /<\/?script\b/i);
});

test("removes escaped comments and leaves a separator", () => {
  assert.equal(removeHtmlComments("before \\<!-- hidden --> after"), "before   after");
});

test("removes successive comments without joining their surrounding text", () => {
  assert.equal(removeHtmlComments("left<!--one--><!--two-->right"), "left  right");
});

test("unclosed comments hide the remaining content", () => {
  assert.equal(removeHtmlComments("visible<!-- unclosed <script>"), "visible ");
});
