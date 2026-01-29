from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.db.session import init_db, close_db
from app.db.redis_client import redis_client
from app.services.ollama_service import ollama_service
from app.api import routes, health

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    """
    # Startup
    print("Starting up...")
    
    # Initialize database
    await init_db()
    print("✓ Database initialized")
    
    # Connect to Redis
    await redis_client.connect()
    print("✓ Redis connected")
    
    # Connect to Ollama
    await ollama_service.connect()
    print("✓ Ollama connected")
    
    print(f"🚀 {settings.app_name} v{settings.app_version} is ready!")
    
    yield
    
    # Shutdown
    print("Shutting down...")
    
    await redis_client.disconnect()
    print("✓ Redis disconnected")
    
    await ollama_service.disconnect()
    print("✓ Ollama disconnected")
    
    await close_db()
    print("✓ Database closed")
    
    print("👋 Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Educational Chatbot with Memory Management",
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router)
app.include_router(routes.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running"
    }
