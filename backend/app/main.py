from fastapi import FastAPI

from app.routers.scholarships import router as scholarships_router
from app.routers.auth import router as auth_router
from app.routers.profiles import router as profiles_router
from app.routers.saved_scholarships import router as saved_scholarships_router
from app.routers import applications

app = FastAPI(
    title="FundMyFuture API",
    description="Backend API for the FundMyFuture scholarship and student funding platform.",
    version="1.0.0",
)


app.include_router(scholarships_router)
app.include_router(auth_router)
app.include_router(profiles_router)
app.include_router(saved_scholarships_router)
app.include_router(applications.router)

@app.get("/", tags=["System"])
def root():
    return {
        "message": "Welcome to the FundMyFuture API",
        "status": "running",
    }


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "healthy"}
