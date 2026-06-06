from fastapi import APIRouter, Depends

from ecommerce_assistant.server.dependencies import get_chat_service
from ecommerce_assistant.server.models import (
    ChatRequest,
    ChatResponse,
    RetrievedProduct,
)
from ecommerce_assistant.services.chat_service import ChatService

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service),
) -> ChatResponse:
    answer, documents = await chat_service.chat(request.site_id, request.query)

    retrieved_products = [
        RetrievedProduct(
            article_id=doc.meta["article_id"],
            product_name=doc.meta["product_name"],
            variant_name=doc.meta.get("variant_name", ""),
            brands=doc.meta["brands"],
            price=doc.meta["price"],
            currency=doc.meta["currency"],
            rating_average=doc.meta.get("rating_average", 0.0),
            pet_type=doc.meta["pet_type"],
        )
        for doc in documents
    ]

    return ChatResponse(answer=answer, retrieved_products=retrieved_products)
