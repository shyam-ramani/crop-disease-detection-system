import assert from "node:assert/strict";
import { afterEach, describe, it } from "node:test";
import { setAccessToken } from "../src/services/api.js";
import {
  buildFieldEvidencePayload,
  intelligenceService,
} from "../src/services/intelligence.service.js";

const originalFetch = globalThis.fetch;

afterEach(() => {
  globalThis.fetch = originalFetch;
  setAccessToken(null);
});

describe("frontend intelligence service & field evidence builder", () => {
  it("omits fieldEvidence when no scouting observations are supplied", () => {
    assert.equal(buildFieldEvidencePayload({}), undefined);
    assert.equal(
      buildFieldEvidencePayload({
        estimatedAffectedLeafPercent: "",
        fieldSpread: "",
        symptomProgression: "",
        systemicSymptomsObserved: false,
      }),
      undefined,
    );
  });

  it("constructs normalized fieldEvidence payload from scouting inputs", () => {
    const payload = buildFieldEvidencePayload({
      estimatedAffectedLeafPercent: "35",
      fieldSpread: "PATCHY_AREA",
      symptomProgression: "MODERATE",
      systemicSymptomsObserved: true,
    });

    assert.deepEqual(payload, {
      estimatedAffectedLeafPercent: 35,
      fieldSpread: "PATCHY_AREA",
      symptomProgression: "MODERATE",
      systemicSymptomsObserved: true,
    });
  });

  it("calls /intelligence/diseases and /intelligence/diseases/:crop/:key with encoded params", async () => {
    setAccessToken("tok-1");
    const urls = [];

    globalThis.fetch = async (url) => {
      urls.push(url);
      return new Response(
        JSON.stringify({
          success: true,
          message: "OK",
          data: { crop: "cotton", diseaseKey: "bacterial_blight" },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    };

    await intelligenceService.listDiseases({ crop: "cotton", verifiedOnly: true });
    await intelligenceService.getDisease("cotton", "bacterial_blight", "India");

    assert.equal(urls[0], "/api/v1/intelligence/diseases?crop=cotton&verifiedOnly=true");
    assert.equal(
      urls[1],
      "/api/v1/intelligence/diseases/cotton/bacterial_blight?region=India",
    );
  });
});
