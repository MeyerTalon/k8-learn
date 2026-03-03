# Kubernetes Tutorial — Docker Desktop

Your cluster is already running: `docker-desktop` (v1.34.1, single node).

---

## Table of Contents

1. [Core Concepts](#1-core-concepts)
2. [kubectl Basics](#2-kubectl-basics)
3. [Pods](#3-pods)
4. [Deployments](#4-deployments)
5. [Services](#5-services)
6. [ConfigMaps & Secrets](#6-configmaps--secrets)
7. [Jobs & CronJobs](#7-jobs--cronjobs)
8. [Namespaces](#8-namespaces)
9. [Resource Limits](#9-resource-limits)
10. [Debugging Cheatsheet](#10-debugging-cheatsheet)
11. [ML Jobs (Inference & Training)](#11-ml-jobs-inference--training)

---

## 1. Core Concepts

Kubernetes (k8s) is a system for running containers at scale. On Docker Desktop you get a
single-node cluster — everything runs on your Mac, but it behaves like a real cluster.

**Key abstractions (smallest → largest):**

```
Container → Pod → ReplicaSet → Deployment
                              ↕
                           Service  (networking)
                              ↕
                          Ingress   (external traffic)
```

| Object | What it does |
|---|---|
| **Pod** | Wraps one or more containers. The smallest deployable unit. |
| **Deployment** | Declares desired state (e.g. "3 replicas"). Manages ReplicaSets. |
| **Service** | Stable network endpoint in front of a set of Pods. |
| **ConfigMap** | Key-value config injected into Pods. |
| **Secret** | Like ConfigMap but base64-encoded (use for passwords/keys). |
| **Job** | Runs a Pod to completion (batch work). |
| **CronJob** | Runs a Job on a schedule. |
| **Namespace** | Virtual cluster inside the cluster; isolates resources. |
| **Node** | A machine (VM or physical) that runs Pods. |

---

## 2. kubectl Basics

`kubectl` is the CLI for interacting with your cluster.

```bash
# Cluster info
kubectl cluster-info
kubectl get nodes

# List resources
kubectl get pods
kubectl get pods -A                    # all namespaces
kubectl get all                        # pods, services, deployments, replicasets

# Describe a resource (great for debugging)
kubectl describe pod <pod-name>
kubectl describe node docker-desktop

# Delete a resource
kubectl delete pod <pod-name>
kubectl delete -f some-file.yaml

# Apply a manifest
kubectl apply -f some-file.yaml

# Watch resources update in real time
kubectl get pods -w

# Execute a command inside a running pod
kubectl exec -it <pod-name> -- /bin/sh

# View logs
kubectl logs <pod-name>
kubectl logs <pod-name> -f             # follow/tail
```

---

## 3. Pods

A Pod is one or more containers that share network and storage.
You rarely create Pods directly — Deployments manage them — but it's useful to understand.

**Apply the example:**
```bash
kubectl apply -f 01-pod.yaml
kubectl get pods
kubectl describe pod hello-pod
kubectl logs hello-pod
kubectl delete -f 01-pod.yaml
```

---

## 4. Deployments

A Deployment keeps a desired number of Pod replicas running and handles rolling updates.

**Apply the example:**
```bash
kubectl apply -f 02-deployment.yaml
kubectl get deployments
kubectl get pods                       # notice 3 pods with generated names

# Scale up/down
kubectl scale deployment nginx-deployment --replicas=5
kubectl get pods -w

# Rolling update: change the image in 02-deployment.yaml, then:
kubectl apply -f 02-deployment.yaml
kubectl rollout status deployment nginx-deployment

# Rollback
kubectl rollout undo deployment nginx-deployment
kubectl rollout history deployment nginx-deployment

kubectl delete -f 02-deployment.yaml
```

---

## 5. Services

Pods get random IPs that change when they restart. A Service provides a stable IP/DNS name.

**Service types:**
| Type | When to use |
|---|---|
| `ClusterIP` | Pod-to-pod inside the cluster (default). |
| `NodePort` | Exposes on a port on the Node (accessible from your Mac). |
| `LoadBalancer` | Provisions a cloud load balancer (on Docker Desktop it maps to localhost). |

**Apply the example:**
```bash
kubectl apply -f 03-service.yaml
kubectl get services
# Open http://localhost:8080 in your browser
kubectl delete -f 03-service.yaml
```

---

## 6. ConfigMaps & Secrets

Separate configuration from your container image.

**Apply the example:**
```bash
kubectl apply -f 04-configmap-secret.yaml
kubectl get configmaps
kubectl get secrets
kubectl describe configmap app-config
# Secrets are base64-encoded:
kubectl get secret app-secret -o jsonpath='{.data.password}' | base64 -d
kubectl delete -f 04-configmap-secret.yaml
```

---

## 7. Jobs & CronJobs

A **Job** runs a Pod until it completes successfully.
A **CronJob** runs a Job on a cron schedule.

```bash
kubectl apply -f 05-job.yaml
kubectl get jobs
kubectl get pods                       # pod status will be Completed
kubectl logs <job-pod-name>
kubectl delete -f 05-job.yaml
```

---

## 8. Namespaces

Namespaces are virtual clusters inside your cluster — good for isolating environments.

```bash
# Built-in namespaces
kubectl get namespaces

# Create one
kubectl create namespace my-app

# Run commands in a namespace
kubectl get pods -n my-app
kubectl apply -f 02-deployment.yaml -n my-app

# Set a default namespace for your session
kubectl config set-context --current --namespace=my-app
kubectl config set-context --current --namespace=default  # reset
```

---

## 9. Resource Limits

Always set resource requests and limits in production to prevent one Pod from starving others.

```yaml
resources:
  requests:          # minimum guaranteed
    cpu: "100m"      # 100 millicores = 0.1 CPU
    memory: "128Mi"
  limits:            # hard cap
    cpu: "500m"
    memory: "256Mi"
```

See `02-deployment.yaml` for a working example.

---

## 10. Debugging Cheatsheet

```bash
# Pod stuck in Pending?
kubectl describe pod <name>            # look at Events section

# Pod crashing (CrashLoopBackOff)?
kubectl logs <name>
kubectl logs <name> --previous         # logs from the crashed container

# Pod running but app not responding?
kubectl exec -it <name> -- /bin/sh     # get a shell inside

# Check resource usage
kubectl top nodes
kubectl top pods

# See everything in a namespace
kubectl get all -n <namespace>

# Force delete a stuck pod
kubectl delete pod <name> --force --grace-period=0

# Dump full YAML of a running resource
kubectl get deployment <name> -o yaml
```

---

## 11. ML Jobs (Inference & Training)

Kubernetes Jobs are a natural fit for ML workloads: they run to completion,
can be parallelised, and clean up after themselves.
Each example has its own file so you can run them independently.

### Patterns at a glance

| Pattern | Use case | Key fields |
|---|---|---|
| Single Job | Score one sample / one-off training run | `completions: 1` |
| Indexed Parallel Job | Batch inference — split dataset across N pods | `completionMode: Indexed`, `parallelism: N` |
| Configmap-driven Training | Tune hyperparams without rebuilding the image | `envFrom.configMapRef` |
| CronJob | Scheduled retraining as new data arrives | `schedule`, `concurrencyPolicy: Forbid` |

### Setup — build the image and apply

Python scripts live in `scripts/` and are baked into a custom Docker image
via the `Dockerfile`. Docker Desktop shares its image cache with Kubernetes,
so a local build is immediately available to pods (`imagePullPolicy: Never`).

```bash
# Build the image (docker-compose.yml defines the name ml-jobs:latest)
docker compose build

# Run a single job
kubectl apply -f 06a-inference-single.yaml

# Or run all at once
kubectl apply -f 06a-inference-single.yaml \
              -f 06b-batch-inference.yaml \
              -f 06c-training.yaml \
              -f 06d-retrain-cron.yaml
```

To update a script and re-run a job:
```bash
docker compose build

# Jobs are immutable — delete and re-apply to re-run
kubectl delete job ml-training
kubectl apply -f 06c-training.yaml
```

### Testing scripts locally with Docker Compose

Before deploying to Kubernetes, run any script directly via Compose:

```bash
docker compose run --rm inference      # single inference
docker compose run --rm train          # training job
docker compose run --rm retrain        # scheduled retrain script
docker compose run --rm batch-worker   # batch worker (simulates pod index 0)

# Rebuild and run in one step
docker compose run --rm --build train
```

This is faster than the full Kubernetes cycle (build → apply → wait for pod → logs)
and gives you immediate output in your terminal.

### A) Single inference job

```bash
kubectl apply -f 06a-inference-single.yaml
kubectl get pods                        # wait for Completed status
kubectl logs -l job-name=ml-inference-single
kubectl delete -f 06a-inference-single.yaml
```

### B) Parallel batch inference (Indexed Job)

Each pod receives a `JOB_COMPLETION_INDEX` (0, 1, 2 …) it uses to slice
its portion of the dataset. All pods run simultaneously.

```bash
kubectl apply -f 06b-batch-inference.yaml
kubectl get pods -l job-name=ml-batch-inference   # 3 pods in parallel
# Stream logs from all pods at once:
kubectl logs -l job-name=ml-batch-inference --prefix
kubectl delete -f 06b-batch-inference.yaml
```

### C) Training job with ConfigMap hyperparameters

Separate *what* the model trains on from *how* it's configured:

```bash
kubectl apply -f 06c-training.yaml
kubectl describe configmap ml-train-config

# Tweak a hyperparam without changing the Job YAML:
kubectl patch configmap ml-train-config \
  --type merge -p '{"data":{"N_ESTIMATORS":"200"}}'

# Re-run the job (Jobs are immutable; delete and re-apply):
kubectl delete job ml-training
kubectl apply -f 06c-training.yaml
kubectl logs -l job-name=ml-training -f
```

### D) Scheduled retraining (CronJob)

```bash
kubectl apply -f 06c-training.yaml    # creates ml-train-config (required)
kubectl apply -f 06d-retrain-cron.yaml
kubectl get cronjob ml-retrain-cron

# Trigger a manual run without waiting for the schedule:
kubectl create job --from=cronjob/ml-retrain-cron ml-retrain-manual

# View history of runs:
kubectl get jobs | grep ml-retrain
```

### Resource sizing guidelines for light ML (CPU only)

| Workload | CPU request | CPU limit | Memory limit |
|---|---|---|---|
| Inference (single sample) | 250m | 500m | 512Mi |
| Batch inference (per pod) | 250m | 500m | 512Mi |
| Training (small dataset) | 500m | 1000m | 1Gi |
| Training (medium dataset) | 1000m | 2000m | 2Gi |

### Real-world additions (beyond this tutorial)

- **Persistent Volumes**: mount a PVC to save/load model artifacts across jobs.
- **Init containers**: download a dataset or model checkpoint before the main
  container starts.
- **GPU**: add `resources.limits: nvidia.com/gpu: 1` — not available on
  Docker Desktop but works on cloud nodes with the NVIDIA device plugin.

```bash
# Clean up all ML resources
kubectl delete -f 06a-inference-single.yaml \
               -f 06b-batch-inference.yaml \
               -f 06c-training.yaml \
               -f 06d-retrain-cron.yaml
```

---

## Next Steps

- **Ingress**: Route external HTTP traffic to multiple services by hostname/path.
- **Persistent Volumes**: Give Pods durable storage that survives restarts.
- **Helm**: Package manager for Kubernetes apps.
- **RBAC**: Role-based access control for securing your cluster.
- **Horizontal Pod Autoscaler**: Automatically scale replicas based on CPU/memory.
