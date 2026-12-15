import { Router } from "express";
import {
  changePassword,
  getProfile,
  getUserById,
  updateProfile,
} from "../controllers/user.controller.js";
import { authenticate } from "../middlewares/auth.middleware.js";
import { validateRequest } from "../middlewares/validate.middleware.js";
import {
  changePasswordBodySchema,
  updateProfileBodySchema,
  userIdParamsSchema,
} from "../validators/user.validator.js";

const userRouter = Router();

userRouter.use(authenticate);

userRouter.get("/profile", getProfile);
userRouter.patch("/profile", validateRequest({ body: updateProfileBodySchema }), updateProfile);
userRouter.patch("/password", validateRequest({ body: changePasswordBodySchema }), changePassword);
userRouter.get("/:id", validateRequest({ params: userIdParamsSchema }), getUserById);

export { userRouter };
