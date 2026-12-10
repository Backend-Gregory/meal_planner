from httpx import AsyncClient
from app.models import Recipe
from sqlalchemy.ext.asyncio import AsyncSession
from helpers import assert_recipe_fields, API_PREFIX
import pytest

recipe_data = {
        "title": "New Recipe",
        "description": "Description",
        "ingredients": ["a", "b"],
        "instructions": "Instructions",
        "category": "lunch",
        "cooking_time": 15,
        "is_public": False
    }

async def test_create_recipe_success(client: AsyncClient, auth_headers, test_user):
    response = await client.post(f"{API_PREFIX}/recipes/", headers=auth_headers, json=recipe_data)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "New Recipe"
    assert data["description"] == "Description"
    assert data["ingredients"] == ["a", "b"]
    assert data["instructions"] == "Instructions"
    assert data["category"] == "lunch"
    assert data["cooking_time"] == 15
    assert "id" in data
    assert data["user_id"] == test_user.id
    assert data["is_public"] is False

async def test_create_recipe_no_token(client: AsyncClient):
    response = await client.post(f"{API_PREFIX}/recipes/", json=recipe_data)
    assert response.status_code == 401

@pytest.mark.parametrize("payload", [
    pytest.param(
        {"title": "", "description": "Description", "ingredients": ["a", "b"], "instructions": "Instructions", "category": "lunch", "cooking_time": 15},
        id="empty_title"
    ),
    pytest.param(
        {"title": "New Recipe", "description": "Description", "ingredients": [], "instructions": "Instructions", "category": "lunch", "cooking_time": 15},
        id="empty_ingredients"
    ),
    pytest.param(
        {"title": "New Recipe", "description": "Description", "ingredients": ["a", "b"], "instructions": "", "category": "lunch", "cooking_time": 15},
        id="empty_instructions"
    ),
    pytest.param(
        {"title": "New Recipe", "description": "Description", "ingredients": ["a", "b"], "instructions": "Instructions", "category": "lunch", "cooking_time": 0},
        id="empty_cooking_time"
    ),
    pytest.param(
        {"title": "New Recipe", "description": "Description", "ingredients": ["a", "b"], "instructions": "Instructions", "category": "", "cooking_time": 15},
        id="empty_category"
    )
])
async def test_create_recipe_invalid_data(client: AsyncClient, auth_headers, payload):
    response = await client.post(f"{API_PREFIX}/recipes/", headers=auth_headers, json=payload)
    assert response.status_code == 422

async def test_get_recipes_empty(client: AsyncClient):
    response = await client.get(f"{API_PREFIX}/recipes/")
    assert response.status_code == 200
    assert response.json() == []

async def test_get_recipes_with_data(client: AsyncClient, test_recipe):
    response = await client.get(f"{API_PREFIX}/recipes/")
    assert response.status_code == 200
    assert len(response.json()) == 1

async def test_get_recipes_pagination(client: AsyncClient, test_user, test_session: AsyncSession, create_recipe):
    recipe_ids = []
    for i in range(5):
        recipe = await create_recipe()
        recipe_ids.append(recipe.id)
    await test_session.commit()

    response1 = await client.get(f"{API_PREFIX}/recipes/?limit=2")
    response2 = await client.get(f"{API_PREFIX}/recipes/?skip=2&limit=2")
    response3 = await client.get(f"{API_PREFIX}/recipes/?skip=10")

    assert response1.status_code == 200
    ids1 = [r["id"] for r in response1.json()]
    assert ids1 == [recipe_ids[4], recipe_ids[3]]

    assert response2.status_code == 200
    ids2 = [r["id"] for r in response2.json()]
    assert ids2 == [recipe_ids[2], recipe_ids[1]]

    assert response3.status_code == 200
    assert response3.json() == []

@pytest.mark.parametrize("category, expected_count", [
    ("breakfast", 2),
    ("lunch", 1),
    ("nonexistent", 0)
])
async def test_filter_by_category(client: AsyncClient, category, test_session: AsyncSession, test_user, expected_count, create_recipe):
    await create_recipe(category="breakfast")
    await create_recipe(category="breakfast")
    await create_recipe(category="lunch")

    response = await client.get(f"{API_PREFIX}/recipes/?category={category}")
    assert response.status_code == 200
    assert len(response.json()) == expected_count

