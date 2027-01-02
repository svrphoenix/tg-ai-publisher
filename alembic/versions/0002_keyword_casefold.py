"""add case-insensitive keyword uniqueness

Revision ID: 0002
Revises: 0001
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    connection = op.get_bind()
    rows = connection.execute(sa.text("SELECT id, word FROM keywords")).all()
    normalized_words: dict[str, int] = {}
    collisions: list[tuple[int, int, str]] = []
    for keyword_id, word in rows:
        normalized_word = word.casefold()
        previous_id = normalized_words.get(normalized_word)
        if previous_id is not None:
            collisions.append((previous_id, keyword_id, word))
        else:
            normalized_words[normalized_word] = keyword_id

    if collisions:
        raise RuntimeError(
            "Cannot add case-insensitive keyword uniqueness; existing keywords "
            f"collide after Unicode casefold: {collisions}"
        )

    op.add_column(
        "keywords",
        sa.Column("normalized_word", sa.String(length=300), nullable=True),
    )
    for keyword_id, word in rows:
        connection.execute(
            sa.text("UPDATE keywords SET normalized_word = :normalized_word WHERE id = :id"),
            {"normalized_word": word.casefold(), "id": keyword_id},
        )

    with op.batch_alter_table("keywords") as batch_op:
        batch_op.alter_column(
            "normalized_word",
            existing_type=sa.String(length=300),
            nullable=False,
        )
        batch_op.create_unique_constraint(
            "uq_keywords_normalized_word", ["normalized_word"]
        )


def downgrade() -> None:
    with op.batch_alter_table("keywords") as batch_op:
        batch_op.drop_constraint("uq_keywords_normalized_word", type_="unique")
        batch_op.drop_column("normalized_word")