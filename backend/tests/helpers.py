from sqlalchemy.ext.asyncio import AsyncSession
from httpx import AsyncClient
from app.models import User

API_PREFIX = "/api/v1"

def assert_recipe_fields(data: dict, recipe):
    assert data["id"] == recipe.id
    assert data["title"] == recipe.title
    assert data["description"] == recipe.description
    assert data["ingredients"] == recipe.ingredients
    assert data["instructions"] == recipe.instructions
    assert data["category"] == recipe.category
    assert data["cooking_time"] == recipe.cooking_time
    assert data["user_id"] == recipe.user_id
    assert data["is_public"] == recipe.is_public

def assert_plan_fields(data: dict, plan):
    assert data["id"] == plan.id
    assert data["user_id"] == plan.user_id
    assert data["week_start"] == plan.week_start.isoformat()
    assert data["day_of_week"] == plan.day_of_week
    assert data["recipe_id"] == plan.recipe_id
    assert data["meal_type"] == plan.meal_type

def assert_shopping_item_fields(data: dict, shopping_item):
    assert data["id"] == shopping_item.id
    assert data["ingredient"] == shopping_item.ingredient
    assert data["quantity"] == shopping_item.quantity
    assert data["purchased"] == shopping_item.purchased

async def create_user(test_session: AsyncSession, email, hashed_password, name, is_admin=False):
    user = User(
        email=email,
        hashed_password=hashed_password,
        name=name,
        is_admin=is_admin
    )

    test_session.add(user)
    await test_session.commit()
    await test_session.refresh(user)
    return user

async def create_auth_headers(client: AsyncClient, login_data: dict):
    response = await client.post(f"{API_PREFIX}/auth/login", json=login_data)
    token = response.json()["access_token"]
    
    return {"Authorization": f"Bearer {token}"}

def make_plan_data(
    breakfast_recipe_id=None,
    lunch_recipe_id=None,
    dinner_recipe_id=None,
    day_of_week=0,
    week_start="2025-01-06",
):
    days = []
    for i in range(7):
        if i == day_of_week:
            days.append({
                "day_of_week": i,
                "breakfast_recipe_id": breakfast_recipe_id,
                "lunch_recipe_id": lunch_recipe_id,
                "dinner_recipe_id": dinner_recipe_id,
            })
        else:
            days.append({
                "day_of_week": i,
                "breakfast_recipe_id": None,
                "lunch_recipe_id": None,
                "dinner_recipe_id": None,
            })

    return {"week_start": week_start, "days": days}