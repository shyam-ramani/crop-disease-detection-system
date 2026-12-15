import { describe, expect, it } from "vitest";
import {
  changePasswordBodySchema,
  updateProfileBodySchema,
  userIdParamsSchema,
} from "../../src/validators/user.validator.js";

describe("User validators", () => {
  it("validates partial farmer profile updates and rejects empty payloads", () => {
    const valid = updateProfileBodySchema.safeParse({
      fullName: "Ramesh Patel",
      preferredLanguage: "hi",
      experienceYears: "12",
      avatarUrl: null,
    });

    expect(valid.success).toBe(true);
    if (valid.success) {
      expect(valid.data.experienceYears).toBe(12);
      expect(valid.data.avatarUrl).toBeNull();
    }

    const empty = updateProfileBodySchema.safeParse({});
    expect(empty.success).toBe(false);

    const badLanguage = updateProfileBodySchema.safeParse({ preferredLanguage: "english-123" });
    expect(badLanguage.success).toBe(false);

    const badAvatar = updateProfileBodySchema.safeParse({ avatarUrl: "ftp://files/pic.png" });
    expect(badAvatar.success).toBe(false);
  });

  it("validates change password payload and rejects identical passwords", () => {
    const ok = changePasswordBodySchema.safeParse({
      currentPassword: "OldPassword1",
      newPassword: "NewPassword2",
    });
    expect(ok.success).toBe(true);

    const same = changePasswordBodySchema.safeParse({
      currentPassword: "SamePassword1",
      newPassword: "SamePassword1",
    });
    expect(same.success).toBe(false);
  });

  it("validates UUID user route parameters", () => {
    expect(
      userIdParamsSchema.safeParse({ id: "550e8400-e29b-41d4-a716-446655440000" }).success,
    ).toBe(true);
    expect(userIdParamsSchema.safeParse({ id: "not-a-uuid" }).success).toBe(false);
  });
});
