from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from helpers import make_plan_data, API_PREFIX

async def test_create_plan_contract(client: AsyncClient, test_recipe, auth_headers):
    response = await client.post(f"{API_PREFIX}/plans/", json=make_plan_data(breakfast_recipe_id=test_recipe.id), headers=auth_headers)
    assert response.status_code == 201
    data = response.json()

    required = {"id", "user_id", "week_start", "day_of_week", "recipe_id", "meal_type"}
    for plan in data:
        assert required <= set(plan.keys())
        assert isinstance(plan["id"], int)
        assert isinstance(plan["user_id"], int)
        assert isinstance(plan["week_start"], str)
        assert isinstance(plan["day_of_week"], int)
        assert isinstance(plan["recipe_id"], int)
        assert isinstance(plan["meal_type"], str)

async def test_create_plan_error_contract(client: AsyncClient, auth_headers):
    response = await client.post(f"{API_PREFIX}/plans/", json=make_plan_data(breakfast_recipe_id=999999), headers=auth_headers)
    assert response.status_code == 404
    data = response.json()
    assert "detail" in data
    assert isinstance(data["detail"], str)