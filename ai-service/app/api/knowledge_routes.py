"""Read-only /v1/knowledge endpoints. They never run a model.

Only the "farmer" section is meant to be shown as it is. The others are for reviewers and for building the app.
"""

from typing import Any, Dict, Literal, Optional

from fastapi import APIRouter, Query, Request, status

from app.core.errors import ServiceError
from app.services.knowledge import CROPS, KnowledgeBase

knowledge_router = APIRouter(prefix="/v1/knowledge", tags=["knowledge"])

Confidence = Query(None, ge=0, le=1, description="Confidence of the photo result. Without it, no chemical is returned.")


def require_knowledge_base(request: Request) -> KnowledgeBase:
    kb = getattr(request.app.state, "knowledge_base", None)
    if kb is None:
        raise ServiceError(status.HTTP_503_SERVICE_UNAVAILABLE, "KNOWLEDGE_UNAVAILABLE",
                           "Disease information is currently unavailable.")
    return kb


def _crop(crop: str) -> str:
    crop = crop.strip().lower()
    if crop not in CROPS:
        raise ServiceError(status.HTTP_404_NOT_FOUND, "UNSUPPORTED_CROP", "Supported crops: cotton, groundnut.")
    return crop


def _found(result: Optional[Dict[str, Any]], what: str) -> Dict[str, Any]:
    if result is None:
        raise ServiceError(status.HTTP_404_NOT_FOUND, "NOT_FOUND", f"{what} was not found.")
    return result


@knowledge_router.get("")
def overview(request: Request) -> Dict[str, Any]:
    return require_knowledge_base(request).overview()


@knowledge_router.get("/crops/{crop}/diseases")
def list_diseases(crop: str, request: Request) -> Dict[str, Any]:
    return require_knowledge_base(request).list_crop(_crop(crop))


@knowledge_router.get("/crops/{crop}/classes/{class_name}")
def model_class(crop: str, class_name: str, request: Request) -> Dict[str, Any]:
    return _found(require_knowledge_base(request).model_class(_crop(crop), class_name.strip().lower()), "This model class")


@knowledge_router.get("/diseases/{disease_id}")
def disease(disease_id: str, request: Request, confidence: Optional[float] = Confidence) -> Dict[str, Any]:
    return _found(require_knowledge_base(request).detail(disease_id.strip().upper(), confidence), "This disease")


@knowledge_router.get("/diseases/{disease_id}/{section}")
def disease_section(disease_id: str, section: Literal["symptoms", "prevention", "treatment", "sources", "farmer"],
                    request: Request, confidence: Optional[float] = Confidence) -> Dict[str, Any]:
    return _found(require_knowledge_base(request).section(disease_id.strip().upper(), section, confidence), "This disease")
