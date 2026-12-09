from fastapi import FastAPI

from app.api.routes.health import router as health_router
from app.api.routes.leads import router as leads_router
from app.core.config import settings


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "A lead management API with validated intake, lifecycle tracking, "
        "and a foundation for CRM automation."
    ),
)

app.include_router(health_router)
app.include_router(leads_router, prefix=settings.API_V1_PREFIX)
