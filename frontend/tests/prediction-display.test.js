import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { describePrediction } from "../src/services/predictionDisplay.js";

const stored = (raw = {}, fields = {}) => ({
  predictedDisease: "Cotton - Bacterial Blight",
  isHealthy: false,
  confidence: 0.91,
  inferenceSource: "FASTAPI",
  rawResponse: {
    prediction_status: "ACCEPTED",
    low_confidence: false,
    crop_identity_checked: false,
    top_3: [{ class: "bacterial_blight", confidence: 0.91 }],
    ...raw,
  },
  ...fields,
});

describe("describePrediction", () => {
  it("shows an accepted result as possible, with the note about the crop", () => {
    const view = describePrediction(stored());
    assert.equal(view.held, false);
    assert.equal(view.title, "Possible: Cotton - Bacterial Blight");
    assert.equal(view.confidencePercent, 91);
    assert.match(view.cropNote, /did not check/);
  });

  for (const status of ["LOW_CONFIDENCE", "AMBIGUOUS", "REVIEW_REQUIRED", "UNKNOWN", "REJECTED", "ERROR", "accepted", "NEW", null, undefined]) {
    it(`holds back for status ${status}, even if a name is present`, () => {
      const text = JSON.stringify(describePrediction(stored({ prediction_status: status })));
      assert.match(text, /"held":true/);
      assert.doesNotMatch(text, /blight|healthy|disease|91/i);
    });
  }

  it("holds back an uncertain 'healthy', a contradiction and an empty result", () => {
    assert.ok(describePrediction(stored({ prediction_status: "LOW_CONFIDENCE" }, { isHealthy: true })).held);
    assert.ok(describePrediction(stored({ low_confidence: true })).held);
    assert.ok(describePrediction(stored({ low_confidence: undefined })).held);
    assert.ok(describePrediction(stored({}, { predictedDisease: null })).held);
    assert.ok(describePrediction(null).held);
  });

  it("tells the states apart", () => {
    const badge = (status) => describePrediction(stored({ prediction_status: status })).badge;
    assert.equal(badge("LOW_CONFIDENCE"), "Uncertain");
    assert.equal(badge("AMBIGUOUS"), "Uncertain");
    assert.equal(badge("REVIEW_REQUIRED"), "Needs expert review");
    assert.equal(badge("UNKNOWN"), "Not recognised");
    for (const status of [null, undefined, "NEW"]) assert.equal(badge(status), "Result held back");
  });

  it("shows no result of a row that failed or is not finished, even if a name is stored", () => {
    for (const [status, badge] of [["FAILED", "Failed"], ["PENDING", "In progress"]]) {
      const view = describePrediction(stored({}, { status }));
      assert.equal(view.held, true);
      assert.equal(view.badge, badge);
      assert.doesNotMatch(JSON.stringify(view), /blight|disease|91/i);
    }
  });

  it("uses the text of the AI service if there is one", () => {
    const view = describePrediction(stored({ prediction_status: "REVIEW_REQUIRED", advisory_message: "The photo is too dark." }));
    assert.equal(view.message, "The photo is too dark.");
  });

  it("marks made-up results", () => {
    assert.match(describePrediction(stored({ prediction_status: undefined }, { inferenceSource: "MOCK" })).title, /^TEST DATA/);
  });
});
