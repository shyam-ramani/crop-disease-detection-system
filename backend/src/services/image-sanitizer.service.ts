import sharp, { type Metadata, type Sharp, type SharpOptions } from "sharp";
import { env } from "../config/env.js";
import type { AllowedImageMimeType } from "../constants/index.js";
import { AppError } from "../errors/AppError.js";
import { detectImageMimeType } from "../utils/image-validation.js";

/** The same limits as the AI service (app/utils/image_validation.py), so nothing is stored that it would refuse. */
const MAX_PIXELS = 50_000_000;
const MIN_SIDE = 32;
const MAX_ASPECT_RATIO = 20;
/** Encoding again can make a file larger than the upload. The AI service reads up to 10 MB, twice the upload limit. */
const MAX_OUTPUT_BYTES = env.MAX_UPLOAD_SIZE_BYTES * 2;
/** The best quality that fits. 95 with full colour resolution keeps the photo closest to the original. */
const QUALITIES = [95, 90, 85];

/**
 * Colour profiles are not applied: the AI models have always received the plain RGB numbers of the file.
 * "error" refuses cut and damaged files but accepts the small irregularities of real cameras.
 */
const DECODE: SharpOptions = { failOn: "error", ignoreIcc: true, limitInputPixels: MAX_PIXELS };

const FORMAT_TO_MIME: Partial<Record<string, AllowedImageMimeType>> = {
  jpeg: "image/jpeg",
  png: "image/png",
  webp: "image/webp",
};

// The errors of the image library are not passed on: they could speak of the content of the file.
const unreadable = () =>
  AppError.badRequest("Invalid or corrupted image file. Supported formats: JPEG, PNG, WebP");
const notPrepared = () =>
  new AppError("The photo could not be prepared safely and was not used. Please try again.");

function carriesMetadata(meta: Metadata): boolean {
  return Boolean(
    meta.exif ||
    meta.xmp ||
    meta.iptc ||
    meta.icc ||
    meta.tifftagPhotoshop ||
    meta.comments?.length ||
    (meta.orientation ?? 1) !== 1,
  );
}

async function readMetadata(
  buffer: Buffer,
): Promise<{ meta: Metadata; mimeType: AllowedImageMimeType }> {
  const mimeType = detectImageMimeType(buffer);
  if (!mimeType) {
    throw unreadable();
  }
  let meta: Metadata;
  try {
    // Without the pixel limit, to answer a photo that is too large with a clear message. Only the header is read.
    meta = await sharp(buffer, { ...DECODE, limitInputPixels: false }).metadata();
  } catch {
    throw unreadable();
  }
  if (FORMAT_TO_MIME[meta.format] !== mimeType) {
    throw unreadable();
  }
  return { meta, mimeType };
}

function assertDimensions({ width, height }: Metadata): void {
  if (width * height > MAX_PIXELS) {
    throw AppError.badRequest("Image resolution exceeds safe processing limits.");
  }
  if (Math.min(width, height) < MIN_SIDE) {
    throw AppError.badRequest(`Image is too small. Each side must be at least ${MIN_SIDE} pixels.`);
  }
  if (Math.max(width, height) > MAX_ASPECT_RATIO * Math.min(width, height)) {
    throw AppError.badRequest(
      `Image is too long and thin. The sides may differ by at most ${MAX_ASPECT_RATIO} times.`,
    );
  }
}

/** One encoder for each try. Pixels that were stored without loss stay exactly the same. */
function encoders(mimeType: AllowedImageMimeType, original: Buffer): ((image: Sharp) => Sharp)[] {
  if (mimeType === "image/png") {
    return [(image) => image.png()];
  }
  if (mimeType === "image/webp") {
    const lossy = QUALITIES.map(
      (quality) => (image: Sharp) => image.webp({ quality, smartSubsample: true, exact: true }),
    );
    return original.includes("VP8L") // the name of the data block without loss
      ? [(image) => image.webp({ lossless: true, exact: true })]
      : lossy;
  }
  return QUALITIES.map(
    (quality) => (image: Sharp) => image.jpeg({ quality, chromaSubsampling: "4:4:4" }),
  );
}

/** Reads the result again, completely: right format and size, whole, and nothing left but the picture. */
async function assertClean(output: Buffer, mimeType: AllowedImageMimeType, source: Metadata) {
  const { meta, mimeType: found } = await readMetadata(output);
  await sharp(output, DECODE).stats();
  if (
    found !== mimeType ||
    meta.width !== source.autoOrient.width ||
    meta.height !== source.autoOrient.height ||
    carriesMetadata(meta)
  ) {
    throw notPrepared();
  }
}

/**
 * Turns the photo upright and encodes it again without EXIF, GPS, XMP, IPTC, comments, colour profile
 * and further pictures in the same file. Throws if that is not possible; there is no way back to the original.
 */
export async function sanitizeImage(original: Buffer): Promise<Buffer> {
  const { meta, mimeType } = await readMetadata(original);
  assertDimensions(meta);

  for (const encode of encoders(mimeType, original)) {
    let buffer: Buffer;
    try {
      // sharp writes no metadata unless it is asked to.
      buffer = await encode(sharp(original, DECODE).autoOrient()).toBuffer();
    } catch {
      throw unreadable();
    }
    if (buffer.length > MAX_OUTPUT_BYTES) {
      continue;
    }
    try {
      await assertClean(buffer, mimeType, meta);
    } catch {
      throw notPrepared();
    }
    return buffer;
  }
  throw AppError.payloadTooLarge();
}

/**
 * For a photo read from storage. New ones are clean and pass unchanged. Photos stored before sanitization
 * existed are cleaned in memory; the stored file is not touched.
 */
export async function ensureSanitized(stored: Buffer): Promise<Buffer> {
  const { meta } = await readMetadata(stored);
  return carriesMetadata(meta) ? sanitizeImage(stored) : stored;
}
