import type { Crop, CropVariety, Farm } from "@prisma/client";
import request from "supertest";
import { describe, expect, it, vi } from "vitest";
import { app } from "../../src/app.js";
import * as cropRepository from "../../src/repositories/crop.repository.js";
import * as farmRepository from "../../src/repositories/farm.repository.js";
import { signAccessToken } from "../../src/utils/token.js";

const OWNER_ID = "550e8400-e29b-41d4-a716-446655440000";
const OTHER_ID = "660e8400-e29b-41d4-a716-446655440001";
const FARM_ID = "770e8400-e29b-41d4-a716-446655440002";
const VARIETY_ID = "880e8400-e29b-41d4-a716-446655440003";
const CROP_ID = "990e8400-e29b-41d4-a716-446655440004";

const SAMPLE_FARM: Farm = {
  id: FARM_ID,
  ownerId: OWNER_ID,
  name: "North Valley Farm",
  locationName: "Pune North",
  latitude: 18.52,
  longitude: 73.85,
  areaHectares: 5.0,
  soilType: "Loamy",
  irrigationType: "Drip",
  notes: null,
  createdAt: new Date("2026-12-15T00:00:00.000Z"),
  updatedAt: new Date("2026-12-15T00:00:00.000Z"),
};

const SAMPLE_VARIETY: CropVariety = {
  id: VARIETY_ID,
  name: "Tomato",
  scientificName: "Solanum lycopersicum",
  category: "Vegetable",
  defaultGrowingDays: 75,
  description: "Warm-season vegetable",
  createdAt: new Date("2026-12-15T00:00:00.000Z"),
  updatedAt: new Date("2026-12-15T00:00:00.000Z"),
};

const SAMPLE_CROP: Crop = {
  id: CROP_ID,
  farmId: FARM_ID,
  varietyId: VARIETY_ID,
  cropName: "Tomato",
  varietyName: "Roma",
  status: "ACTIVE",
  plantedAt: new Date("2026-12-01T00:00:00.000Z"),
  expectedHarvestAt: new Date("2027-02-15T00:00:00.000Z"),
  actualHarvestAt: null,
  areaHectares: 1.5,
  notes: "Winter cycle",
  createdAt: new Date("2026-12-15T00:00:00.000Z"),
  updatedAt: new Date("2026-12-15T00:00:00.000Z"),
};

const SAMPLE_CROP_WITH_FARM: cropRepository.CropWithFarm = {
  ...SAMPLE_CROP,
  farm: {
    id: FARM_ID,
    ownerId: OWNER_ID,
    name: "North Valley Farm",
  },
  variety: SAMPLE_VARIETY,
};

function makeToken(id = OWNER_ID) {
  return signAccessToken({ id, email: "farmer@example.com", role: "FARMER" });
}