@pytest.mark.parametrize("search, expected_count", [
    ("test", 2),
    ("TEST", 2),
    ("nonexistent", 0)
])
async def test_search_by_title(client: AsyncClient, test_session: AsyncSession, test_user, create_recipe, search, expected_count):
    await create_recipe(title="test1")
    await create_recipe(title="Test2")
    await create_recipe(title="other")
    await test_session.commit()
    response = await client.get(f"{API_PREFIX}/recipes/?search={search}")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == expected_count

    if expected_count > 0:
        for recipe in data:
            assert search.lower() in recipe["title"].lower()

async def test_get_recipe_success(client: AsyncClient, test_recipe):
    response = await client.get(f"{API_PREFIX}/recipes/{test_recipe.id}")
    assert response.status_code == 200
    data = response.json()
    assert_recipe_fields(data, test_recipe)

async def test_get_recipe_not_found(client: AsyncClient, test_recipe):
    response = await client.get(f"{API_PREFIX}/recipes/{2}")
    assert response.status_code == 404

async def test_update_recipe_success(client: AsyncClient, test_recipe, auth_headers):
    response = await client.patch(f"{API_PREFIX}/recipes/{test_recipe.id}", headers=auth_headers, json=recipe_data)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_recipe.id
    assert data["user_id"] == test_recipe.user_id
    assert data["title"] == recipe_data["title"]
    assert data["description"] == recipe_data["description"]
    assert data["ingredients"] == recipe_data["ingredients"]
    assert data["instructions"] == recipe_data["instructions"]
    assert data["category"] == recipe_data["category"]
    assert data["cooking_time"] == recipe_data["cooking_time"]
    assert data["is_public"] == recipe_data["is_public"]

async def test_update_recipe_foreign(client: AsyncClient, test_recipe, auth_second_headers):
    response = await client.patch(f"{API_PREFIX}/recipes/{test_recipe.id}", headers=auth_second_headers, json=recipe_data)
    assert response.status_code == 403

async def test_update_recipe_not_found(client: AsyncClient, auth_headers):
    response = await client.patch(f"{API_PREFIX}/recipes/1", headers=auth_headers, json=recipe_data)
    assert response.status_code == 404

async def test_update_recipe_no_token(client: AsyncClient, test_recipe):
    response = await client.patch(f"{API_PREFIX}/recipes/{test_recipe.id}", json=recipe_data)
    assert response.status_code == 401

async def test_update_recipe_partial(client: AsyncClient, test_recipe, auth_headers):
    new_title = "New Recipe"
    update_recipe_data = {
        "title": new_title
    }

    response = await client.patch(f"{API_PREFIX}/recipes/{test_recipe.id}", json=update_recipe_data, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()

    test_recipe.title = new_title
    assert_recipe_fields(data, test_recipe)

async def test_delete_recipe_success(client: AsyncClient, test_recipe, auth_headers):
    delete_response = await client.delete(f"{API_PREFIX}/recipes/{test_recipe.id}", headers=auth_headers)
    assert delete_response.status_code == 204

    get_response = await client.get(f"{API_PREFIX}recipes/{test_recipe.id}")
    assert get_response.status_code == 404

async def test_delete_recipe_foreign(client: AsyncClient, test_recipe, auth_second_headers):
    response = await client.delete(f"{API_PREFIX}/recipes/{test_recipe.id}", headers=auth_second_headers)
    assert response.status_code == 403

async def test_delete_recipe_not_found(client: AsyncClient, auth_headers):
    response = await client.delete(f"{API_PREFIX}/recipes/1", headers=auth_headers)
    assert response.status_code == 404

async def test_delete_recipe_no_token(client: AsyncClient, test_recipe):
    response = await client.delete(f"{API_PREFIX}/recipes/{test_recipe.id}")
    assert response.status_code == 401