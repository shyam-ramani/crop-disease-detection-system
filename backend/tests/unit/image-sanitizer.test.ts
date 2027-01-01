import sharp, { type JpegOptions, type Sharp } from "sharp";
import { afterEach, describe, expect, it, vi } from "vitest";
import { env } from "../../src/config/env.js";
import { ensureSanitized, sanitizeImage } from "../../src/services/image-sanitizer.service.js";
import {
  FORMATS,
  partsOf,
  photoWithMetadata,
  plainPng,
  scene,
  secretsIn,
} from "../helpers/images.js";

const pixels = (file: Buffer | Sharp) =>
  (Buffer.isBuffer(file) ? sharp(file, { ignoreIcc: true }) : file).raw().toBuffer();

/** The largest difference of one colour value, over all pixels. */
function largestDifference(a: Buffer, b: Buffer): number {
  expect(a.length).toBe(b.length);
  return a.reduce((most, value, i) => Math.max(most, Math.abs(value - b[i]!)), 0);
}

function meanDifference(a: Buffer, b: Buffer): number {
  expect(a.length).toBe(b.length);
  return a.reduce((sum, value, i) => sum + Math.abs(value - b[i]!), 0) / a.length;
}

const ALLOWED_PARTS = {
  // e0 is the plain JFIF header, the others are tables that belong to the picture itself
  jpeg: ["e0", "db", "c0", "c2", "c4", "dd"],
  png: ["IHDR", "pHYs", "IDAT", "IEND"],
  webp: ["VP8 ", "VP8L", "VP8X", "ALPH"],
};

afterEach(() => vi.restoreAllMocks());

describe.each(FORMATS)("Cleaning a %s photo", (format) => {
  it("removes GPS, camera, owner, time, XMP and comments, and leaves only picture data", async () => {
    const photo = await photoWithMetadata(format);
    const before = await sharp(photo).metadata();
    expect(before.exif && before.xmp).toBeTruthy();
    expect(secretsIn(photo).length).toBeGreaterThanOrEqual(7); // the test photo really holds them

    const clean = await sanitizeImage(photo);
    const after = await sharp(clean).metadata();
    expect(after.format).toBe(format);
    for (const kind of ["exif", "xmp", "iptc", "icc", "comments", "orientation"] as const) {
      expect(after[kind], kind).toBeUndefined();
    }
    expect(secretsIn(clean)).toEqual([]);
    expect(partsOf(clean, format).filter((p) => !ALLOWED_PARTS[format].includes(p))).toEqual([]);
  });

  it.each([1, 2, 3, 4, 5, 6, 7, 8])(
    "turns a photo with orientation %i upright",
    async (orientation) => {
      const photo = await photoWithMetadata(format, { orientation });
      const clean = await sanitizeImage(photo);
      const { width, height } = await sharp(clean).metadata();
      expect([width, height]).toEqual(orientation >= 5 ? [160, 240] : [240, 160]);
      // What a viewer that follows the orientation showed before is what every viewer shows now.
      const shown = await sharp(photo).autoOrient().raw().toBuffer();
      expect(meanDifference(await pixels(clean), shown)).toBeLessThan(1.5);
    },
  );

  it("gives the same bytes again when a clean photo is used", async () => {
    const clean = await sanitizeImage(await photoWithMetadata(format));
    expect(await ensureSanitized(clean)).toBe(clean);
  });

  it("refuses a cut photo", async () => {
    const photo = await photoWithMetadata(format);
    await expect(sanitizeImage(photo.subarray(0, photo.length >> 1))).rejects.toMatchObject({
      statusCode: 400,
    });
  });
});

describe("Colours", () => {
  it("keeps every pixel of photos that were stored without loss", async () => {
    const image = await pixels(scene());
    const png = await scene().png().toBuffer();
    const webp = await scene().webp({ lossless: true }).toBuffer();
    expect(largestDifference(await pixels(await sanitizeImage(png)), image)).toBe(0);
    expect(largestDifference(await pixels(await sanitizeImage(webp)), image)).toBe(0);
  });

  it("keeps transparency and the colours below it", async () => {
    const rgba = Buffer.alloc(40 * 40 * 4, Buffer.from([200, 100, 50, 0, 10, 20, 30, 255]));
    const source = () => sharp(rgba, { raw: { width: 40, height: 40, channels: 4 } });
    for (const file of [
      await source().png().toBuffer(),
      await source().webp({ lossless: true, exact: true }).toBuffer(),
    ]) {
      expect((await pixels(await sanitizeImage(file))).equals(rgba)).toBe(true);
    }
  });

  it("removes a colour profile without changing the numbers that the AI models have always received", async () => {
    const plain = await scene().png().toBuffer();
    const profiled = await scene().withIccProfile("p3").png().toBuffer();
    expect((await sharp(profiled).metadata()).icc).toBeDefined();
    const clean = await sanitizeImage(profiled);
    expect((await sharp(clean).metadata()).icc).toBeUndefined();
    expect((await pixels(clean)).equals(await pixels(profiled))).toBe(true);
    expect((await pixels(await sanitizeImage(plain))).equals(await pixels(plain))).toBe(true);
  });

  it("gives an RGB photo for a grey or a CMYK one", async () => {
    for (const file of [
      await scene().greyscale().jpeg().toBuffer(),
      await scene().toColourspace("cmyk").jpeg().toBuffer(),
    ]) {
      const meta = await sharp(await sanitizeImage(file)).metadata();
      expect([meta.space, meta.channels, meta.width, meta.height]).toEqual(["srgb", 3, 240, 160]);
    }
  });
});

