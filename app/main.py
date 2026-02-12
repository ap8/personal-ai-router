from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from dotenv import load_dotenv

from .config import load_model_pack, load_router_policy
from .models import ChatRequest, ChatResponse, ModelRecord, RouteDecision, RouteRequest
from .providers import ProviderError, call_chat_provider
from .router import route_request


app = FastAPI(title="Personal AI Router", version="0.1.0")
load_dotenv()
app.state.model_pack = load_model_pack()
app.state.router_policy = load_router_policy()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/admin/reload")
async def reload_config() -> dict[str, str]:
    app.state.model_pack = load_model_pack()
    app.state.router_policy = load_router_policy()
    return {"status": "reloaded"}


@app.get("/models", response_model=list[ModelRecord])
async def list_models(
    capability: str | None = Query(default=None),
    class_name: str | None = Query(default=None, alias="class"),
    access: str | None = Query(default=None),
    enabled_only: bool = Query(default=True),
) -> list[ModelRecord]:
    models = app.state.model_pack.models

    if enabled_only:
        models = [m for m in models if m.default_enabled]
    if capability:
        models = [m for m in models if capability in m.modality]
    if class_name:
        models = [m for m in models if m.class_name == class_name]
    if access:
        models = [m for m in models if m.access == access]

    return models


@app.post("/route", response_model=RouteDecision)
async def route_only(request: RouteRequest) -> RouteDecision:
    try:
        return route_request(app.state.model_pack, app.state.router_policy, request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    route_input = RouteRequest(
        capability="code" if request.model_class == "coding" else "text",
        model_id=request.model_id,
        model_class=request.model_class,
        route_hint=request.route_hint,
        quality=request.quality,
        allow_fallback=request.allow_fallback,
    )

    try:
        decision = route_request(app.state.model_pack, app.state.router_policy, route_input)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        output_text = await call_chat_provider(
            route=decision,
            messages=request.messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return ChatResponse(output_text=output_text, route=decision)
