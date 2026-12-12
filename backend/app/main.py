from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth.config import CORS_ORIGINS
from app.routes.auth import router as auth_router
from app.routes.products import router as products_router
from app.routes.product_images import router as product_images_router
from app.routes.inspections import router as inspections_router
from app.routes.compliance import router as compliance_router
from app.routes.expiry import router as expiry_router
from app.routes.notifications import router as notifications_router
from app.routes.admin import router as admin_router


app = FastAPI(
    title="SmartPack Compliance API",
    description="Integrated Backend API for SmartPack Compliance (Auth, Products, OCR, Regulatory Compliance, Expiry & Admin)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register canonical Member 2 routes (preserved at root)
app.include_router(auth_router)
app.include_router(products_router)
app.include_router(product_images_router)
app.include_router(inspections_router)
app.include_router(compliance_router)
app.include_router(expiry_router)
app.include_router(notifications_router)
app.include_router(admin_router)

# Register /api/v1 compatibility router for Member 1 frontend
api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(auth_router)
api_v1.include_router(products_router)
api_v1.include_router(product_images_router)
api_v1.include_router(inspections_router)
api_v1.include_router(compliance_router)
api_v1.include_router(expiry_router)
api_v1.include_router(notifications_router)
api_v1.include_router(admin_router)
app.include_router(api_v1)


@app.get("/")
def home():
    return {
        "message": "Welcome to SmartPack Compliance API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "SmartPack Compliance",
    }
