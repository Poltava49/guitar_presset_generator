from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .domain import GenerateRequest, GenerateResponse
from .generator import build_plan, demo_intent
from .native_api import router
from .preset_api import router as preset_router
from .providers import ProviderError, generate_intent, provider_status

app = FastAPI(title="Guitar Preset Generator", version="0.1.0")
app.include_router(router)
app.include_router(preset_router)


@app.get("/api/health")
def health() -> dict[str, str | bool]:
    return {
        "status": "ok",
        "native_export": "experimental_xml",
        "template_required": False,
        "hardware_verified": False,
        **provider_status(),
    }


@app.post("/api/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest) -> GenerateResponse:
    try:
        intent = (
            demo_intent(request.prompt)
            if request.mode == "demo"
            else await generate_intent(request)
        )
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return GenerateResponse(plan=build_plan(request, intent))


static_dir = Path(__file__).resolve().parents[2] / "static"
if static_dir.is_dir():
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(static_dir / "index.html")
