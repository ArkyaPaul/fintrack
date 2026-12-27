from celery import shared_task # type: ignore
from app.core.database import AsyncSessionLocal
from app.services.recurring_transactions import (process_due_recurring_transactions)


@shared_task(
    name="app.tasks.recurring.process_due_transactions",
)
def process_due_transactions():

    db = AsyncSessionLocal()

    try:
        process_due_recurring_transactions(db)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()