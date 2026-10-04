from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .books import ReturnedBook


class SellerBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr


class SellerCreate(SellerBase):
    pass


class SellerResponse(SellerBase):
    model_config = ConfigDict(from_attributes=True)  # Используется для конвертации SQLAlchemy-моделей в Pydantic

    id: int
    books: List[ReturnedBook] = []


# Частичное обновление: можно прислать только те поля, которые меняются
class SellerUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
