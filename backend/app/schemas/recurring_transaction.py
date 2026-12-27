
import uuid
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.schemas.transaction import CategorySummary, TransactionType


RecurrenceFrequency = Literal[
    "daily",
    "weekly",
    "monthly",
    "yearly",
]


class RecurringTransactionBase(BaseModel):
    amount: Decimal = Field(
        ...,
        gt=0,
        max_digits=12,
        decimal_places=2,
        description="Recurring transaction amount",
    )

    type: TransactionType = Field(
        ...,
        description="Flow of funds: income or expense",
    )

    description: str | None = Field(
        default=None,
        max_length=255,
        description="Optional description",
    )

    category_id: uuid.UUID = Field(
        ...,
        description="Target category UUID",
    )

    frequency: RecurrenceFrequency = Field(
        ...,
        description="How frequently the transaction repeats",
    )

    interval: int = Field(
        default=1,
        ge=1,
        le=365,
        description="Repeat every N frequency units",
    )

    next_due_date: date = Field(
        ...,
        description="Date when the next transaction should be generated",
    )

    end_date: date | None = Field(
        default=None,
        description="Optional date after which recurrence stops",
    )

    @field_validator("amount", mode="after")
    @classmethod
    def quantize_amount(cls, value: Decimal) -> Decimal:
        return value.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    @model_validator(mode="after")
    def validate_end_date(self):
        if self.end_date and self.end_date < self.next_due_date:
            raise ValueError(
                "end_date cannot be earlier than next_due_date"
            )
        return self


class RecurringTransactionCreate(BaseModel):
    amount: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    type: TransactionType
    description: str | None = Field(default=None, max_length=255)
    category_id: uuid.UUID
    frequency: RecurrenceFrequency
    interval: int = Field(default=1, ge=1, le=365)
    start_date: date
    end_date: date | None = None


class RecurringTransactionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    amount: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=12,
        decimal_places=2,
    )

    description: str | None = Field(
        default=None,
        max_length=255,
    )

    category_id: uuid.UUID | None = None

    frequency: RecurrenceFrequency | None = None

    interval: int | None = Field(
        default=None,
        ge=1,
        le=365,
    )

    end_date: date | None = None

    is_active: bool | None = None

    @field_validator("amount", mode="after")
    @classmethod
    def quantize_amount(cls, value: Decimal | None):
        if value is None:
            return value

        return value.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )


class RecurringTransactionResponse(RecurringTransactionBase):
    id: uuid.UUID
    user_id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    start_date: datetime
    category: CategorySummary | None = None

    model_config = ConfigDict(from_attributes=True)


class RecurringTransactionFilterParams(BaseModel):
    category_id: uuid.UUID | None = None

    type: TransactionType | None = None

    frequency: RecurrenceFrequency | None = None

    is_active: bool | None = None

    start_date: date | None = None

    end_date: date | None = None

    limit: int = Field(
        default=20,
        ge=1,
        le=100,
    )

    offset: int = Field(
        default=0,
        ge=0,
    )
