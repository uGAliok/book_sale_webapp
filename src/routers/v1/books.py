import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing_extensions import Annotated

from src.configurations import get_async_session
from src.metrics import BOOK_PAGES, BOOKS_DELISTED, BOOKS_LISTED, OPERATIONS_REJECTED
from src.models.books import Book
from src.models.sellers import Seller
from src.schemas import IncomingBook, ReturnedAllbooks, ReturnedBook

logger = logging.getLogger(__name__)

books_router = APIRouter(tags=["books"], prefix="/books")

# CRUD - Create, Read, Update, Delete

DBSession = Annotated[AsyncSession, Depends(get_async_session)]


async def _ensure_seller_exists(session: AsyncSession, seller_id: int, operation: str) -> None:
    seller = await session.get(Seller, seller_id)
    if not seller:
        OPERATIONS_REJECTED.labels(operation, "seller_not_found").inc()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Seller with id {seller_id} not found")


# Ручка для создания записи о книге в БД. Возвращает созданную книгу.
@books_router.post("/", response_model=ReturnedBook, status_code=status.HTTP_201_CREATED)
async def create_book(book: IncomingBook, session: DBSession):
    await _ensure_seller_exists(session, book.seller_id, "create_book")

    new_book = Book(title=book.title, author=book.author, year=book.year, pages=book.pages, seller_id=book.seller_id)

    session.add(new_book)
    await session.commit()
    await session.refresh(new_book)
    BOOKS_LISTED.inc()
    BOOK_PAGES.observe(new_book.pages)
    logger.info("Book created", extra={"fields": {"book.id": new_book.id}})
    return new_book


# Ручка, возвращающая все книги
@books_router.get("/", response_model=ReturnedAllbooks)
async def get_all_books(session: DBSession):
    result = await session.execute(select(Book).order_by(Book.id))
    return {"books": result.scalars().all()}


# Ручка для получения книги по ее ИД
@books_router.get("/{book_id}", response_model=ReturnedBook)
async def get_book(book_id: int, session: DBSession):
    book = await session.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")

    return book


# Ручка для удаления книги
@books_router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_book(book_id: int, session: DBSession):
    book = await session.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")

    await session.delete(book)
    await session.commit()
    BOOKS_DELISTED.inc()
    logger.info("Book deleted", extra={"fields": {"book.id": book_id}})


# Ручка для обновления данных о книге (полная замена полей)
@books_router.put("/{book_id}", response_model=ReturnedBook)
async def update_book(book_id: int, new_book_data: IncomingBook, session: DBSession):
    book = await session.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")

    await _ensure_seller_exists(session, new_book_data.seller_id, "update_book")

    book.title = new_book_data.title
    book.author = new_book_data.author
    book.year = new_book_data.year
    book.pages = new_book_data.pages
    book.seller_id = new_book_data.seller_id

    await session.commit()
    await session.refresh(book)
    logger.info("Book updated", extra={"fields": {"book.id": book_id}})
    return book
