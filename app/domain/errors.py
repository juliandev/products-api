from uuid import UUID


class ProductNotFound(Exception):
    def __init__(self, product_id: UUID) -> None:
        super().__init__(str(product_id))
        self.product_id = product_id


class DuplicateProduct(Exception):
    def __init__(self, fields: list[str]) -> None:
        super().__init__(", ".join(fields))
        self.fields = fields
