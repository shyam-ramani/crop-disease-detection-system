import { Router } from "express";
import { authRouter } from "./auth.routes.js";
import { healthRouter } from "./health.routes.js";
import { userRouter } from "./user.routes.js";

const apiRouter = Router();

apiRouter.use("/health", healthRouter);
apiRouter.use("/auth", authRouter);
apiRouter.use("/users", userRouter);

// Future Phase 1.5+ endpoint groups (not implemented yet):
// apiRouter.use("/farms", farmRouter);
// apiRouter.use("/crops", cropRouter);
// apiRouter.use("/uploads", uploadRouter);
// apiRouter.use("/predictions", predictionRouter);
// apiRouter.use("/devices", deviceRouter);
// apiRouter.use("/sensors", sensorRouter);
// apiRouter.use("/alerts", alertRouter);

export { apiRouter };
