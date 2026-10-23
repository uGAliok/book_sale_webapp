import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from typing_extensions import Annotated

from src.configurations import get_async_session
from src.metrics import OPERATIONS_REJECTED, SELLERS_REGISTERED
from src.models.sellers import Seller
from src.schemas.sellers import SellerCreate, SellerResponse, SellerUpdate

logger = logging.getLogger(__name__)

seller_router = APIRouter(prefix="/sellers", tags=["sellers"])

DBSession = Annotated[AsyncSession, Depends(get_async_session)]

DUPLICATE_EMAIL = "Seller with this email already exists"


# Отказ из-за занятого email: считаем в метриках и возвращаем ошибку 400
def _duplicate_email(operation: str) -> HTTPException:
    OPERATIONS_REJECTED.labels(operation, "duplicate_email").inc()
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=DUPLICATE_EMAIL)


async def _get_seller_with_books(session: AsyncSession, seller_id: int) -> Seller | None:
    result = await session.execute(select(Seller).options(selectinload(Seller.books)).where(Seller.id == seller_id))
    return result.scalars().first()


async def _email_taken(session: AsyncSession, email: str, exclude_id: int | None = None) -> bool:
    query = select(Seller.id).where(Seller.email == email)
    if exclude_id is not None:
        query = query.where(Seller.id != exclude_id)
    return (await session.execute(query)).first() is not None


# две реплики могут одновременно пройти проверку email,
# тогда вторую остановит unique-индекс в БД
async def _commit_or_duplicate(session: AsyncSession, operation: str) -> None:
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise _duplicate_email(operation)


# Создать нового продавца
@seller_router.post("/", response_model=SellerResponse, status_code=status.HTTP_201_CREATED)
async def create_seller(seller: SellerCreate, session: DBSession):
    if await _email_taken(session, seller.email):
        raise _duplicate_email("register_seller")

    new_seller = Seller(first_name=seller.first_name, last_name=seller.last_name, email=seller.email)
    session.add(new_seller)
    await _commit_or_duplicate(session, "register_seller")
    SELLERS_REGISTERED.inc()
    logger.info("Seller created", extra={"fields": {"seller.id": new_seller.id}})

    return await _get_seller_with_books(session, new_seller.id)


# Получить всех продавцов
@seller_router.get("/", response_model=List[SellerResponse])
async def get_all_sellers(session: DBSession):
    result = await session.execute(select(Seller).options(selectinload(Seller.books)).order_by(Seller.id))
    return result.scalars().all()


# Получить одного продавца (с его книгами)
@seller_router.get("/{seller_id}", response_model=SellerResponse)
async def get_seller(seller_id: int, session: DBSession):
    seller = await _get_seller_with_books(session, seller_id)
    if not seller:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Seller not found")

    return seller


# Обновить данные продавца (только присланные поля)
@seller_router.put("/{seller_id}", response_model=SellerResponse)
async def update_seller(seller_id: int, seller_update: SellerUpdate, session: DBSession):
    seller = await _get_seller_with_books(session, seller_id)
    if not seller:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Seller not found")

    if seller_update.email and await _email_taken(session, seller_update.email, exclude_id=seller_id):
        raise _duplicate_email("update_seller")

    # exclude_unset: только поля, которые клиент прислал; exclude_none: не пишем null в NOT NULL колонки
    for field, value in seller_update.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(seller, field, value)

    await _commit_or_duplicate(session, "update_seller")
    logger.info("Seller updated", extra={"fields": {"seller.id": seller_id}})

    return await _get_seller_with_books(session, seller_id)


# Удалить продавца (вместе с книгами)
@seller_router.delete("/{seller_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_seller(seller_id: int, session: DBSession):
    seller = await session.get(Seller, seller_id)
    if not seller:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Seller not found")

    await session.delete(seller)
    await session.commit()
    logger.info("Seller deleted", extra={"fields": {"seller.id": seller_id}})
