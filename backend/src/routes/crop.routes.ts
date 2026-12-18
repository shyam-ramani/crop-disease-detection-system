import { Router } from "express";
import {
  createCrop,
  deleteCrop,
  getCropById,
  listCrops,
  listVarieties,
  updateCrop,
} from "../controllers/crop.controller.js";
import { authenticate } from "../middlewares/auth.middleware.js";
import { validateRequest } from "../middlewares/validate.middleware.js";
import {
  createCropBodySchema,
  cropIdParamsSchema,
  listCropsQuerySchema,
  updateCropBodySchema,
} from "../validators/crop.validator.js";

const cropRouter = Router();

cropRouter.use(authenticate);

cropRouter.get("/varieties", listVarieties);
cropRouter.get("/", validateRequest({ query: listCropsQuerySchema }), listCrops);
cropRouter.post("/", validateRequest({ body: createCropBodySchema }), createCrop);
cropRouter.get("/:id", validateRequest({ params: cropIdParamsSchema }), getCropById);
cropRouter.patch(
  "/:id",
  validateRequest({ params: cropIdParamsSchema, body: updateCropBodySchema }),
  updateCrop,
);
cropRouter.delete("/:id", validateRequest({ params: cropIdParamsSchema }), deleteCrop);

export { cropRouter };
