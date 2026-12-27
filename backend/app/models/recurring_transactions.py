from datetime import date
from decimal import Decimal
from app.models.base import Base, TimestampMixin, UUIDMixin
from sqlalchemy.orm import Mapped, mapped_column, relationship  # type: ignore
from sqlalchemy import ( Boolean, Integer, Date, CheckConstraint, ForeignKey, Numeric, String, Uuid) # type: ignore
import uuid

class RecurringTransaction(TimestampMixin, UUIDMixin, Base):
    __tablename__ = "recurring_transactions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    type: Mapped[str] = mapped_column(
        String(10),
        nullable=False
    )

    frequency: Mapped[str] = mapped_column(
        String(20),
        default="monthly",
        nullable=False
    )

    interval: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    next_due_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True
    )

    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    description: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    user: Mapped["User"] = relationship() # pyright: ignore[reportUndefinedVariable] # noqa: F821
    category: Mapped["Category"] = relationship(lazy="selectin") # pyright: ignore[reportUndefinedVariable] # noqa: F821

    __table_args__ = (
        CheckConstraint("amount > 0", name="valid_recurring_amount"),
        CheckConstraint(
            "type IN ('income', 'expense')",
            name="valid_recurring_type"
        ),
        CheckConstraint("interval > 0", name="valid_interval"),
    )