import assert from "node:assert/strict";
import { it } from "node:test";
import { cropNameAfterChoice } from "../src/services/cropChoice.js";

it("a new field replaces the crop name of the earlier one", () => {
  assert.equal(cropNameAfterChoice({ cropName: "Groundnut" }, "cotton"), "groundnut");
  assert.equal(cropNameAfterChoice({ cropName: " Cotton " }, ""), "cotton");
});

it("a field with a model replaces the crop name, including experimental tomato", () => {
  assert.equal(cropNameAfterChoice({ cropName: "Tomato" }, "cotton"), "tomato");
});

it("a field without a model keeps the name, and the backend decides", () => {
  assert.equal(cropNameAfterChoice({ cropName: "Wheat" }, "cotton"), "cotton");
  assert.equal(cropNameAfterChoice(undefined, "cotton"), "cotton");
});
