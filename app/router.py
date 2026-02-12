from __future__ import annotations

from .models import Capability, ModelPack, ModelRecord, RouteDecision, RouteRequest, RouterPolicy


CAPABILITY_MODEL_CLASSES: dict[Capability, set[str]] = {
    "text": {"mini", "regular", "reasoning", "coding"},
    "code": {"coding", "regular", "mini"},
    "image": {"image"},
    "video": {"video"},
    "audio": {"music", "speech"},
    "embedding": {"embedding"},
}


def _score_model(model: ModelRecord, request: RouteRequest) -> int:
    score = 0
    if model.default_enabled:
        score += 20
    if request.route_hint and model.access == request.route_hint:
        score += 40
    if request.model_class and model.class_name == request.model_class:
        score += 30

    if request.quality == "quick":
        if model.class_name == "mini":
            score += 40
        if model.access == "local":
            score += 20
    elif request.quality == "balanced":
        if model.class_name in {"regular", "coding", "embedding", "speech"}:
            score += 30
        if model.access == "local":
            score += 20
    else:  # best
        if model.class_name in {"reasoning", "regular", "video", "image", "music"}:
            score += 30
        if model.access in {"api", "cloud_gpu"}:
            score += 10

    return score


def _get_policy_route(policy: RouterPolicy, model_class: str) -> tuple[str | None, str]:
    for rule in policy.routing_rules:
        if rule.when.model_class == model_class:
            return rule.route, rule.reason
    return None, "No explicit class routing rule; defaulting to model access."


def _filter_candidates(model_pack: ModelPack, request: RouteRequest) -> list[ModelRecord]:
    capability_classes = CAPABILITY_MODEL_CLASSES[request.capability]
    candidates = [
        m
        for m in model_pack.models
        if m.class_name in capability_classes
        and (
            request.capability in m.modality
            or (request.capability == "text" and "code" in m.modality)
            or (request.capability == "audio" and "music" in m.modality)
        )
    ]
    if request.model_class:
        candidates = [m for m in candidates if m.class_name == request.model_class]
    return candidates


def route_request(model_pack: ModelPack, policy: RouterPolicy, request: RouteRequest) -> RouteDecision:
    if request.model_id:
        chosen = next((m for m in model_pack.models if m.id == request.model_id), None)
        if not chosen:
            raise ValueError(f"Model not found: {request.model_id}")
    else:
        candidates = _filter_candidates(model_pack, request)
        if not candidates:
            raise ValueError(
                f"No models available for capability={request.capability} class={request.model_class}"
            )
        candidates = sorted(candidates, key=lambda m: _score_model(m, request), reverse=True)
        chosen = candidates[0]

    policy_route, policy_reason = _get_policy_route(policy, chosen.class_name)

    if request.route_hint:
        route = request.route_hint
        reason = f"Manual route hint requested: {request.route_hint}."
    elif policy_route:
        # If the chosen model can only run one way (e.g. local-only Ollama), keep it pinned.
        route = chosen.access if chosen.access != policy_route else policy_route
        if route == chosen.access and chosen.access != policy_route:
            reason = (
                f"Policy suggests {policy_route}, but model access is fixed to {chosen.access}; "
                "using model-native route."
            )
        else:
            reason = policy_reason
    else:
        route = chosen.access
        reason = "Using model-native access route."

    fallback = policy.fallback_order.get(request.capability, ["local", "api", "cloud_gpu"])
    if not request.allow_fallback:
        fallback = [route]

    return RouteDecision(
        model_id=chosen.id,
        label=chosen.label,
        provider=chosen.provider,
        route=route,
        model_class=chosen.class_name,
        capability=request.capability,
        reason=reason,
        fallback_order=fallback,
    )
