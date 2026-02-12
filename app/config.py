from __future__ import annotations

import json
from pathlib import Path

from .models import ModelPack, RouterPolicy


ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT_DIR / "config"


def load_model_pack(path: Path | None = None) -> ModelPack:
    model_path = path or (CONFIG_DIR / "model-pack.v1.json")
    data = json.loads(model_path.read_text())
    return ModelPack.model_validate(data)


def load_router_policy(path: Path | None = None) -> RouterPolicy:
    policy_path = path or (CONFIG_DIR / "router-policy.v1.json")
    data = json.loads(policy_path.read_text())
    return RouterPolicy.model_validate(data)
