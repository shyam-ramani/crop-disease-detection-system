import { Router } from "express";
import { authRouter } from "./auth.routes.js";
import { cropRouter } from "./crop.routes.js";
import { farmRouter } from "./farm.routes.js";
import { healthRouter } from "./health.routes.js";
import { uploadRouter } from "./upload.routes.js";
import { userRouter } from "./user.routes.js";

const apiRouter = Router();

apiRouter.use("/health", healthRouter);
apiRouter.use("/auth", authRouter);
apiRouter.use("/users", userRouter);
apiRouter.use("/farms", farmRouter);
apiRouter.use("/crops", cropRouter);
apiRouter.use("/uploads", uploadRouter);

// Future Phase 1.8+ endpoint groups (not implemented yet):
// apiRouter.use("/predictions", predictionRouter);
// apiRouter.use("/devices", deviceRouter);
// apiRouter.use("/sensors", sensorRouter);
// apiRouter.use("/alerts", alertRouter);

export { apiRouter };
