

class ProductNotFoundError(Exception):
    def __init__(self, product_id: int):
        self.product_id = product_id

        message = f"Product with ID {product_id} was not found"

        super().__init__(message)

