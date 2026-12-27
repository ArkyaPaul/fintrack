
"""add recurring transactions

Revision ID: 8e27b0583e9a
Revises: dbc5fafacc67
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8e27b0583e9a"
down_revision: Union[str, Sequence[str], None] = "dbc5fafacc67"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "recurring_transactions",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("type", sa.String(10), nullable=False),
        sa.Column("frequency", sa.String(20), nullable=False),
        sa.Column("interval", sa.Integer(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("next_due_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("description", sa.String(255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "id",
            sa.Uuid(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "amount > 0",
            name="valid_recurring_amount",
        ),
        sa.CheckConstraint(
            "type IN ('income', 'expense')",
            name="valid_recurring_type",
        ),
        sa.CheckConstraint(
            '"interval" > 0',
            name="valid_interval",
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_recurring_transactions_user_id",
        "recurring_transactions",
        ["user_id"],
    )

    op.create_index(
        "ix_recurring_transactions_next_due_date",
        "recurring_transactions",
        ["next_due_date"],
    )

    op.add_column(
        "transactions",
        sa.Column(
            "recurring_transaction_id",
            sa.Uuid(),
            nullable=True,
        ),
    )

    op.add_column(
        "transactions",
        sa.Column(
            "recurrence_due_date",
            sa.Date(),
            nullable=True,
        ),
    )

    op.create_foreign_key(
        "transactions_recurring_transaction_id_fkey",
        "transactions",
        "recurring_transactions",
        ["recurring_transaction_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_unique_constraint(
        "uq_recurring_transaction_occurrence",
        "transactions",
        ["recurring_transaction_id", "recurrence_due_date"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_recurring_transaction_occurrence",
        "transactions",
        type_="unique",
    )

    op.drop_constraint(
        "transactions_recurring_transaction_id_fkey",
        "transactions",
        type_="foreignkey",
    )

    op.drop_column("transactions", "recurrence_due_date")
    op.drop_column("transactions", "recurring_transaction_id")

    op.drop_index(
        "ix_recurring_transactions_next_due_date",
        table_name="recurring_transactions",
    )

    op.drop_index(
        "ix_recurring_transactions_user_id",
        table_name="recurring_transactions",
    )

    op.drop_table("recurring_transactions")
