import { Router } from "express";
import {
  createFarm,
  deleteFarm,
  getFarmById,
  listFarms,
  updateFarm,
} from "../controllers/farm.controller.js";
import { authenticate } from "../middlewares/auth.middleware.js";
import { validateRequest } from "../middlewares/validate.middleware.js";
import {
  createFarmBodySchema,
  farmIdParamsSchema,
  listFarmsQuerySchema,
  updateFarmBodySchema,
} from "../validators/farm.validator.js";

const farmRouter = Router();

farmRouter.use(authenticate);

farmRouter.get("/", validateRequest({ query: listFarmsQuerySchema }), listFarms);
farmRouter.post("/", validateRequest({ body: createFarmBodySchema }), createFarm);
farmRouter.get("/:id", validateRequest({ params: farmIdParamsSchema }), getFarmById);
farmRouter.patch(
  "/:id",
  validateRequest({ params: farmIdParamsSchema, body: updateFarmBodySchema }),
  updateFarm,
);
farmRouter.delete("/:id", validateRequest({ params: farmIdParamsSchema }), deleteFarm);

export { farmRouter };
