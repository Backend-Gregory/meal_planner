from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload
from app.models import Plan, User, Recipe, ShoppingList
from app.schemas import PlanCreate
from datetime import timedelta, date
from collections import Counter
from app.exceptions import ValidationError

async def create_plan(
    plan_data: PlanCreate,
    current_user: User,
    session: AsyncSession
):
    if len(plan_data.days) != 7:
        raise ValidationError(
            status_code=400,
            message="Must have exactly 7 days"
        )

    week_start = plan_data.week_start - timedelta(days=plan_data.week_start.weekday())
    user_id = current_user.id

    new_plans = []
    meal_types = ["breakfast", "lunch", "dinner"]
    for day in plan_data.days:
        for meal_type in meal_types:
            recipe_id = getattr(day, f"{meal_type}_recipe_id")
            if recipe_id:
                recipe = await session.get(Recipe, recipe_id)
                if not recipe:
                    raise ValidationError(
                        status_code=404,
                        message=f"Recipe {recipe_id} not found"
                    )
                plan = Plan(
                    user_id = user_id,
                    week_start = week_start,
                    day_of_week = day.day_of_week,
                    recipe_id = recipe_id,
                    meal_type = meal_type
                )
                new_plans.append(plan)
        
    session.add_all(new_plans)

    await generate_shopping_list(week_start, user_id, session)
    await session.commit()

    return new_plans

async def generate_shopping_list(
    week_start: date,
    user_id: int,
    session: AsyncSession,
):
    await session.execute(
        delete(ShoppingList)
        .where(
            ShoppingList.user_id == user_id,
            ShoppingList.week_start == week_start
        )
    )
    
    res = await session.execute(
        select(Plan)
        .where(
            Plan.week_start == week_start,
            Plan.user_id == user_id
        )
        .options(selectinload(Plan.recipe))
    )
    plans = res.scalars().all()
    
    ingredient_counts = Counter()
    for plan in plans:
        recipe = plan.recipe
        if recipe and recipe.ingredients:
            for ingredient in recipe.ingredients:
                ingredient_counts[ingredient] += 1
    
    shopping_items = []
    for ingredient, count in ingredient_counts.items():
        shopping_items.append(ShoppingList(
            user_id=user_id,
            week_start=week_start,
            ingredient=ingredient,
            quantity=f"{count} шт",
            purchased=False
        ))
    
    if shopping_items:
        session.add_all(shopping_items)