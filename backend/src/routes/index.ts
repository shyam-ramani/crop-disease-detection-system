import { Router } from "express";
import { authRouter } from "./auth.routes.js";
import { healthRouter } from "./health.routes.js";

const apiRouter = Router();

apiRouter.use("/health", healthRouter);
apiRouter.use("/auth", authRouter);

// Future Phase 1.4+ endpoint groups (not implemented yet):
// apiRouter.use("/users", userRouter);
// apiRouter.use("/farms", farmRouter);
// apiRouter.use("/crops", cropRouter);
// apiRouter.use("/uploads", uploadRouter);
// apiRouter.use("/predictions", predictionRouter);
// apiRouter.use("/devices", deviceRouter);
// apiRouter.use("/sensors", sensorRouter);
// apiRouter.use("/alerts", alertRouter);

export { apiRouter };
