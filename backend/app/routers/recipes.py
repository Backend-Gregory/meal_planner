from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.models import Recipe, User
from app.schemas import RecipeCreate, RecipeResponse, RecipeUpdate
from app.dependencies import get_current_user
from app.repositories import recipe_repo
from app import redis_client
import json

router = APIRouter(prefix="/recipes", tags=["recipes"])

@router.post('/', status_code=201, response_model=RecipeResponse)
async def create_recipe(
    recipe: RecipeCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    user_id = current_user.id
    new_recipe = Recipe(
        user_id=user_id, title=recipe.title, description=recipe.description,
        ingredients=recipe.ingredients, instructions=recipe.instructions, category=recipe.category,
        cooking_time=recipe.cooking_time
)
    new_recipe = await recipe_repo.create_recipe(new_recipe, session)
    await session.commit()
    await redis_client.redis_client.incr("recipes:version")
    return RecipeResponse.model_validate(new_recipe)

@router.get('/', response_model=list[RecipeResponse])
async def get_recipes(
    skip: int = 0,
    limit: int = 12,
    category: str | None = None,
    search: str | None = None,
    session: AsyncSession = Depends(get_session)
):
    version = await redis_client.redis_client.get("recipes:version") or "0"
    key = f"recipes:v{version}:skip={skip}:limit={limit}:category={category or 'all'}:search={search or 'none'}"
    cached = await redis_client.redis_client.get(key)
    if cached:
        return [RecipeResponse.model_validate(recipe) for recipe in json.loads(cached)]
    
    recipes = await recipe_repo.list_with_filters(skip, limit, category, search, session)
    recipes_response = [RecipeResponse.model_validate(r) for r in recipes]
    await redis_client.redis_client.set(key, json.dumps([r.model_dump() for r in recipes_response]), ex=300)

    return recipes_response

@router.get('/{recipe_id}', response_model=RecipeResponse)
async def get_recipe(recipe_id: int, session: AsyncSession = Depends(get_session)):
    recipe = await recipe_repo.get_recipe_by_id(recipe_id, session)

    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    return RecipeResponse.model_validate(recipe)

@router.patch('/{recipe_id}', response_model=RecipeResponse)
async def update_recipe(
    recipe_id: int,
    recipe_data: RecipeUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    recipe = await recipe_repo.get_recipe_by_id(recipe_id, session)

    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    is_author = current_user.id == recipe.user_id

    if not is_author:
        raise HTTPException(status_code=403, detail="You are not the author of this recipe")
    
    update_data = recipe_data.model_dump(exclude_unset=True)
    recipe = await recipe_repo.update_recipe(recipe, update_data)

    await session.commit()
    await redis_client.redis_client.incr("recipes:version")
    return RecipeResponse.model_validate(recipe)

@router.delete('/{recipe_id}', status_code=204)
async def delete_recipe(
    recipe_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    recipe = await recipe_repo.get_recipe_by_id(recipe_id, session, with_user=False)

    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    is_author = current_user.id == recipe.user_id

    if not is_author:
        raise HTTPException(status_code=403, detail="You are not the author of this recipe")
    
    await recipe_repo.delete_recipe(recipe, session)
    await session.commit()
    await redis_client.redis_client.incr("recipes:version")