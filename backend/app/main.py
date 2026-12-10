from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.routers import users, recipes, plans, shopping, admin
from time import time
from app.exceptions import ValidationError
from app.redis_client import lifespan
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("app.log")
    ]
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Meal Planner API",
    description="API для планирования питания на неделю",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time()
    logger.info(f"→ {request.method} {request.url.path}")
    response = await call_next(request)
    process_time = time() - start_time
    logger.info(f"← {request.method} {request.url.path} - {response.status_code} ({process_time:.3f}s)")
    return response

app.include_router(users.router, prefix="/api/v1")
app.include_router(recipes.router, prefix="/api/v1")
app.include_router(plans.router, prefix="/api/v1")
app.include_router(shopping.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.error(f"Validation error: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors()}
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

@app.exception_handler(ValidationError)
async def validation_error_handler(request: Request, exc: ValidationError):
    logger.error(f"CustomValidation error: {exc}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": str(exc)}
    )

@app.get("/")
async def root():
    return {"message": "Meal Planner API is running", "docs": "/docs"}