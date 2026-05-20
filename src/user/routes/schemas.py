from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

class CreateUserRequest(BaseModel):
    email: str
    name: str


class CreateUserResponse(BaseModel):
    id: UUID
    name: str
    email: str
    created_at: datetime
    updated_at: datetime

class RetrieveUserResponse(BaseModel):
    id: UUID
    email: str
    name: str
    created_at: datetime
    updated_at: datetime

class ListUsersResponseItem(BaseModel):
    id: UUID
    name: str
    email: str
    created_at: datetime
    updated_at: datetime


class ListUsersResponse(BaseModel):
    count: int
    items: list[ListUsersResponseItem]

class UpdateUserRequest(BaseModel):
    email: str
    name: str


class UpdateUserResponse(BaseModel):
    id: UUID
    email: str
    name: str
    created_at: datetime
    updated_at: datetime    
