import { Router } from "express";
import { login, logout, me, refresh, register } from "../controllers/auth.controller.js";
import { authenticate } from "../middlewares/auth.middleware.js";
import { verifyCookieOrigin } from "../middlewares/csrf.middleware.js";
import { authRateLimiter } from "../middlewares/rate-limit.middleware.js";
import { validateRequest } from "../middlewares/validate.middleware.js";
import {
  loginBodySchema,
  logoutBodySchema,
  refreshBodySchema,
  registerBodySchema,
} from "../validators/auth.validator.js";

const authRouter = Router();

authRouter.post(
  "/register",
  authRateLimiter,
  validateRequest({ body: registerBodySchema }),
  register,
);

authRouter.post("/login", authRateLimiter, validateRequest({ body: loginBodySchema }), login);

authRouter.post(
  "/refresh",
  verifyCookieOrigin,
  validateRequest({ body: refreshBodySchema }),
  refresh,
);

authRouter.post("/logout", verifyCookieOrigin, validateRequest({ body: logoutBodySchema }), logout);

authRouter.get("/me", authenticate, me);

export { authRouter };
