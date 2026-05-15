# Deployment Guide

## LLM provider matrix

| `LLM_PROVIDER` | Requirements | Use case |
|---|---|---|
| `mock` | none | CI, demos, offline dev |
| `gemini` | `GEMINI_API_KEY` | Default cloud deployment |
| `vertex` | GCP service account, `VERTEX_AI_PROJECT` | Production GCP with HIPAA BAA |
| `medgemma` | self-hosted vLLM/Ollama serving MedGemma at `MEDGEMMA_BASE_URL` | Hospital on-prem |
| `ollama` | Ollama running at `OLLAMA_BASE_URL` | Local dev, edge deployment |

The provider is selected at startup by [`get_llm_provider()`](../backend/app/agents/llm_provider.py).

## Self-hosting MedGemma

Out of scope for the skeleton (model artifacts are multi-GB). Reference setup:

```bash
huggingface-cli login
huggingface-cli download google/medgemma-4b-it --local-dir ./models/medgemma-4b
huggingface-cli download google/medgemma-27b-it --local-dir ./models/medgemma-27b

# vLLM serving (single GPU per model)
python -m vllm.entrypoints.openai.api_server \
  --model ./models/medgemma-4b --port 8001
python -m vllm.entrypoints.openai.api_server \
  --model ./models/medgemma-27b --port 8002
```

Then set `LLM_PROVIDER=medgemma` and `MEDGEMMA_BASE_URL=http://medgemma:8000/v1`.

## Lobster Trap

The skeleton ships a faithful open-source implementation of the Veea
Lobster Trap contract in [`lobstertrap/proxy/`](../lobstertrap/proxy/).
To use the official Veea binary instead:

1. Pull the official image (when published): `docker pull veea/lobstertrap:latest`
2. In `infrastructure/docker-compose.yml`, replace the `build:` block with
   `image: veea/lobstertrap:latest`.
3. Mount the same `nuren-healthcare-policy.yaml` at
   `/etc/lobstertrap/policy.yaml`.

The agent → LLM contract is unchanged.

## Country deployment tiers

| Tier | Cloud | Edge AI | FL | Tier |
|---|---|---|---|---|
| High income (US, DE, ES) | GCP/AWS HIPAA BAA | optional | yes | Enterprise |
| Middle income (CO, MX, BR) | Regional cloud | required | tier 3-4 hospitals only | Professional |
| Low income (sub-Saharan, rural) | none / mesh | required | disabled | Starter subsidized |

## Production checklist

- [ ] Replace `SECRET_KEY` with a long random value (`openssl rand -hex 32`)
- [ ] Generate `PHI_ENCRYPTION_KEY` (AES-256-GCM, base64-encoded 32 bytes)
- [ ] Set `ENVIRONMENT=production` and enable HTTPS redirect at TLS terminator
- [ ] Enroll MFA for every operational user
- [ ] Configure `LOBSTER_UPSTREAM_URL` to point at your LLM endpoint
- [ ] Verify all 8 audit policies in `nuren-healthcare-policy.yaml`
- [ ] Backup strategy for `postgres_data`, `minio_data`, `lobstertrap_logs`
- [ ] Enable FL only after ≥ 3 hospitals are connected (`FL_ENABLED=true`)
