import { AppError } from "../../errors/AppError.js";
import type { SaveFileInput, StorageAdapter, StoredFileResult } from "./storage.types.js";

/**
 * S3-compatible object storage adapter contract for future production deployment.
 * Wire `@aws-sdk/client-s3` here when enabling `STORAGE_PROVIDER=s3`.
 */
export class S3StorageAdapter implements StorageAdapter {
  public readonly provider = "S3" as const;

  public async save(_input: SaveFileInput): Promise<StoredFileResult> {
    throw AppError.serviceUnavailable("S3 storage provider is not configured in this environment");
  }

  public async read(_storageKey: string): Promise<Buffer> {
    throw AppError.serviceUnavailable("S3 storage provider is not configured in this environment");
  }

  public async delete(_storageKey: string): Promise<void> {
    throw AppError.serviceUnavailable("S3 storage provider is not configured in this environment");
  }
}
