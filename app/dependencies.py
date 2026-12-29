from fastapi import Request

from app.services.product_service import ProductService


def get_service(request: Request) -> ProductService:
    return request.app.state.service
