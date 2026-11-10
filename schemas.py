from pydantic import BaseModel, ConfigDict, Field


class Product(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price: float = Field(gt=0)

class ProductPatch(BaseModel):
    model_config = ConfigDict(
        extra="forbid"
    )

    name: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, gt=0)

class ProductDBResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    price: float