describe("Files that are refused", () => {
  it.each([
    ["text", Buffer.from("this is not a photo at all")],
    ["only the first bytes of a PNG", Buffer.from("89504e470d0a1a0a0000000d49484452", "hex")],
    ["a JPEG start and zeros", Buffer.concat([Buffer.from("ffd8ff", "hex"), Buffer.alloc(400)])],
    ["an empty WebP", Buffer.from("RIFF1234WEBP", "latin1")],
    [
      "a drawing with a script",
      Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="99" height="99"/>'),
    ],
  ])("%s", async (_name, file) => {
    await expect(sanitizeImage(file)).rejects.toMatchObject({
      statusCode: 400,
      message: "Invalid or corrupted image file. Supported formats: JPEG, PNG, WebP",
    });
  });

  it("a real picture of another format", async () => {
    await expect(sanitizeImage(await scene().gif().toBuffer())).rejects.toMatchObject({
      statusCode: 400,
    });
    await expect(sanitizeImage(await scene().tiff().toBuffer())).rejects.toMatchObject({
      statusCode: 400,
    });
  });

  it.each([
    ["too many pixels, although the file is small", 10_000, 5_001, /exceeds safe processing/],
    ["too small", 31, 200, /too small/],
    ["too thin", 32, 641, /long and thin/],
  ])("%s", async (_name, width, height, message) => {
    const file = await sharp({
      create: { width, height, channels: 3, background: "green" },
      limitInputPixels: false,
    })
      .png()
      .toBuffer();
    expect(file.length).toBeLessThan(env.MAX_UPLOAD_SIZE_BYTES);
    await expect(sanitizeImage(file)).rejects.toThrowError(message);
  });

  it("a stored file that cannot be read, before it reaches the AI service", async () => {
    await expect(ensureSanitized(Buffer.from("damaged on the disk"))).rejects.toMatchObject({
      statusCode: 400,
    });
  });
});

describe("The result is checked before it is used", () => {
  it("refuses with 500 if metadata were still in the result", async () => {
    const photo = await photoWithMetadata("jpeg");
    const encode = sharp.prototype.jpeg;
    vi.spyOn(sharp.prototype, "jpeg").mockImplementation(function (this: Sharp, options) {
      return encode.call(this.keepExif(), options);
    });
    await expect(sanitizeImage(photo)).rejects.toMatchObject({ statusCode: 500 });
  });

  it("refuses if the photo were not turned", async () => {
    const photo = await photoWithMetadata("png");
    vi.spyOn(sharp.prototype, "autoOrient").mockReturnThis();
    await expect(sanitizeImage(photo)).rejects.toMatchObject({ statusCode: 500 });
  });

  it("lowers the quality before it refuses a photo for its size", async () => {
    const noise = await sharp({
      create: {
        width: 4200,
        height: 3200,
        channels: 3,
        background: "black",
        noise: { type: "gaussian", mean: 128, sigma: 70 },
      },
    })
      .jpeg({ quality: 50 })
      .toBuffer();
    expect(noise.length).toBeLessThan(env.MAX_UPLOAD_SIZE_BYTES);
    const encode = vi.spyOn(sharp.prototype, "jpeg");
    const clean = await sanitizeImage(noise);
    expect(clean.length).toBeLessThanOrEqual(2 * env.MAX_UPLOAD_SIZE_BYTES);
    const tried = encode.mock.calls.map(([options]) => (options as JpegOptions).quality);
    expect(tried).toEqual([95, 90]);
  }, 30_000);

  it("leaves a plain photo as it is", async () => {
    const photo = await plainPng();
    expect((await sanitizeImage(photo)).equals(photo)).toBe(true);
  });
});
