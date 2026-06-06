from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    version: str


class ChatRequest(BaseModel):
    site_id: int
    query: str


class RetrievedProduct(BaseModel):
    article_id: int
    product_name: str
    variant_name: str
    brands: str
    price: float
    currency: str
    rating_average: float
    pet_type: str


class ChatResponse(BaseModel):
    answer: str
    retrieved_products: list[RetrievedProduct]
