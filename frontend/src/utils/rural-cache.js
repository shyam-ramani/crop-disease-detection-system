const CACHE_PREFIX = "sch_rural_cache_v1:";

/**
 * Stores read-only farmer metadata (farms/crops) keyed strictly by userId.
 * Never caches credentials, tokens, or live sensor readings.
 */
export function writeReadOnlyCache(userId, bucketKey, data, storage = globalThis.localStorage) {
  if (!userId || !storage) return;
  try {
    const key = `${CACHE_PREFIX}${userId}:${bucketKey}`;
    storage.setItem(
      key,
      JSON.stringify({
        cachedAt: new Date().toISOString(),
        data,
      }),
    );
  } catch {
    // Quota or private mode: fail silently
  }
}

export function readCachedEntry(userId, bucketKey, storage = globalThis.localStorage) {
  if (!userId || !storage) return null;
  try {
    const raw = storage.getItem(`${CACHE_PREFIX}${userId}:${bucketKey}`);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? parsed : null;
  } catch {
    return null;
  }
}

/**
 * Clears all cached farmer records on logout so shared devices leak nothing across accounts.
 */
export function clearAllFarmerCache(storage = globalThis.localStorage) {
  if (!storage) return;
  try {
    const keysToRemove = [];
    for (let i = 0; i < storage.length; i += 1) {
      const k = storage.key(i);
      if (k && k.startsWith(CACHE_PREFIX)) {
        keysToRemove.push(k);
      }
    }
    for (const k of keysToRemove) {
      storage.removeItem(k);
    }
  } catch {
    // Ignore storage restriction
  }
}

/**
 * Downscales large mobile leaf photos in-browser to conserve rural mobile data.
 * Falls back transparently to the original File when Canvas APIs are unavailable.
 */
export async function compressImageForLowBandwidth(file, { maxDimension = 1280, quality = 0.78 } = {}) {
  if (
    !file ||
    typeof document === "undefined" ||
    typeof createImageBitmap !== "function" ||
    file.size < 220 * 1024
  ) {
    return file;
  }

  try {
    const bitmap = await createImageBitmap(file);
    const scale = Math.min(1, maxDimension / Math.max(bitmap.width, bitmap.height));
    if (scale >= 1 && file.type === "image/jpeg") {
      bitmap.close();
      return file;
    }

    const targetW = Math.max(32, Math.round(bitmap.width * scale));
    const targetH = Math.max(32, Math.round(bitmap.height * scale));
    const canvas = document.createElement("canvas");
    canvas.width = targetW;
    canvas.height = targetH;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      bitmap.close();
      return file;
    }

    ctx.drawImage(bitmap, 0, 0, targetW, targetH);
    bitmap.close();

    const compressedBlob = await new Promise((resolve) =>
      canvas.toBlob(resolve, "image/jpeg", quality),
    );
    if (!compressedBlob || compressedBlob.size >= file.size) {
      return file;
    }

    const nextName = file.name.replace(/\.\w+$/, "") + ".jpg";
    return new File([compressedBlob], nextName, { type: "image/jpeg" });
  } catch {
    return file;
  }
}
