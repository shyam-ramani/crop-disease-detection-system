import { Router } from "express";
import {
  deleteImage,
  downloadImageFile,
  getImageMetadata,
  listImages,
  uploadImage,
} from "../controllers/upload.controller.js";
import { authenticate } from "../middlewares/auth.middleware.js";
import { uploadSingleCropImage } from "../middlewares/upload.middleware.js";
import { validateRequest } from "../middlewares/validate.middleware.js";
import {
  imageIdParamsSchema,
  listImagesQuerySchema,
  uploadImageBodySchema,
} from "../validators/upload.validator.js";

const uploadRouter = Router();

uploadRouter.use(authenticate);

uploadRouter.get("/", validateRequest({ query: listImagesQuerySchema }), listImages);
uploadRouter.post(
  "/",
  uploadSingleCropImage,
  validateRequest({ body: uploadImageBodySchema }),
  uploadImage,
);
uploadRouter.get("/:id", validateRequest({ params: imageIdParamsSchema }), getImageMetadata);
uploadRouter.get("/:id/file", validateRequest({ params: imageIdParamsSchema }), downloadImageFile);
uploadRouter.delete("/:id", validateRequest({ params: imageIdParamsSchema }), deleteImage);

export { uploadRouter };
