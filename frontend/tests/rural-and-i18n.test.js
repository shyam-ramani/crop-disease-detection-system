import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { translateKey } from "../src/i18n/translations.js";
import {
  clearAllFarmerCache,
  readCachedEntry,
  writeReadOnlyCache,
} from "../src/utils/rural-cache.js";

function createMockStorage() {
  const map = new Map();
  return {
    get length() {
      return map.size;
    },
    key(i) {
      return Array.from(map.keys())[i] ?? null;
    },
    getItem(k) {
      return map.has(k) ? map.get(k) : null;
    },
    setItem(k, v) {
      map.set(k, v);
    },
    removeItem(k) {
      map.delete(k);
    },
  };
}

describe("Phase 11 rural connectivity cache and EN/HI/GU localization", () => {
  it("translates navigation and alerts strings in EN, HI, and GU with English fallback", () => {
    assert.equal(translateKey("en", "nav.alerts"), "Alerts & Risk");
    assert.equal(translateKey("hi", "nav.alerts"), "अलर्ट और जोखिम");
    assert.equal(translateKey("gu", "nav.alerts"), "ચેતવણીઓ અને જોખમ");
    assert.equal(translateKey("fr", "nav.alerts"), "Alerts & Risk");
  });

  it("isolates read-only farm cache by userId and clears all farmer entries on logout", () => {
    const mockStorage = createMockStorage();
    mockStorage.setItem("unrelated_setting", "keep-me");

    writeReadOnlyCache("farmer-a", "farms", [{ id: "f1", name: "Plot A" }], mockStorage);
    assert.equal(readCachedEntry("farmer-b", "farms", mockStorage), null);

    const entry = readCachedEntry("farmer-a", "farms", mockStorage);
    assert.equal(entry?.data?.[0]?.name, "Plot A");
    assert.ok(entry?.cachedAt);

    clearAllFarmerCache(mockStorage);
    assert.equal(readCachedEntry("farmer-a", "farms", mockStorage), null);
    assert.equal(mockStorage.getItem("unrelated_setting"), "keep-me");
  });
});
