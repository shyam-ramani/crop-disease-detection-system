import { env } from "../../config/env.js";
import { LocalStorageAdapter } from "./local-storage.adapter.js";
import { S3StorageAdapter } from "./s3-storage.adapter.js";
import type { StorageAdapter } from "./storage.types.js";

let cachedAdapter: StorageAdapter | undefined;

export function getStorageAdapter(): StorageAdapter {
  if (!cachedAdapter) {
    cachedAdapter =
      env.STORAGE_PROVIDER === "s3"
        ? new S3StorageAdapter()
        : new LocalStorageAdapter(env.UPLOAD_DIR);
  }
  return cachedAdapter;
}

export type { SaveFileInput, StorageAdapter, StoredFileResult } from "./storage.types.js";
