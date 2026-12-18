import { mkdir, readFile, unlink, writeFile } from "node:fs/promises";
import path from "node:path";
import { AppError } from "../../errors/AppError.js";
import type { SaveFileInput, StorageAdapter, StoredFileResult } from "./storage.types.js";

export class LocalStorageAdapter implements StorageAdapter {
  public readonly provider = "LOCAL" as const;
  private readonly baseDir: string;

  constructor(uploadDir: string) {
    this.baseDir = path.resolve(uploadDir);
  }

  private resolveSafePath(storageKey: string): string {
    const normalizedKey = storageKey.replace(/^\/+/, "");
    const resolvedPath = path.resolve(this.baseDir, normalizedKey);
    const relative = path.relative(this.baseDir, resolvedPath);

    if (relative.startsWith("..") || path.isAbsolute(relative)) {
      throw AppError.badRequest("Invalid storage key path");
    }

    return resolvedPath;
  }

  public async save(input: SaveFileInput): Promise<StoredFileResult> {
    const targetPath = this.resolveSafePath(input.storageKey);
    await mkdir(path.dirname(targetPath), { recursive: true });
    await writeFile(targetPath, input.buffer);

    return {
      provider: this.provider,
      storageKey: input.storageKey,
    };
  }

  public async read(storageKey: string): Promise<Buffer> {
    const targetPath = this.resolveSafePath(storageKey);
    try {
      return await readFile(targetPath);
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === "ENOENT") {
        throw AppError.notFound("Stored image file not found");
      }
      throw error;
    }
  }

  public async delete(storageKey: string): Promise<void> {
    const targetPath = this.resolveSafePath(storageKey);
    try {
      await unlink(targetPath);
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code !== "ENOENT") {
        throw error;
      }
    }
  }
}
