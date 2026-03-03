# CLAUDE.md — k8-learn

This project is a hands-on Kubernetes learning environment running on Docker Desktop.

## Cluster

- **Context:** `docker-desktop` (single-node, local)
- **Kubernetes version:** v1.34.1
- **Access:** `kubectl` is configured and ready

## Project Structure

| File | Purpose |
|---|---|
| `README.md` | Main tutorial with concepts, commands, and exercises |
| `01-pod.yaml` | Bare Pod example |
| `02-deployment.yaml` | Deployment with replicas and resource limits |
| `03-service.yaml` | Deployment + LoadBalancer Service (→ localhost:8080) |
| `04-configmap-secret.yaml` | ConfigMap, Secret, and a Pod consuming them |
| `05-job.yaml` | Job (batch) with a commented CronJob example |
| `06-ml-jobs.yaml` | Index/reference file for the ML jobs below |
| `06a-inference-single.yaml` | Single inference Job |
| `06b-batch-inference.yaml` | Parallel indexed batch inference Job |
| `06c-training.yaml` | Training Job + ml-train-config ConfigMap |
| `06d-retrain-cron.yaml` | Scheduled retraining CronJob (requires 06c) |
| `Dockerfile` | Builds the `ml-jobs:latest` image used by all ML Jobs |
| `scripts/` | Python scripts baked into the `ml-jobs` image |

## Conventions

- YAML files are numbered to reflect the recommended learning order.
- Always include `resources.requests` and `resources.limits` on containers.
- Prefer `kubectl apply -f` over imperative commands for all exercises.
- Clean up after each exercise with `kubectl delete -f <file>`.

## Goals

This is a learning project. When adding new content, prefer:
- Clear, well-commented YAML examples over terse production-style configs
- Numbered files that extend the existing sequence (e.g. `06-...`)
- Updating `README.md` with a matching section for any new file added
