from datetime import date
from typing import List

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError

__all__ = ["IncomingBook", "ReturnedBook", "ReturnedAllbooks"]


# Базовый класс "Книги", содержащий поля, которые есть во всех классах-наследниках.
# Ограничения длины совпадают с длиной колонок в БД, чтобы ошибка была 422, а не 500.
class BaseBook(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=100)
    year: int = Field(ge=1)


# Класс для валидации входящих данных (создание и обновление). Не содержит id так как его присваивает БД.
class IncomingBook(BaseBook):
    # Принимаем оба имени поля: pages и устаревшее count_pages
    pages: int = Field(default=150, gt=0, validation_alias=AliasChoices("pages", "count_pages"))
    seller_id: int

    @field_validator("year")  # Валидатор, проверяет что год издания не из будущего
    @classmethod
    def validate_year(cls, val: int) -> int:
        if val > date.today().year:
            raise PydanticCustomError("year_in_future", "Year cannot be in the future")

        return val


# Класс, валидирующий исходящие данные. Он уже содержит id
class ReturnedBook(BaseBook):
    model_config = ConfigDict(from_attributes=True)  # позволяет собирать схему из ORM-объекта

    id: int
    pages: int
    seller_id: int


# Класс для возврата массива объектов "Книга"
class ReturnedAllbooks(BaseModel):
    books: List[ReturnedBook]
