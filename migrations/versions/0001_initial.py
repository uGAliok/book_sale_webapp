"""initial: sellers and books
Revision ID: 0001

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None  # первая миграция в цепочке
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sellers_table",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
    )
    op.create_table(
        "books_table",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("author", sa.String(100), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("pages", sa.Integer(), nullable=False),
        sa.Column("seller_id", sa.Integer(), sa.ForeignKey("sellers_table.id", ondelete="CASCADE"), nullable=False),
    )
    # Postgres не создает индекс на внешний ключ сам
    op.create_index("ix_books_table_seller_id", "books_table", ["seller_id"])


def downgrade() -> None:
    # Обратный порядок: сначала таблица с внешним ключом
    op.drop_index("ix_books_table_seller_id", table_name="books_table")
    op.drop_table("books_table")
    op.drop_table("sellers_table")
