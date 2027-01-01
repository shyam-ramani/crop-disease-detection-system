import { Router } from "express";
import {
  acknowledgeAlert,
  checkEnvironmentalRisk,
  getPreferences,
  listAlerts,
  markAlertRead,
  updatePreferences,
} from "../controllers/alert.controller.js";
import { authenticate } from "../middlewares/auth.middleware.js";
import { validateRequest } from "../middlewares/validate.middleware.js";
import {
  alertIdParamsSchema,
  assessFarmEnvironmentBodySchema,
  listAlertsQuerySchema,
  updateNotificationPreferencesBodySchema,
} from "../validators/alert.validator.js";

const alertRouter = Router();

alertRouter.use(authenticate);

alertRouter.get("/", validateRequest({ query: listAlertsQuerySchema }), listAlerts);
alertRouter.get("/preferences", getPreferences);
alertRouter.patch(
  "/preferences",
  validateRequest({ body: updateNotificationPreferencesBodySchema }),
  updatePreferences,
);
alertRouter.post(
  "/environmental-risk",
  validateRequest({ body: assessFarmEnvironmentBodySchema }),
  checkEnvironmentalRisk,
);
alertRouter.patch("/:id/read", validateRequest({ params: alertIdParamsSchema }), markAlertRead);
alertRouter.patch(
  "/:id/acknowledge",
  validateRequest({ params: alertIdParamsSchema }),
  acknowledgeAlert,
);

export { alertRouter };
