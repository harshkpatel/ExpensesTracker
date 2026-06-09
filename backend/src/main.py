from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.api import analytics_routes, category_routes, data_routes, expense_routes, receipt_routes
from src.core.config import get_settings
from src.db.database import SessionLocal
from src.services.category_service import CategoryService

app = FastAPI(title="Expenses Tracker API")
settings = get_settings()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.allowed_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(expense_routes.router, prefix="/api", tags=["expenses"])
app.include_router(receipt_routes.router, prefix="/api", tags=["receipts"])
app.include_router(analytics_routes.router, prefix="/api", tags=["analytics"])
app.include_router(category_routes.router, prefix="/api", tags=["categories"])
app.include_router(data_routes.router, prefix="/api", tags=["data"])


@app.get("/api/health")
async def health():
    return {"status": "ok"}

@app.on_event("startup")
async def startup_event():
    # Ensure Uncategorized category exists
    db = SessionLocal()
    try:
        category_service = CategoryService(db)
        category_service.ensure_uncategorized_exists()
    finally:
        db.close()

@app.get("/")
async def root():
    return {"message": "Expense Tracker API"}
