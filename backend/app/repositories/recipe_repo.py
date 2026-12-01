from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models import Recipe

async def get_recipe_by_id(recipe_id, session: AsyncSession, with_user=True):
    query = select(Recipe).where(Recipe.id == recipe_id)

    if with_user:
        query = query.options(selectinload(Recipe.user))

    res = await session.execute(query)
    recipe = res.scalar_one_or_none()
    return recipe

async def list_with_filters(skip, limit, category, search, session: AsyncSession):
    query = select(Recipe).options(selectinload(Recipe.user))
    
    if category:
        query = query.where(Recipe.category == category)
    if search:
        query = query.where(Recipe.title.ilike(f"%{search}%"))
    
    query = query.order_by(Recipe.id.desc())
    query = query.offset(skip).limit(limit)
    
    res = await session.execute(query)
    recipes = res.scalars().all()

    return recipes

async def create_recipe(new_recipe, session: AsyncSession):
    session.add(new_recipe)
    return new_recipe

async def update_recipe(recipe, update_data):
    for key, value in update_data.items():
        setattr(recipe, key, value)
    return recipe

async def delete_recipe(recipe, session: AsyncSession):
    await session.delete(recipe)