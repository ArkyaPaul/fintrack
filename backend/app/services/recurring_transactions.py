from datetime import date, timedelta
from dateutil.relativedelta import relativedelta

from sqlalchemy import select # type: ignore
from sqlalchemy.ext.asyncio import AsyncSession # type: ignore

from app.models.transaction import Transaction
from app.models.recurring_transactions import RecurringTransaction


async def process_due_recurring_transactions(db: AsyncSession):
    today = date.today()
    result = await db.execute(select(RecurringTransaction).where(RecurringTransaction.is_active.is_(True), RecurringTransaction.next_due_date <= today))
    recurring_records = result.scalars().all()

    try:
        for row in recurring_records:
            # Process every missed occurrence, not just today's occurrence.
            while row.next_due_date <= today:
                due_date = row.next_due_date
                transaction = Transaction( user_id=row.user_id, category_id=row.category_id, amount=row.amount, type=row.type, recurring_transaction_id=row.id, recurrence_due_date=due_date, description=row.description )
                db.add(transaction)
                # Calculate the next scheduled occurrence.
                next_date = get_next_due_date( due_date, row.frequency, row.interval )
                # Stop recurring transactions after their end date.
                if row.end_date and next_date > row.end_date:
                    row.is_active = False
                    break
                row.next_due_date = next_date
        await db.commit()

    except Exception:
        await db.rollback()
        raise


def get_next_due_date( current_date: date, frequency: str, interval: int) -> date:

    if interval <= 0:
        raise ValueError("Interval must be greater than zero")

    if frequency == "monthly":
        return current_date + relativedelta(months=interval)

    elif frequency == "yearly":
        return current_date + relativedelta(years=interval)

    elif frequency == "weekly":
        return current_date + timedelta(weeks=interval)

    elif frequency == "daily":
        return current_date + timedelta(days=interval)

    raise ValueError(f"Invalid frequency: {frequency}")