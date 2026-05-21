from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_async_db_session
from src.user.routes import schemas
from src.user.services.user import (
    create_user_service,
    list_users_service,
    retrieve_user_service,
    update_user_service,
)

# /api/v1/user
router = APIRouter()


@router.post("", summary="Create a new user")
async def create_user(
    db: Annotated[AsyncSession, Depends(get_async_db_session)],
    request_data: schemas.CreateUserRequest,
) -> schemas.CreateUserResponse:
    return await create_user_service(
        db,
        request_data=request_data,
    )
  
@router.get("/{user_id}", summary="Retrieve a user")
async def retrieve_user(
    db: Annotated[AsyncSession, Depends(get_async_db_session)],
    user_id: UUID,
) -> schemas.RetrieveUserResponse:
    return await retrieve_user_service(db, user_id=user_id)

@router.get("", summary="List all users")
async def list_users(
    db: Annotated[AsyncSession, Depends(get_async_db_session)],
) -> schemas.ListUsersResponse:
    return await list_users_service(db)

@router.put("/{user_id}", summary="Update a user")
async def update_user(
    db: Annotated[AsyncSession, Depends(get_async_db_session)],
    user_id: UUID,
    request_data: schemas.UpdateUserRequest,
) -> schemas.UpdateUserResponse:
    return await update_user_service(db, user_id=user_id, request_data=request_data)

# @router.delete("/{user_id}", summary="Delete a user", status_code=204)
# async def delete_user(
#     db: Annotated[AsyncSession, Depends(get_async_db_session)],
#     user_id: int,
# ) -> None:
#     stmt = select(models.User).where(
#         models.User.id == user_id,
#         models.User.deleted_at.is_(None),
#     )
#     user = (await db.execute(stmt)).scalar()
#     if user is None:
#         raise HTTPException(status_code=404, detail="User not found")

#     user.deleted_at = func.now()
#     await db.commit()
#     await db.refresh(user)
#     return None