describe("Crop management endpoints integration (mocked repositories)", () => {
  it("GET /api/v1/crops/varieties lists supported crop varieties", async () => {
    const unauth = await request(app).get("/api/v1/crops/varieties");
    expect(unauth.status).toBe(401);

    vi.spyOn(cropRepository, "listCropVarieties").mockResolvedValueOnce([SAMPLE_VARIETY]);
    const res = await request(app)
      .get("/api/v1/crops/varieties")
      .set("Authorization", `Bearer ${makeToken()}`);

    expect(res.status).toBe(200);
    expect(res.body.data.varieties).toHaveLength(1);
    expect(res.body.data.varieties[0].name).toBe("Tomato");
  });

  it("POST /api/v1/crops enforces farm ownership and creates a crop", async () => {
    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    const forbiddenRes = await request(app)
      .post("/api/v1/crops")
      .set("Authorization", `Bearer ${makeToken(OTHER_ID)}`)
      .send({ farmId: FARM_ID, cropName: "Tomato" });
    expect(forbiddenRes.status).toBe(403);

    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    vi.spyOn(cropRepository, "findCropVarietyById").mockResolvedValueOnce(SAMPLE_VARIETY);
    const createSpy = vi.spyOn(cropRepository, "createCrop").mockResolvedValueOnce(SAMPLE_CROP);

    const okRes = await request(app)
      .post("/api/v1/crops")
      .set("Authorization", `Bearer ${makeToken()}`)
      .send({
        farmId: FARM_ID,
        varietyId: VARIETY_ID,
        cropName: "Tomato",
        varietyName: "Roma",
        areaHectares: 1.5,
      });

    expect(okRes.status).toBe(201);
    expect(okRes.body.data.crop.id).toBe(CROP_ID);
    expect(createSpy).toHaveBeenCalledTimes(1);
  });

  it("GET /api/v1/crops lists owner crops or filters by farmId with pagination", async () => {
    const ownerListSpy = vi
      .spyOn(cropRepository, "listCropsByOwner")
      .mockResolvedValueOnce({ items: [SAMPLE_CROP], total: 1 });

    const allRes = await request(app)
      .get("/api/v1/crops?page=1&limit=10&status=ACTIVE")
      .set("Authorization", `Bearer ${makeToken()}`);

    expect(allRes.status).toBe(200);
    expect(allRes.body.meta.total).toBe(1);
    expect(ownerListSpy).toHaveBeenCalledWith(OWNER_ID, {
      skip: 0,
      take: 10,
      status: "ACTIVE",
      search: undefined,
    });

    vi.spyOn(farmRepository, "findFarmById").mockResolvedValueOnce(SAMPLE_FARM);
    const farmListSpy = vi
      .spyOn(cropRepository, "listCropsByFarm")
      .mockResolvedValueOnce({ items: [SAMPLE_CROP], total: 1 });

    const farmRes = await request(app)
      .get(`/api/v1/crops?farmId=${FARM_ID}&search=Roma`)
      .set("Authorization", `Bearer ${makeToken()}`);

    expect(farmRes.status).toBe(200);
    expect(farmListSpy).toHaveBeenCalledWith(FARM_ID, {
      skip: 0,
      take: 10,
      status: undefined,
      search: "Roma",
    });
  });

  it("GET /api/v1/crops/:id checks existence and farm ownership", async () => {
    vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValueOnce(null);
    const notFound = await request(app)
      .get(`/api/v1/crops/${CROP_ID}`)
      .set("Authorization", `Bearer ${makeToken()}`);
    expect(notFound.status).toBe(404);

    vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValueOnce(SAMPLE_CROP_WITH_FARM);
    const forbidden = await request(app)
      .get(`/api/v1/crops/${CROP_ID}`)
      .set("Authorization", `Bearer ${makeToken(OTHER_ID)}`);
    expect(forbidden.status).toBe(403);

    vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValueOnce(SAMPLE_CROP_WITH_FARM);
    const ok = await request(app)
      .get(`/api/v1/crops/${CROP_ID}`)
      .set("Authorization", `Bearer ${makeToken()}`);
    expect(ok.status).toBe(200);
    expect(ok.body.data.crop.id).toBe(CROP_ID);
  });

  it("PATCH /api/v1/crops/:id validates date order against existing plantedAt and updates crop", async () => {
    vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValueOnce(SAMPLE_CROP_WITH_FARM);
    const badDateRes = await request(app)
      .patch(`/api/v1/crops/${CROP_ID}`)
      .set("Authorization", `Bearer ${makeToken()}`)
      .send({ actualHarvestAt: "2026-11-01T00:00:00.000Z" });
    expect(badDateRes.status).toBe(400);

    const updatedCrop: Crop = { ...SAMPLE_CROP, status: "HARVESTED" };
    vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValueOnce(SAMPLE_CROP_WITH_FARM);
    const updateSpy = vi.spyOn(cropRepository, "updateCrop").mockResolvedValueOnce(updatedCrop);

    const okRes = await request(app)
      .patch(`/api/v1/crops/${CROP_ID}`)
      .set("Authorization", `Bearer ${makeToken()}`)
      .send({ status: "HARVESTED", actualHarvestAt: "2027-02-10T00:00:00.000Z" });

    expect(okRes.status).toBe(200);
    expect(updateSpy).toHaveBeenCalledTimes(1);
    expect(okRes.body.data.crop.status).toBe("HARVESTED");
  });

  it("DELETE /api/v1/crops/:id enforces ownership and deletes crop", async () => {
    vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValueOnce(SAMPLE_CROP_WITH_FARM);
    const forbidden = await request(app)
      .delete(`/api/v1/crops/${CROP_ID}`)
      .set("Authorization", `Bearer ${makeToken(OTHER_ID)}`);
    expect(forbidden.status).toBe(403);

    vi.spyOn(cropRepository, "findCropWithFarmById").mockResolvedValueOnce(SAMPLE_CROP_WITH_FARM);
    const deleteSpy = vi.spyOn(cropRepository, "deleteCrop").mockResolvedValueOnce(SAMPLE_CROP);

    const ok = await request(app)
      .delete(`/api/v1/crops/${CROP_ID}`)
      .set("Authorization", `Bearer ${makeToken()}`);
    expect(ok.status).toBe(200);
    expect(deleteSpy).toHaveBeenCalledWith(CROP_ID);
  });
});
