from fastapi import FastAPI, APIRouter

from src.user.routes.user import router as user_router

app = FastAPI()

v1_router = APIRouter(prefix="/api/v1")

v1_router.include_router(user_router, prefix="/user")

app.include_router(v1_router)