import sharp, { type Sharp } from "sharp";

export type PhotoFormat = "jpeg" | "png" | "webp";
export const FORMATS: PhotoFormat[] = ["jpeg", "png", "webp"];

/** Invented values. None of them may be found in a cleaned file or in the log. */
export const SECRETS = {
  make: "SecretMake",
  model: "SecretModel 9",
  owner: "Ramesh Secretname",
  serial: "SN-SECRET-77",
  time: "2026:08:15 06:07:08",
  gpsDate: "2026:08:14",
  xmp: "SecretXmp",
  comment: "SecretComment",
};

/** Small and without metadata, written by the same encoder as the sanitizer: cleaning gives the same bytes. */
export function plainPng(): Promise<Buffer> {
  return sharp({ create: { width: 48, height: 40, channels: 3, background: "#287828" } })
    .png()
    .toBuffer();
}

/** Four different corners and a smooth course of colours, so that turning, cutting or recolouring is noticed. */
export function scene(width = 240, height = 160): Sharp {
  const data = Buffer.alloc(width * height * 3);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const at = (y * width + x) * 3;
      const [left, top] = [x < width / 2, y < height / 2];
      data[at] = (left ? 200 : 40) + Math.round((20 * y) / height);
      data[at + 1] = (top ? 180 : 60) + Math.round((20 * x) / width);
      data[at + 2] = left === top ? 30 : 150;
    }
  }
  return sharp(data, { raw: { width, height, channels: 3 } });
}

function withExif(image: Sharp, orientation: number): Sharp {
  return image
    .withExif({
      IFD0: {
        Make: SECRETS.make,
        Model: SECRETS.model,
        Artist: SECRETS.owner,
        Copyright: SECRETS.owner,
      },
      IFD2: { DateTimeOriginal: SECRETS.time, BodySerialNumber: SECRETS.serial },
      IFD3: {
        GPSLatitudeRef: "N",
        GPSLatitude: "23/1 17/1 48913/1000",
        GPSLongitudeRef: "E",
        GPSLongitude: "72/1 41/1 5571/1000",
        GPSDateStamp: SECRETS.gpsDate,
      },
    })
    .withMetadata({ orientation })
    .withXmp(
      `<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">` +
        `<rdf:Description xmlns:dc="http://purl.org/dc/elements/1.1/" dc:creator="${SECRETS.xmp}"/></rdf:RDF></x:xmpmeta>`,
    );
}

function pngChunk(type: string, data: Buffer): Buffer {
  const body = Buffer.concat([Buffer.from(type, "latin1"), data]);
  let crc = 0xffffffff;
  for (const byte of body) {
    crc ^= byte;
    for (let i = 0; i < 8; i++) {
      crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
    }
  }
  const [length, check] = [Buffer.alloc(4), Buffer.alloc(4)];
  length.writeUInt32BE(data.length);
  check.writeUInt32BE(~crc >>> 0);
  return Buffer.concat([length, body, check]);
}

function jpegSegment(marker: number, data: Buffer): Buffer {
  const head = Buffer.from([0xff, marker, 0, 0]);
  head.writeUInt16BE(data.length + 2, 2);
  return Buffer.concat([head, data]);
}

/** A photo as a phone would save it: metadata of every kind, and data behind the end of the picture. */
export async function photoWithMetadata(
  format: PhotoFormat,
  { orientation = 6, image = scene() }: { orientation?: number; image?: Sharp } = {},
): Promise<Buffer> {
  const file = await withExif(image, orientation)
    .toFormat(format, format === "png" ? {} : { quality: 95 })
    .toBuffer();
  if (format === "jpeg") {
    const extra = [
      jpegSegment(0xfe, Buffer.from(SECRETS.comment)),
      jpegSegment(0xed, Buffer.from(`Photoshop 3.0\0${SECRETS.comment}`)),
    ];
    return Buffer.concat([
      file.subarray(0, 2),
      ...extra,
      file.subarray(2),
      Buffer.from(SECRETS.comment),
    ]);
  }
  if (format === "png") {
    const afterHeader = 8 + 25;
    const text = pngChunk("tEXt", Buffer.from(`Author\0${SECRETS.comment}`, "latin1"));
    return Buffer.concat([file.subarray(0, afterHeader), text, file.subarray(afterHeader)]);
  }
  return file;
}

/** Every part of the file by name, so a test can say what is allowed instead of what is not. */
export function partsOf(file: Buffer, format: PhotoFormat): string[] {
  const parts: string[] = [];
  if (format === "jpeg") {
    let at = 2;
    while (file[at + 1] !== 0xda) {
      parts.push(file[at + 1]!.toString(16));
      at += 2 + file.readUInt16BE(at + 2);
    }
    const end = file.indexOf(Buffer.from([0xff, 0xd9]), at);
    return end + 2 === file.length ? parts : [...parts, "data after the end"];
  }
  let at = format === "png" ? 8 : 12;
  while (at < file.length) {
    const length = format === "png" ? file.readUInt32BE(at) : file.readUInt32LE(at + 4);
    parts.push(
      file.toString("latin1", format === "png" ? at + 4 : at, format === "png" ? at + 8 : at + 4),
    );
    at += format === "png" ? length + 12 : 8 + length + (length % 2);
  }
  return parts;
}

export function secretsIn(content: Buffer | string): string[] {
  const buffer = Buffer.from(content);
  return Object.values(SECRETS).filter((value) => buffer.includes(value));
}
