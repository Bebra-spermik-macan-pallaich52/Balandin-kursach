from fastapi import APIRouter

from app.api.controllers import auth, departments, employees, reports, tasks

router = APIRouter()
for controller in (auth, departments, employees, tasks, reports):
    router.include_router(controller.router)
