from fastapi import FastAPI

from src.presentation.api.v1.payments import router as payments_router


def create_app() -> FastAPI:
    app = FastAPI(title="Payments Service", version="0.1.0")

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(payments_router)
    return app
