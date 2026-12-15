import bcrypt from "bcryptjs";
import request from "supertest";
import { describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import * as userRepository from "../../src/repositories/user.repository.js";
import { signAccessToken } from "../../src/utils/token.js";

const FARMER_ID = "550e8400-e29b-41d4-a716-446655440000";
const OTHER_USER_ID = "770e8400-e29b-41d4-a716-446655440002";

const SAMPLE_FARMER: userRepository.SafeUserWithProfile = {
  id: FARMER_ID,
  email: "farmer@example.com",
  role: "FARMER",
  isActive: true,
  isEmailVerified: true,
  lastLoginAt: null,
  createdAt: new Date("2026-12-14T00:00:00.000Z"),
  updatedAt: new Date("2026-12-14T00:00:00.000Z"),
  profile: {
    id: "660e8400-e29b-41d4-a716-446655440001",
    userId: FARMER_ID,
    fullName: "Test Farmer",
    phone: "+91 9876543210",
    preferredLanguage: "en",
    location: "Pune",
    region: "Maharashtra",
    experienceYears: 6,
    avatarUrl: null,
    createdAt: new Date("2026-12-14T00:00:00.000Z"),
    updatedAt: new Date("2026-12-14T00:00:00.000Z"),
  },
};

describe("Farmer profile & user endpoints integration (mocked userRepository)", () => {
  it("GET /api/v1/users/profile requires authentication and returns farmer profile", async () => {
    const unauth = await request(app).get("/api/v1/users/profile");
    expect(unauth.status).toBe(401);

    const token = signAccessToken({
      id: FARMER_ID,
      email: SAMPLE_FARMER.email,
      role: "FARMER",
    });
    vi.spyOn(userRepository, "findUserById").mockResolvedValueOnce(SAMPLE_FARMER);

    const res = await request(app)
      .get("/api/v1/users/profile")
      .set("Authorization", `Bearer ${token}`);

    expect(res.status).toBe(200);
    expect(res.body.data.user.profile.preferredLanguage).toBe("en");
    expect(res.body.data.user.passwordHash).toBeUndefined();
  });

  it("PATCH /api/v1/users/profile updates language preference and metadata", async () => {
    const token = signAccessToken({
      id: FARMER_ID,
      email: SAMPLE_FARMER.email,
      role: "FARMER",
    });

    const updatedFarmer: userRepository.SafeUserWithProfile = {
      ...SAMPLE_FARMER,
      profile: {
        ...SAMPLE_FARMER.profile!,
        fullName: "Ramesh Patil",
        preferredLanguage: "mr",
        experienceYears: 10,
      },
    };

    vi.spyOn(userRepository, "findUserById")
      .mockResolvedValueOnce(SAMPLE_FARMER)
      .mockResolvedValueOnce(updatedFarmer);
    const upsertSpy = vi
      .spyOn(userRepository, "upsertFarmerProfile")
      .mockResolvedValueOnce(updatedFarmer.profile!);

    const res = await request(app)
      .patch("/api/v1/users/profile")
      .set("Authorization", `Bearer ${token}`)
      .send({
        fullName: "Ramesh Patil",
        preferredLanguage: "mr",
        experienceYears: 10,
      });

    expect(res.status).toBe(200);
    expect(upsertSpy).toHaveBeenCalledWith(FARMER_ID, {
      fullName: "Ramesh Patil",
      preferredLanguage: "mr",
      experienceYears: 10,
    });
    expect(res.body.data.user.profile.preferredLanguage).toBe("mr");
    expect(res.body.data.user.profile.experienceYears).toBe(10);
  });

  it("PATCH /api/v1/users/profile rejects empty or invalid payloads", async () => {
    const token = signAccessToken({
      id: FARMER_ID,
      email: SAMPLE_FARMER.email,
      role: "FARMER",
    });

    const res = await request(app)
      .patch("/api/v1/users/profile")
      .set("Authorization", `Bearer ${token}`)
      .send({});

    expect(res.status).toBe(400);
    expect(res.body.error.code).toBe("VALIDATION_ERROR");
  });

  it("PATCH /api/v1/users/password verifies current password and revokes refresh tokens", async () => {
    const token = signAccessToken({
      id: FARMER_ID,
      email: SAMPLE_FARMER.email,
      role: "FARMER",
    });
    const currentHash = await bcrypt.hash("OldPass123", 4);

    vi.spyOn(userRepository, "findUserWithPasswordById").mockResolvedValue({
      ...SAMPLE_FARMER,
      passwordHash: currentHash,
    });
    const updatePwSpy = vi.spyOn(userRepository, "updateUserPassword").mockResolvedValueOnce();
    const revokeSpy = vi
      .spyOn(userRepository, "revokeAllUserRefreshTokens")
      .mockResolvedValueOnce(2);

    const wrongRes = await request(app)
      .patch("/api/v1/users/password")
      .set("Authorization", `Bearer ${token}`)
      .send({
        currentPassword: "WrongPassword1",
        newPassword: "NewPassword1",
      });
    expect(wrongRes.status).toBe(401);

    const okRes = await request(app)
      .patch("/api/v1/users/password")
      .set("Authorization", `Bearer ${token}`)
      .send({
        currentPassword: "OldPass123",
        newPassword: "NewPassword1",
      });
    expect(okRes.status).toBe(200);
    expect(updatePwSpy).toHaveBeenCalledTimes(1);
    expect(revokeSpy).toHaveBeenCalledWith(FARMER_ID);
  });

  it("GET /api/v1/users/:id enforces owner/admin/agronomist access", async () => {
    const farmerToken = signAccessToken({
      id: FARMER_ID,
      email: SAMPLE_FARMER.email,
      role: "FARMER",
    });

    const forbiddenRes = await request(app)
      .get(`/api/v1/users/${OTHER_USER_ID}`)
      .set("Authorization", `Bearer ${farmerToken}`);
    expect(forbiddenRes.status).toBe(403);
    expect(forbiddenRes.body.error.code).toBe("FORBIDDEN");

    const agronomistToken = signAccessToken({
      id: OTHER_USER_ID,
      email: "agronomist@example.com",
      role: "AGRONOMIST",
    });
    vi.spyOn(userRepository, "findUserById").mockResolvedValueOnce(SAMPLE_FARMER);

    const allowedRes = await request(app)
      .get(`/api/v1/users/${FARMER_ID}`)
      .set("Authorization", `Bearer ${agronomistToken}`);
    expect(allowedRes.status).toBe(200);
    expect(allowedRes.body.data.user.id).toBe(FARMER_ID);
  });
});
