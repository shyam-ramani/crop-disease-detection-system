import { Router } from "express";
import { getHealthLiveness, getHealthReadiness } from "../controllers/health.controller.js";

const healthRouter = Router();

healthRouter.get("/", getHealthLiveness);
healthRouter.get("/ready", getHealthReadiness);

export { healthRouter };
