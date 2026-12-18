import type { StorageProvider } from "@prisma/client";

export interface SaveFileInput {
  storageKey: string;
  buffer: Buffer;
  mimeType: string;
}

export interface StoredFileResult {
  provider: StorageProvider;
  storageKey: string;
}

export interface StorageAdapter {
  readonly provider: StorageProvider;
  save(input: SaveFileInput): Promise<StoredFileResult>;
  read(storageKey: string): Promise<Buffer>;
  delete(storageKey: string): Promise<void>;
}
