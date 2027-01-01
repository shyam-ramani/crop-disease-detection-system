import { Router } from "express";
import {
  getHealthLiveness,
  getHealthMetrics,
  getHealthReadiness,
} from "../controllers/health.controller.js";
import { authenticate, authorize } from "../middlewares/auth.middleware.js";

const healthRouter = Router();

healthRouter.get("/", getHealthLiveness);
healthRouter.get("/ready", getHealthReadiness);
healthRouter.get("/metrics", authenticate, authorize("ADMIN", "AGRONOMIST"), getHealthMetrics);

export { healthRouter };
