const CROPS_WITH_MODEL = ["cotton", "groundnut", "tomato"];

/**
 * The crop name for the model after another field was chosen. The field wins over a name from an earlier choice:
 * the name decides which model runs, and no model notices the wrong crop.
 */
export function cropNameAfterChoice(crop, currentName) {
  const recorded = (crop?.cropName || crop?.name || "").trim().toLowerCase();
  return CROPS_WITH_MODEL.includes(recorded) ? recorded : currentName;
}
