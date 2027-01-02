import asyncio
from app.tasks.celery_app import celery_app
from app.core.database import AsyncSessionLocal, engine
from app.services.recurring_transactions import ( process_due_recurring_transactions)

@celery_app.task
def process_due_transactions():
    asyncio.run(_process_due_transactions())


async def _process_due_transactions():
    try:
        async with AsyncSessionLocal() as db:
            await process_due_recurring_transactions(db)
    finally:
        await engine.dispose()