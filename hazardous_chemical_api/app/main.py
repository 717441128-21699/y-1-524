from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, Base
from app.routers import enterprise, permit, transport, monitoring, usage, disposal, notification, report
from app.services.scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    start_scheduler()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="城市危险化学品生产、储存、运输、使用及废弃处置全链条监管与应急联动系统",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(enterprise.router, prefix="/api/v1")
app.include_router(permit.router, prefix="/api/v1")
app.include_router(transport.router, prefix="/api/v1")
app.include_router(monitoring.router, prefix="/api/v1")
app.include_router(usage.router, prefix="/api/v1")
app.include_router(disposal.router, prefix="/api/v1")
app.include_router(notification.router, prefix="/api/v1")
app.include_router(report.router, prefix="/api/v1")


@app.get("/", tags=["系统"])
def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.VERSION,
        "docs": "/docs",
    }


@app.get("/health", tags=["系统"])
def health_check():
    return {"status": "healthy"}
