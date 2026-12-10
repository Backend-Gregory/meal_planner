from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from helpers import API_PREFIX

recipe_data = {
        "title": "New Recipe",
        "description": "Description",
        "ingredients": ["a", "b"],
        "instructions": "Instructions",
        "category": "lunch",
        "cooking_time": 15,
        "is_public": False
    }

async def test_create_recipe_invalidates_cache(client: AsyncClient, test_session: AsyncSession, auth_headers):
    response_create1 = await client.post(f"{API_PREFIX}/recipes/", headers=auth_headers, json=recipe_data)
    assert response_create1.status_code == 201

    response_get1 = await client.get(f"{API_PREFIX}/recipes/")
    assert response_get1.status_code == 200

    response_create2 = await client.post(f"{API_PREFIX}/recipes/", headers=auth_headers, json=recipe_data)
    assert response_create2.status_code == 201

    response_get2 = await client.get(f"{API_PREFIX}/recipes/")
    assert response_get2.status_code == 200

    data = response_get2.json()
    assert len(data) == 2

async def test_cache_key_differs_for_filters(client: AsyncClient, test_session: AsyncSession, auth_headers):
    response_create1 = await client.post(f"{API_PREFIX}/recipes/", headers=auth_headers, json=recipe_data)
    assert response_create1.status_code == 201

    recipe_data2 = {**recipe_data, "category": "breakfast"}
    response_create2 = await client.post(f"{API_PREFIX}/recipes/", headers=auth_headers, json=recipe_data2)
    assert response_create2.status_code == 201

    await client.get(f"{API_PREFIX}/recipes/")

    response1 = await client.get(f"{API_PREFIX}/recipes/?category=lunch")
    assert response1.status_code == 200

    data1 = response1.json()
    assert len(data1) == 1
    assert data1[0]["category"] == "lunch"

    response2 = await client.get(f"{API_PREFIX}/recipes/?category=breakfast")
    assert response2.status_code == 200

    data2 = response2.json()
    assert len(data2) == 1
    assert data2[0]["category"] == "breakfast"