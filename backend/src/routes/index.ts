import { Router } from "express";
import { healthRouter } from "./health.routes.js";

const apiRouter = Router();

apiRouter.use("/health", healthRouter);

// Future Phase 1.2+ endpoint groups (not implemented in Phase 1.1):
// apiRouter.use("/auth", authRouter);
// apiRouter.use("/users", userRouter);
// apiRouter.use("/farms", farmRouter);
// apiRouter.use("/crops", cropRouter);
// apiRouter.use("/uploads", uploadRouter);
// apiRouter.use("/predictions", predictionRouter);
// apiRouter.use("/devices", deviceRouter);
// apiRouter.use("/sensors", sensorRouter);
// apiRouter.use("/alerts", alertRouter);

export { apiRouter };
