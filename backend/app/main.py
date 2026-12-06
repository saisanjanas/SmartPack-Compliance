from app.routes.product_images import router as product_images_router
from fastapi import FastAPI
from app.routes.inspections import router as inspections_router
from app.routes.auth import router as auth_router
from app.routes.products import router as products_router


app = FastAPI(
    title="SmartPack Compliance API",
    description="Backend API for SmartPack Compliance",
    version="1.0.0"
)

# Register API routes
app.include_router(auth_router)
app.include_router(products_router)
app.include_router(product_images_router)
app.include_router(inspections_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to SmartPack Compliance API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "SmartPack Compliance"
    }
