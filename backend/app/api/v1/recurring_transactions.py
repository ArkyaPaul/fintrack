from datetime import date
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from app.models.category import Category
from app.services.recurring_transactions import get_next_due_date
from sqlalchemy import or_, select # type: ignore
from sqlalchemy.ext.asyncio import AsyncSession # type: ignore
from sqlalchemy.orm import selectinload # type: ignore
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.recurring_transactions import RecurringTransaction
from app.models.user import User
from app.schemas.recurring_transaction import RecurringTransactionCreate, RecurringTransactionResponse, RecurringTransactionUpdate


router = APIRouter(prefix="/recurring_transactions", tags=["recurring_transactions"])

@router.post(
    "",
    response_model=RecurringTransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a recurring transaction",
)
async def create_transaction(
    recurring_transaction_in: RecurringTransactionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RecurringTransaction:

    query = select(Category).where(
        Category.id == recurring_transaction_in.category_id,
        or_(
            Category.user_id == current_user.id,
            Category.user_id.is_(None),
        ),
    )

    result = await db.execute(query)
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    if recurring_transaction_in.type != category.type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid category type.",
        )


    recurring_transaction = RecurringTransaction(
        user_id=current_user.id,
        start_date=recurring_transaction_in.start_date,
        next_due_date=recurring_transaction_in.start_date,
        **recurring_transaction_in.model_dump(exclude={"start_date"}),
    )

    db.add(recurring_transaction)
    await db.commit()

    # Load the relationship before returning the response.
    result = await db.execute(
        select(RecurringTransaction)
        .options(selectinload(RecurringTransaction.category))
        .where(
            RecurringTransaction.id == recurring_transaction.id,
            RecurringTransaction.user_id == current_user.id,
        )
    )

    return result.scalar_one()

@router.get(
    "/{recurrence_transaction_id}",
    response_model=RecurringTransactionResponse,
    summary="Get a recurring transaction",
)
async def get_transaction(
    recurrence_transaction_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RecurringTransaction:

    query = (
        select(RecurringTransaction)
        .options(selectinload(RecurringTransaction.category))
        .where(
            RecurringTransaction.user_id == current_user.id,
            RecurringTransaction.id == recurrence_transaction_id,
        )
    )

    result = await db.execute(query)
    recurrence_transaction = result.scalar_one_or_none()

    if not recurrence_transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recurring transaction not found.",
        )

    return recurrence_transaction

@router.patch(
    "/{recurrence_transaction_id}",
    response_model=RecurringTransactionResponse,
    summary="Update a recurring transaction",
)
async def update_transaction(
    transaction_in: RecurringTransactionUpdate,
    recurrence_transaction_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RecurringTransaction:

    query = (
        select(RecurringTransaction)
        .options(selectinload(RecurringTransaction.category))
        .where(
            RecurringTransaction.user_id == current_user.id,
            RecurringTransaction.id == recurrence_transaction_id,
        )
    )

    result = await db.execute(query)
    recurrence_transaction = result.scalar_one_or_none()

    if not recurrence_transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recurring transaction not found.",
        )

    update_data = transaction_in.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update.",
        )

    # Validate category if supplied.
    if "category_id" in update_data:
        target_category_id = update_data["category_id"]

        if target_category_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Category ID cannot be null.",
            )

        category_query = select(Category).where(
            Category.id == target_category_id,
            or_(
                Category.user_id == current_user.id,
                Category.user_id.is_(None),
            ),
        )

        category_result = await db.execute(category_query)
        category = category_result.scalar_one_or_none()

        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found.",
            )

        if category.type != recurrence_transaction.type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid category type.",
            )

    # Determine updated recurrence settings.
    target_frequency = update_data.get( "frequency", recurrence_transaction.frequency,)
    target_interval = update_data.get( "interval", recurrence_transaction.interval, )
    target_end_date = update_data.get( "end_date", recurrence_transaction.end_date, )
    target_next_due_date = recurrence_transaction.next_due_date

    # Recalculate next due date if recurrence settings change.
    if "frequency" in update_data or "interval" in update_data:

        target_next_due_date = get_next_due_date( date.today(), target_frequency, target_interval, )

        if not target_next_due_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid frequency or interval.",
            )

    # Validate end date.
    if target_end_date is not None:
        if target_end_date < date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="End date cannot be in the past.",
            )

        if target_end_date < target_next_due_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="End date cannot be earlier than the next due date.",
            )

    # Apply updates.
    for field, value in update_data.items():
        setattr(recurrence_transaction, field, value)

    recurrence_transaction.next_due_date = target_next_due_date

    await db.commit()

    # Reload category relationship.
    refreshed_query = (
        select(RecurringTransaction)
        .options(selectinload(RecurringTransaction.category))
        .where(
            RecurringTransaction.id == recurrence_transaction_id,
            RecurringTransaction.user_id == current_user.id,
        )
    )

    refreshed_result = await db.execute(refreshed_query)

    return refreshed_result.scalar_one()