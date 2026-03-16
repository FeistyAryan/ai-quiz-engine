import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import QuizEngineException, ResourceNotFoundException

app = FastAPI(
    title="AI Quiz Engine",
    description="Scalable, Adaptive Quiz Engine with LLM-powered Ingestion",
    version="1.0.0"
)

# --- CORS Configuration ---

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Global Exception Handler ---

@app.exception_handler(QuizEngineException)
async def quiz_engine_exception_handler(request: Request, exc: QuizEngineException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.message, "status": exc.status_code}
    )

@app.exception_handler(ResourceNotFoundException)
async def resource_not_found_handler(request: Request, exc: ResourceNotFoundException):
    return JSONResponse(
        status_code=404,
        content={"error": exc.message, "status": 404}
    )

# --- Include Routers ---

app.include_router(api_router, prefix="/api/v1")

@app.get("/", tags=["root"])
async def root():
    return {"message": "Welcome to the AI Quiz Engine API. Visit /docs for Swagger."}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=settings.APP_PORT, reload=True)
