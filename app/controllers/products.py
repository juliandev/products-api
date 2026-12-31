from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.controllers.inputs import JsonRoute, ProductId, no_query, parse_page
from app.dependencies import get_service
from app.schemas.product import ProductCreate, ProductPage, ProductPatch, ProductReplace, ProductResponse
from app.services.product_service import ProductService

PREFIX = "/api/v1/products"
router = APIRouter(route_class=JsonRoute)
Service = Annotated[ProductService, Depends(get_service)]


@router.get(PREFIX, response_model=ProductPage)
def list_products(service: Service, page: Annotated[int, Depends(parse_page)]):
    return service.list_products(page)


@router.get(PREFIX + "/{product_id}", response_model=ProductResponse, dependencies=[Depends(no_query)])
def get_product(product_id: ProductId, service: Service):
    return service.get_product(product_id)


@router.post(PREFIX, status_code=201, response_model=ProductResponse, dependencies=[Depends(no_query)])
def create_product(data: ProductCreate, service: Service, response: Response):
    product = service.create_product(data)
    response.headers["Location"] = f"{PREFIX}/{product.id}"
    return product


@router.put(PREFIX + "/{product_id}", response_model=ProductResponse, dependencies=[Depends(no_query)])
def replace_product(product_id: ProductId, data: ProductReplace, service: Service):
    return service.replace_product(product_id, data)


@router.patch(PREFIX + "/{product_id}", response_model=ProductResponse, dependencies=[Depends(no_query)])
def patch_product(product_id: ProductId, data: ProductPatch, service: Service):
    return service.patch_product(product_id, data)
