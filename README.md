# Personal AI Router + Studio (Bootstrap)

This repository is a practical starting point for your local-first AI setup:

- Local models on your Mac via `Ollama`
- Paid API models through one router
- Heavy image/video/audio jobs on rented cloud GPU

The first curated model list lives in:

- `config/model-pack.v1.json`
- `config/router-policy.v1.json`

## Why this shape

You wanted a "Google AI Studio"-style model picker, but with smart routing between:

- Local
- API
- Cloud GPU

This bootstrap gives you a clean source of truth for that picker and router logic.

## Quick local setup

1. Install Ollama and start it.
2. Pull core local models:

```bash
ollama pull gemma3:12b
ollama pull qwen2.5:14b
ollama pull qwen2.5-coder:14b
ollama pull nomic-embed-text
ollama pull mxbai-embed-large
```

3. Copy provider env template:

```bash
cp config/providers.example.env .env
```

4. Add keys only for providers you want (OpenRouter, Replicate, etc.).

5. Create venv, install deps, run API:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8080
```

## API quick test

```bash
curl http://localhost:8080/health
curl "http://localhost:8080/models?class=regular"
```

Route decision only:

```bash
curl -X POST http://localhost:8080/route \
  -H "Content-Type: application/json" \
  -d '{"capability":"text","quality":"balanced"}'
```

Chat via local Ollama:

```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{
    "model_id":"gemma3:12b",
    "messages":[{"role":"user","content":"Give me a 3-line plan for an AI music video"}]
  }'
```

After editing model config JSON files, reload without restarting:

```bash
curl -X POST http://localhost:8080/admin/reload
```

## Suggested defaults for your hardware (M4 Pro, 48 GB RAM)

- Daily assistant: `gemma3:12b` (local)
- Better general quality: `qwen2.5:14b` (local)
- Coding: `qwen2.5-coder:14b` (local)
- Embeddings: `nomic-embed-text` (local)
- Video generation: cloud GPU (`Wan2.1`)

## Notes

- `FLUX.1-dev` is non-commercial license for generated outputs. Check license before productization.
- `stable-audio-open-1.0` is gated on Hugging Face and has a community/commercial license split.
- For final product-grade music video generation, keep video and high-quality music on cloud GPUs.
