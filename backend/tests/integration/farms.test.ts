import type { Farm } from "@prisma/client";
import request from "supertest";
import { describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import { signAccessToken } from "../../src/utils/token.js";

const OWNER_ID = "550e8400-e29b-41d4-a716-446655440000";
const OTHER_FARMER_ID = "660e8400-e29b-41d4-a716-446655440001";
const FARM_ID = "770e8400-e29b-41d4-a716-446655440002";

const SAMPLE_FARM: Farm = {
  id: FARM_ID,
  ownerId: OWNER_ID,
  name: "North Valley Farm",
  locationName: "Pune North",
  latitude: 18.5204,
  longitude: 73.8567,
  areaHectares: 5.2,
  soilType: "Loamy",
  irrigationType: "Drip",
  notes: "Main tomato plot",
  createdAt: new Date("2026-12-15T00:00:00.000Z"),
  updatedAt: new Date("2026-12-15T00:00:00.000Z"),
};

function makeFarmerToken(id = OWNER_ID) {
  return signAccessToken({
    id,
    email: "farmer@example.com",
    role: "FARMER",
  });
}

describe("Farm management endpoints integration (mocked farmRepository)", () => {
  it("POST /api/v1/farms requires authentication and creates a farm for the owner", async () => {
    const unauth = await request(app).post("/api/v1/farms").send({ name: "Test Farm" });
    expect(unauth.status).toBe(401);

    const createSpy = vi.spyOn(farmRepository, "createFarm").mockResolvedValueOnce(SAMPLE_FARM);

    const res = await request(app)
      .post("/api/v1/farms")
      .set("Authorization", `Bearer ${makeFarmerToken()}`)
      .send({
        name: "North Valley Farm",
        locationName: "Pune North",
        latitude: 18.5204,
        longitude: 73.8567,
        areaHectares: 5.2,
        soilType: "Loamy",
        irrigationType: "Drip",
      });

    expect(res.status).toBe(201);
    expect(res.body.success).toBe(true);
    expect(res.body.data.farm.id).toBe(FARM_ID);
    expect(createSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        ownerId: OWNER_ID,
        name: "North Valley Farm",
      }),
    );
  });

  it("GET /api/v1/farms returns paginated farms filtered by query parameters", async () => {
    const listSpy = vi
      .spyOn(farmRepository, "listFarmsByOwner")
      .mockResolvedValueOnce({ items: [SAMPLE_FARM], total: 1 });

    const res = await request(app)
      .get("/api/v1/farms?page=1&limit=10&search=Valley&soilType=Loamy")
      .set("Authorization", `Bearer ${makeFarmerToken()}`);

    expect(res.status).toBe(200);
    expect(res.body.success).toBe(true);
    expect(res.body.data).toHaveLength(1);
    expect(res.body.meta).toEqual({
      page: 1,
      limit: 10,
      total: 1,
      totalPages: 1,
    });
    expect(listSpy).toHaveBeenCalledWith(OWNER_ID, {
      skip: 0,
      take: 10,
      search: "Valley",
      soilType: "Loamy",
      irrigationType: undefined,
    });
  });

  it("GET /api/v1/farms/:id returns 404 when missing and 403 when owned by another farmer", async () => {
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(null);

    const notFoundRes = await request(app)
      .get(`/api/v1/farms/${FARM_ID}`)
      .set("Authorization", `Bearer ${makeFarmerToken()}`);
    expect(notFoundRes.status).toBe(404);
    expect(notFoundRes.body.error.code).toBe("NOT_FOUND");

    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    const forbiddenRes = await request(app)
      .get(`/api/v1/farms/${FARM_ID}`)
      .set("Authorization", `Bearer ${makeFarmerToken(OTHER_FARMER_ID)}`);
    expect(forbiddenRes.status).toBe(403);
    expect(forbiddenRes.body.error.code).toBe("FORBIDDEN");

    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    const okRes = await request(app)
      .get(`/api/v1/farms/${FARM_ID}`)
      .set("Authorization", `Bearer ${makeFarmerToken()}`);
    expect(okRes.status).toBe(200);
    expect(okRes.body.data.farm.id).toBe(FARM_ID);
  });

  it("PATCH /api/v1/farms/:id enforces ownership and updates farm fields", async () => {
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    const forbiddenRes = await request(app)
      .patch(`/api/v1/farms/${FARM_ID}`)
      .set("Authorization", `Bearer ${makeFarmerToken(OTHER_FARMER_ID)}`)
      .send({ name: "Hijacked Farm" });
    expect(forbiddenRes.status).toBe(403);

    const updatedFarm: Farm = { ...SAMPLE_FARM, name: "South Valley Farm", areaHectares: 6.0 };
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    const updateSpy = vi.spyOn(farmRepository, "updateFarm").mockResolvedValueOnce(updatedFarm);

    const okRes = await request(app)
      .patch(`/api/v1/farms/${FARM_ID}`)
      .set("Authorization", `Bearer ${makeFarmerToken()}`)
      .send({ name: "South Valley Farm", areaHectares: 6.0 });

    expect(okRes.status).toBe(200);
    expect(updateSpy).toHaveBeenCalledWith(FARM_ID, {
      name: "South Valley Farm",
      areaHectares: 6.0,
    });
    expect(okRes.body.data.farm.name).toBe("South Valley Farm");
  });

  it("DELETE /api/v1/farms/:id enforces ownership and deletes farm", async () => {
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    const forbiddenRes = await request(app)
      .delete(`/api/v1/farms/${FARM_ID}`)
      .set("Authorization", `Bearer ${makeFarmerToken(OTHER_FARMER_ID)}`);
    expect(forbiddenRes.status).toBe(403);

    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    const deleteSpy = vi.spyOn(farmRepository, "deleteFarm").mockResolvedValueOnce(SAMPLE_FARM);

    const okRes = await request(app)
      .delete(`/api/v1/farms/${FARM_ID}`)
      .set("Authorization", `Bearer ${makeFarmerToken()}`);
    expect(okRes.status).toBe(200);
    expect(deleteSpy).toHaveBeenCalledWith(FARM_ID);
  });
});
