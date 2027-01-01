
import uuid

import pytest
from httpx import AsyncClient # type: ignore


@pytest.mark.asyncio
async def test_recurring_transaction_creation(auth_client: AsyncClient):
    # 1. Arrange: Create an expense category
    category_response = await auth_client.post(
        "/api/v1/categories",
        json={
            "name": "Monthly Rent",
            "type": "expense",
            "color": "#0250D8",
            "icon": "Home",
        },
    )

    assert category_response.status_code == 201
    category_id = category_response.json()["id"]

    # 2. Act: Create recurring transaction
    recurring_payload = {
        "category_id": category_id,
        "amount": "15000.00",
        "type": "expense",
        "description": "Monthly house rent",
        "frequency": "monthly",
        "interval": 1,
        "start_date": "2027-02-01",
        "end_date": "2027-12-31",
    }

    response = await auth_client.post(
        "/api/v1/recurring_transactions",
        json=recurring_payload,
    )

    # 3. Assert
    assert response.status_code == 201

    recurring = response.json()

    assert recurring["amount"] == "15000.00"
    assert recurring["type"] == "expense"
    assert recurring["frequency"] == "monthly"
    assert recurring["interval"] == 1
    assert recurring["start_date"] == "2027-02-01T00:00:00"
    assert recurring["next_due_date"] == "2027-02-01"
    assert recurring["end_date"] == "2027-12-31"
    assert recurring["category_id"] == category_id


@pytest.mark.asyncio
async def test_recurring_transaction_rejects_invalid_category_type(
    auth_client: AsyncClient,
):
    # 1. Arrange: Create an income category
    category_response = await auth_client.post(
        "/api/v1/categories",
        json={
            "name": "Salary",
            "type": "income",
            "color": "#16A34A",
            "icon": "Wallet",
        },
    )

    assert category_response.status_code == 201
    category_id = category_response.json()["id"]

    # 2. Act: Try creating an expense recurrence using an income category
    recurring_payload = {
        "category_id": category_id,
        "amount": "5000.00",
        "type": "expense",
        "description": "Monthly expense",
        "frequency": "monthly",
        "interval": 1,
        "start_date": "2027-02-01",
        "end_date": "2027-12-31",
    }

    response = await auth_client.post(
        "/api/v1/recurring_transactions",
        json=recurring_payload,
    )

    # 3. Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid category type."


@pytest.mark.asyncio
async def test_get_recurring_transaction(auth_client: AsyncClient):
    # 1. Arrange: Create category
    category_response = await auth_client.post(
        "/api/v1/categories",
        json={
            "name": "Internet Bill",
            "type": "expense",
            "color": "#0250D8",
            "icon": "Wifi",
        },
    )

    assert category_response.status_code == 201
    category_id = category_response.json()["id"]

    # 2. Create recurring transaction
    recurring_response = await auth_client.post(
        "/api/v1/recurring_transactions",
        json={
            "category_id": category_id,
            "amount": "999.00",
            "type": "expense",
            "description": "Monthly internet bill",
            "frequency": "monthly",
            "interval": 1,
            "start_date": "2027-02-01",
            "end_date": "2027-12-31",
        },
    )

    assert recurring_response.status_code == 201
    recurring_id = recurring_response.json()["id"]

    # 3. Act: Fetch recurring transaction
    response = await auth_client.get(
        f"/api/v1/recurring_transactions/{recurring_id}"
    )

    # 4. Assert
    assert response.status_code == 200

    recurring = response.json()

    assert recurring["id"] == recurring_id
    assert recurring["amount"] == "999.00"
    assert recurring["description"] == "Monthly internet bill"
    assert recurring["frequency"] == "monthly"


@pytest.mark.asyncio
async def test_update_recurring_transaction(auth_client: AsyncClient):
    # 1. Arrange: Create category
    category_response = await auth_client.post(
        "/api/v1/categories",
        json={
            "name": "Netflix",
            "type": "expense",
            "color": "#EF4444",
            "icon": "Tv",
        },
    )

    assert category_response.status_code == 201
    category_id = category_response.json()["id"]

    # 2. Create recurring transaction
    recurring_response = await auth_client.post(
        "/api/v1/recurring_transactions",
        json={
            "category_id": category_id,
            "amount": "500.00",
            "type": "expense",
            "description": "Netflix subscription",
            "frequency": "monthly",
            "interval": 1,
            "start_date": "2027-02-01",
            "end_date": "2027-12-31",
        },
    )

    assert recurring_response.status_code == 201
    recurring_id = recurring_response.json()["id"]

    # 3. Act: Update amount and description
    update_response = await auth_client.patch(
        f"/api/v1/recurring_transactions/{recurring_id}",
        json={
            "amount": "650.00",
            "description": "Updated Netflix subscription",
        },
    )

    # 4. Assert
    assert update_response.status_code == 200

    updated_recurring = update_response.json()

    assert updated_recurring["id"] == recurring_id
    assert updated_recurring["amount"] == "650.00"
    assert updated_recurring["description"] == "Updated Netflix subscription"
    assert updated_recurring["frequency"] == "monthly"


@pytest.mark.asyncio
async def test_update_recurring_transaction_rejects_empty_payload(
    auth_client: AsyncClient,
):
    # 1. Arrange: Create category
    category_response = await auth_client.post(
        "/api/v1/categories",
        json={
            "name": "Gym Membership",
            "type": "expense",
            "color": "#0250D8",
            "icon": "Dumbbell",
        },
    )

    assert category_response.status_code == 201
    category_id = category_response.json()["id"]

    # 2. Create recurring transaction
    recurring_response = await auth_client.post(
        "/api/v1/recurring_transactions",
        json={
            "category_id": category_id,
            "amount": "1200.00",
            "type": "expense",
            "description": "Monthly gym membership",
            "frequency": "monthly",
            "interval": 1,
            "start_date": "2027-02-01",
            "end_date": "2027-12-31",
        },
    )

    assert recurring_response.status_code == 201
    recurring_id = recurring_response.json()["id"]

    # 3. Act: Send an empty PATCH request
    response = await auth_client.patch(
        f"/api/v1/recurring_transactions/{recurring_id}",
        json={},
    )

    # 4. Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "No fields provided for update."


@pytest.mark.asyncio
async def test_get_nonexistent_recurring_transaction(auth_client: AsyncClient):
    # 1. Act: Request a recurring transaction that doesn't exist
    recurring_id = uuid.uuid4()

    response = await auth_client.get(
        f"/api/v1/recurring_transactions/{recurring_id}"
    )

    # 2. Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Recurring transaction not found."
