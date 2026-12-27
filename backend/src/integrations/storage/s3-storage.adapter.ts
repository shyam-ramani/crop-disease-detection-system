import { createHash, createHmac } from "node:crypto";
import { env } from "../../config/env.js";
import { AppError } from "../../errors/AppError.js";
import { ERROR_CODES } from "../../errors/error-codes.js";
import type { SaveFileInput, StorageAdapter, StoredFileResult } from "./storage.types.js";

export interface S3StorageConfig {
  endpoint?: string;
  region: string;
  bucket?: string;
  accessKeyId?: string;
  secretAccessKey?: string;
  forcePathStyle: boolean;
  signedUrlTtlSeconds: number;
}

interface ResolvedS3Config {
  endpoint: string;
  region: string;
  bucket: string;
  accessKeyId: string;
  secretAccessKey: string;
  forcePathStyle: boolean;
  signedUrlTtlSeconds: number;
}

const EMPTY_PAYLOAD_SHA256 = createHash("sha256").update("").digest("hex");

function sha256Hex(value: Buffer | string): string {
  return createHash("sha256").update(value).digest("hex");
}

function hmacSha256(key: Buffer | string, value: string): Buffer {
  return createHmac("sha256", key).update(value).digest();
}

function encodeS3PathSegment(segment: string): string {
  return encodeURIComponent(segment).replace(
    /[!'()*]/g,
    (char) => `%${char.charCodeAt(0).toString(16).toUpperCase()}`,
  );
}

function encodeS3ObjectKey(storageKey: string): string {
  const normalized = storageKey.replace(/^\/+/, "");
  if (!normalized || normalized.includes("..")) {
    throw AppError.badRequest("Invalid storage key");
  }
  return normalized.split("/").map(encodeS3PathSegment).join("/");
}

function storageUpstreamError(message: string): AppError {
  return new AppError(message, {
    statusCode: 502,
    code: ERROR_CODES.EXTERNAL_SERVICE_ERROR,
  });
}

function formatAmzDates(date: Date): { amzDate: string; shortDate: string } {
  const iso = date.toISOString().replace(/[:-]|\.\d{3}/g, "");
  return {
    amzDate: iso,
    shortDate: iso.slice(0, 8),
  };
}

function getSigningKey(secretAccessKey: string, shortDate: string, region: string): Buffer {
  const kDate = hmacSha256(`AWS4${secretAccessKey}`, shortDate);
  const kRegion = hmacSha256(kDate, region);
  const kService = hmacSha256(kRegion, "s3");
  return hmacSha256(kService, "aws4_request");
}

/**
 * Dependency-free AWS Signature Version 4 S3-compatible private object storage adapter.
 * Supports AWS S3, MinIO, Cloudflare R2, and DigitalOcean Spaces over HTTPS/HTTP.
 */
export class S3StorageAdapter implements StorageAdapter {
  public readonly provider = "S3" as const;
  private readonly config: S3StorageConfig;

  public constructor(config?: Partial<S3StorageConfig>) {
    this.config = {
      endpoint: config?.endpoint ?? env.S3_ENDPOINT,
      region: config?.region ?? env.S3_REGION,
      bucket: config?.bucket ?? env.S3_BUCKET,
      accessKeyId: config?.accessKeyId ?? env.S3_ACCESS_KEY_ID,
      secretAccessKey: config?.secretAccessKey ?? env.S3_SECRET_ACCESS_KEY,
      forcePathStyle: config?.forcePathStyle ?? env.S3_FORCE_PATH_STYLE,
      signedUrlTtlSeconds: config?.signedUrlTtlSeconds ?? env.S3_SIGNED_URL_TTL_SECONDS,
    };
  }

  public isConfigured(): boolean {
    return Boolean(
      this.config.endpoint &&
      this.config.bucket &&
      this.config.accessKeyId &&
      this.config.secretAccessKey,
    );
  }

  private requireConfigured(): ResolvedS3Config {
    if (
      !this.config.endpoint ||
      !this.config.bucket ||
      !this.config.accessKeyId ||
      !this.config.secretAccessKey
    ) {
      throw AppError.serviceUnavailable(
        "S3 storage provider is not configured in this environment",
      );
    }

    return {
      endpoint: this.config.endpoint.replace(/\/+$/, ""),
      region: this.config.region,
      bucket: this.config.bucket,
      accessKeyId: this.config.accessKeyId,
      secretAccessKey: this.config.secretAccessKey,
      forcePathStyle: this.config.forcePathStyle,
      signedUrlTtlSeconds: this.config.signedUrlTtlSeconds,
    };
  }

  private buildObjectUrl(cfg: ResolvedS3Config, storageKey: string): URL {
    const encodedKey = encodeS3ObjectKey(storageKey);
    const baseUrl = new URL(cfg.endpoint);
    const basePath = baseUrl.pathname.replace(/\/+$/, "");

    if (cfg.forcePathStyle) {
      baseUrl.pathname = `${basePath}/${encodeS3PathSegment(cfg.bucket)}/${encodedKey}`;
      return baseUrl;
    }

    baseUrl.hostname = `${cfg.bucket}.${baseUrl.hostname}`;
    baseUrl.pathname = `${basePath}/${encodedKey}`;
    return baseUrl;
  }

  private signHeaders(
    cfg: ResolvedS3Config,
    method: "GET" | "PUT" | "DELETE",
    url: URL,
    payloadHash: string,
    extraHeaders: Record<string, string> = {},
    now = new Date(),
  ): Record<string, string> {
    const { amzDate, shortDate } = formatAmzDates(now);

    const headersToSign: Record<string, string> = {
      host: url.host,
      "x-amz-content-sha256": payloadHash,
      "x-amz-date": amzDate,
      ...Object.fromEntries(
        Object.entries(extraHeaders).map(([k, v]) => [k.toLowerCase(), v.trim()]),
      ),
    };

    const sortedHeaderNames = Object.keys(headersToSign).sort();
    const canonicalHeaders = sortedHeaderNames
      .map((name) => `${name}:${headersToSign[name]}\n`)
      .join("");
    const signedHeaders = sortedHeaderNames.join(";");

    const canonicalRequest = [
      method,
      url.pathname,
      url.searchParams.toString(),
      canonicalHeaders,
      signedHeaders,
      payloadHash,
    ].join("\n");

    const credentialScope = `${shortDate}/${cfg.region}/s3/aws4_request`;
    const stringToSign = [
      "AWS4-HMAC-SHA256",
      amzDate,
      credentialScope,
      sha256Hex(canonicalRequest),
    ].join("\n");

    const signingKey = getSigningKey(cfg.secretAccessKey, shortDate, cfg.region);
    const signature = createHmac("sha256", signingKey).update(stringToSign).digest("hex");

    return {
      ...headersToSign,
      authorization: `AWS4-HMAC-SHA256 Credential=${cfg.accessKeyId}/${credentialScope}, SignedHeaders=${signedHeaders}, Signature=${signature}`,
    };
  }

  public async save(input: SaveFileInput): Promise<StoredFileResult> {
    const cfg = this.requireConfigured();
    const url = this.buildObjectUrl(cfg, input.storageKey);
    const payloadHash = sha256Hex(input.buffer);
    const headers = this.signHeaders(cfg, "PUT", url, payloadHash, {
      "content-type": input.mimeType,
      "content-length": String(input.buffer.byteLength),
    });

    let response: Response;
    try {
      response = await fetch(url, {
        method: "PUT",
        headers,
        body: new Uint8Array(input.buffer),
      });
    } catch {
      throw storageUpstreamError("Unable to upload image to private object storage");
    }

    if (!response.ok) {
      throw storageUpstreamError(`Object storage upload failed with status ${response.status}`);
    }

    return {
      provider: this.provider,
      storageKey: input.storageKey,
    };
  }

  public async read(storageKey: string): Promise<Buffer> {
    const cfg = this.requireConfigured();
    const url = this.buildObjectUrl(cfg, storageKey);
    const headers = this.signHeaders(cfg, "GET", url, EMPTY_PAYLOAD_SHA256);

    let response: Response;
    try {
      response = await fetch(url, { method: "GET", headers });
    } catch {
      throw storageUpstreamError("Unable to read image from private object storage");
    }

    if (response.status === 404) {
      throw AppError.notFound("Stored image file could not be found");
    }
    if (!response.ok) {
      throw storageUpstreamError(`Object storage read failed with status ${response.status}`);
    }

    const arrayBuffer = await response.arrayBuffer();
    return Buffer.from(arrayBuffer);
  }

  public async delete(storageKey: string): Promise<void> {
    const cfg = this.requireConfigured();
    const url = this.buildObjectUrl(cfg, storageKey);
    const headers = this.signHeaders(cfg, "DELETE", url, EMPTY_PAYLOAD_SHA256);

    let response: Response;
    try {
      response = await fetch(url, { method: "DELETE", headers });
    } catch {
      throw storageUpstreamError("Unable to delete image from private object storage");
    }

    if (!response.ok && response.status !== 404) {
      throw storageUpstreamError(`Object storage delete failed with status ${response.status}`);
    }
  }

  /**
   * Generates a time-limited AWS SigV4 pre-signed GET URL for controlled private object access.
   */
  public getSignedDownloadUrl(
    storageKey: string,
    expiresInSeconds?: number,
    now = new Date(),
  ): string {
    const cfg = this.requireConfigured();
    const ttl = Math.max(30, Math.min(3600, expiresInSeconds ?? cfg.signedUrlTtlSeconds));
    const url = this.buildObjectUrl(cfg, storageKey);
    const { amzDate, shortDate } = formatAmzDates(now);
    const credentialScope = `${shortDate}/${cfg.region}/s3/aws4_request`;

    const queryPairs: Array<[string, string]> = [
      ["X-Amz-Algorithm", "AWS4-HMAC-SHA256"],
      ["X-Amz-Credential", `${cfg.accessKeyId}/${credentialScope}`],
      ["X-Amz-Date", amzDate],
      ["X-Amz-Expires", String(ttl)],
      ["X-Amz-SignedHeaders", "host"],
    ];
    queryPairs.sort((a, b) => a[0].localeCompare(b[0]));

    const canonicalQuery = queryPairs
      .map(([k, v]) => `${encodeS3PathSegment(k)}=${encodeS3PathSegment(v)}`)
      .join("&");

    const canonicalRequest = [
      "GET",
      url.pathname,
      canonicalQuery,
      `host:${url.host}\n`,
      "host",
      "UNSIGNED-PAYLOAD",
    ].join("\n");

    const stringToSign = [
      "AWS4-HMAC-SHA256",
      amzDate,
      credentialScope,
      sha256Hex(canonicalRequest),
    ].join("\n");

    const signingKey = getSigningKey(cfg.secretAccessKey, shortDate, cfg.region);
    const signature = createHmac("sha256", signingKey).update(stringToSign).digest("hex");

    return `${url.origin}${url.pathname}?${canonicalQuery}&X-Amz-Signature=${signature}`;
  }
}
