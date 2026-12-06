from fastapi import FastAPI


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(title="API Service")

    @app.get("/health/live")
    def health_live() -> dict[str, str]:
        return {"status": "ok", "service": "api"}

    return app


app = create_app()