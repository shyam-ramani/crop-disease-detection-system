import { Router } from "express";
import {
  assessIntelligence,
  getDiseaseByKey,
  listDiseases,
} from "../controllers/intelligence.controller.js";
import { authenticate } from "../middlewares/auth.middleware.js";
import { validateRequest } from "../middlewares/validate.middleware.js";
import {
  assessIntelligenceBodySchema,
  diseaseLookupParamsSchema,
  diseaseLookupQuerySchema,
  listDiseaseKnowledgeQuerySchema,
} from "../validators/intelligence.validator.js";

const intelligenceRouter = Router();

intelligenceRouter.use(authenticate);

intelligenceRouter.get(
  "/diseases",
  validateRequest({ query: listDiseaseKnowledgeQuerySchema }),
  listDiseases,
);

intelligenceRouter.get(
  "/diseases/:crop/:diseaseKey",
  validateRequest({ params: diseaseLookupParamsSchema, query: diseaseLookupQuerySchema }),
  getDiseaseByKey,
);

intelligenceRouter.post(
  "/assess",
  validateRequest({ body: assessIntelligenceBodySchema }),
  assessIntelligence,
);

export { intelligenceRouter };
