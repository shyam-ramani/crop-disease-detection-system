import { Router } from "express";
import { authRouter } from "./auth.routes.js";
import { cropRouter } from "./crop.routes.js";
import { deviceRouter } from "./device.routes.js";
import { farmRouter } from "./farm.routes.js";
import { healthRouter } from "./health.routes.js";
import { intelligenceRouter } from "./intelligence.routes.js";
import { predictionRouter } from "./prediction.routes.js";
import { sensorRouter } from "./sensor.routes.js";
import { uploadRouter } from "./upload.routes.js";
import { userRouter } from "./user.routes.js";

const apiRouter = Router();

apiRouter.use("/health", healthRouter);
apiRouter.use("/auth", authRouter);
apiRouter.use("/users", userRouter);
apiRouter.use("/farms", farmRouter);
apiRouter.use("/crops", cropRouter);
apiRouter.use("/uploads", uploadRouter);
apiRouter.use("/predictions", predictionRouter);
apiRouter.use("/intelligence", intelligenceRouter);
apiRouter.use("/devices", deviceRouter);
apiRouter.use("/sensors", sensorRouter);

// Future alert notification group (Phase 10):
// apiRouter.use("/alerts", alertRouter);

export { apiRouter };
