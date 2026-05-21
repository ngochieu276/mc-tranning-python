from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.user import models
from src.user.routes import schemas


async def create_user_service(
    db: AsyncSession,
    *,
    request_data: schemas.CreateUserRequest,
) -> schemas.CreateUserResponse:
    user = models.User(email=request_data.email, name=request_data.name)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return schemas.CreateUserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )

async def retrieve_user_service(
    db: AsyncSession,
    *,
    user_id: UUID,
) -> schemas.RetrieveUserResponse:
    stmt = select(models.User).where(
        models.User.id == user_id,
        models.User.deleted_at.is_(None),
    )
    user = (await db.execute(stmt)).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return schemas.RetrieveUserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


async def list_users_service(db: AsyncSession) -> schemas.ListUsersResponse:
    count_stmt = select(func.count(models.User.id)).where(
        models.User.deleted_at.is_(None),
    )
    count = (await db.execute(count_stmt)).scalar_one() or 0

    stmt = (
        select(models.User)
        .where(
            models.User.deleted_at.is_(None),
        )
        .order_by(models.User.created_at.desc())
    )
    users = (await db.execute(stmt)).scalars().all()
    return schemas.ListUsersResponse(
        count=count,
        items=[
            schemas.ListUsersResponseItem(
                id=user.id,
                email=user.email,
                name=user.name,
                created_at=user.created_at,
                updated_at=user.updated_at,
            )
            for user in users
        ],
    )


async def update_user_service(
    db: AsyncSession,
    *,
    user_id: UUID,
    request_data: schemas.UpdateUserRequest,
) -> schemas.UpdateUserResponse:
    stmt = select(models.User).where(
        models.User.id == user_id,
        models.User.deleted_at.is_(None),
    )
    user = (await db.execute(stmt)).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    user.email = request_data.email
    user.name = request_data.name
    await db.commit()
    await db.refresh(user)
    return schemas.UpdateUserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )
