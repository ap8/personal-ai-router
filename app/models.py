from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


AccessType = Literal["local", "api", "cloud_gpu"]
Capability = Literal["text", "code", "image", "video", "audio", "embedding"]


class ModelRecord(BaseModel):
    id: str
    label: str
    class_name: str = Field(alias="class")
    modality: list[str]
    provider: str
    access: AccessType
    local_fit: str
    default_enabled: bool = True
    notes: str | None = None

    model_config = {"populate_by_name": True}


class ModelPack(BaseModel):
    version: str
    generated_at: str
    model_classes: list[str]
    models: list[ModelRecord]


class RoutingRuleWhen(BaseModel):
    model_class: str


class RoutingRule(BaseModel):
    when: RoutingRuleWhen
    route: AccessType
    reason: str


class RouterPolicy(BaseModel):
    version: str
    default_mode: str
    routing_rules: list[RoutingRule]
    fallback_order: dict[str, list[str]]


class RouteRequest(BaseModel):
    capability: Capability = "text"
    model_id: str | None = None
    model_class: str | None = None
    route_hint: AccessType | None = None
    quality: Literal["quick", "balanced", "best"] = "balanced"
    allow_fallback: bool = True


class RouteDecision(BaseModel):
    model_id: str
    label: str
    provider: str
    route: AccessType
    model_class: str
    capability: Capability
    reason: str
    fallback_order: list[str]


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    model_id: str | None = None
    model_class: str | None = None
    route_hint: AccessType | None = None
    quality: Literal["quick", "balanced", "best"] = "balanced"
    temperature: float = 0.2
    max_tokens: int = 1024
    allow_fallback: bool = True


class ChatResponse(BaseModel):
    output_text: str
    route: RouteDecision
