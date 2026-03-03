# Kubernetes Take-Home Assessment Study Guide

A hands-on study guide covering the core Kubernetes concepts needed for the AfterQuery assessment. Each section includes explanations, YAML examples, and practice exercises.

---

## Table of Contents

1. [Pod YAML Structure](#1-pod-yaml-structure)
2. [Jobs and CronJobs](#2-jobs-and-cronjobs)
3. [ConfigMaps and Secrets](#3-configmaps-and-secrets)
4. [Container Images](#4-container-images)
5. [Debugging Flow](#5-debugging-flow)
6. [Working with APIs and API Keys](#6-working-with-apis-and-api-keys)
7. [kubectl Cheat Sheet](#7-kubectl-cheat-sheet)
8. [Practice Exercises](#8-practice-exercises)

---

## 1. Pod YAML Structure

A Pod is the smallest deployable unit in Kubernetes. It wraps one or more containers that share networking and storage.

### Minimal Pod

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-app
  labels:
    app: my-app
spec:
  containers:
    - name: my-app
      image: node:20-alpine
      command: ["node", "server.js"]
```

### Full Pod with All Common Fields

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-app
  namespace: default
  labels:
    app: my-app
    tier: backend
    version: v2
  annotations:
    description: "Main application pod"
spec:

  # --- Containers ---
  containers:
    - name: my-app
      image: my-app:v2.3.1
      command: ["node"]              # overrides the image's ENTRYPOINT
      args: ["server.js", "--port", "3000"]  # overrides the image's CMD

      # --- Ports ---
      ports:
        - containerPort: 3000        # informational, doesn't actually open the port
          protocol: TCP

      # --- Environment Variables ---
      env:
        # Hardcoded value
        - name: NODE_ENV
          value: "production"

        # From a ConfigMap key
        - name: DATABASE_HOST
          valueFrom:
            configMapKeyRef:
              name: app-config
              key: DATABASE_HOST

        # From a Secret key
        - name: DATABASE_PASSWORD
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: DATABASE_PASSWORD

        # From pod metadata (downward API)
        - name: POD_NAME
          valueFrom:
            fieldRef:
              fieldPath: metadata.name

      # Inject all keys from a ConfigMap/Secret at once
      envFrom:
        - configMapRef:
            name: shared-config
        - secretRef:
            name: shared-secrets

      # --- Resource Limits ---
      resources:
        requests:                    # minimum guaranteed resources
          cpu: "100m"                # 100 millicores = 0.1 CPU
          memory: "128Mi"            # 128 mebibytes
        limits:                      # maximum allowed resources
          cpu: "500m"                # 0.5 CPU
          memory: "512Mi"            # pod gets OOMKilled if it exceeds this

      # --- Volume Mounts ---
      volumeMounts:
        - name: config-volume
          mountPath: /etc/app/config
          readOnly: true
        - name: data-volume
          mountPath: /app/data
        - name: secret-volume
          mountPath: /etc/app/secrets
          readOnly: true

      # --- Health Checks ---
      # Is the container alive? Restart if this fails.
      livenessProbe:
        httpGet:
          path: /healthz
          port: 3000
        initialDelaySeconds: 10      # wait before first check
        periodSeconds: 15            # check every 15s
        failureThreshold: 3          # restart after 3 failures

      # Is the container ready to receive traffic? Remove from Service if this fails.
      readinessProbe:
        httpGet:
          path: /ready
          port: 3000
        initialDelaySeconds: 5
        periodSeconds: 10

      # Has the container finished starting? Liveness/readiness don't run until this passes.
      startupProbe:
        httpGet:
          path: /healthz
          port: 3000
        failureThreshold: 30
        periodSeconds: 2             # gives the app up to 60s to start

  # --- Sidecar Container ---
    - name: log-shipper
      image: fluentd:v1.16
      volumeMounts:
        - name: data-volume
          mountPath: /app/data
          readOnly: true

  # --- Init Containers ---
  # Run to completion BEFORE main containers start. Good for setup tasks.
  initContainers:
    - name: wait-for-db
      image: busybox:1.36
      command: ["sh", "-c", "until nc -z postgres-service 5432; do sleep 2; done"]

    - name: run-migrations
      image: my-app:v2.3.1
      command: ["node", "migrate.js"]
      env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: DATABASE_URL

  # --- Volumes ---
  volumes:
    - name: config-volume
      configMap:
        name: app-config

    - name: secret-volume
      secret:
        secretName: app-secrets

    - name: data-volume
      emptyDir: {}                   # temporary storage, lives as long as the pod

  # --- Pod-Level Settings ---
  restartPolicy: Always              # Always | OnFailure | Never
  terminationGracePeriodSeconds: 30  # time to gracefully shut down before force kill
  serviceAccountName: my-app-sa     # identity for RBAC / API access
```

### Resource Units Reference

| Resource | Unit | Examples |
|----------|------|----------|
| CPU | millicores (m) | `100m` = 0.1 CPU, `1000m` = 1 CPU, `"1"` = 1 CPU |
| Memory | bytes | `128Mi` = 128 MiB, `1Gi` = 1 GiB, `256M` = 256 MB |

**Requests** = the scheduler uses this to decide which node has room. Your container is guaranteed this amount.
**Limits** = hard ceiling. CPU gets throttled; memory over limit triggers an OOMKill.

### Key Concepts

- **Labels**: key-value pairs used for selection (Services, Deployments find pods by labels)
- **Annotations**: key-value metadata not used for selection (descriptions, build info, monitoring config)
- **Init containers**: run sequentially to completion before the main containers start; great for waiting on dependencies or running migrations
- **Probes**: Kubernetes uses these to know if your container is healthy; without them, K8s can only tell if the process crashed, not if it's stuck or overloaded

---

## 2. Jobs and CronJobs

Jobs run a task to completion (unlike Deployments which run forever). This is likely a key part of the assessment since they specifically called it out.

### Basic Job

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: data-processor
spec:
  template:
    spec:
      containers:
        - name: processor
          image: python:3.11-slim
          command: ["python", "-c"]
          args:
            - |
              import json
              print("Processing data...")
              result = {"status": "complete", "records": 1500}
              print(json.dumps(result))
      restartPolicy: Never           # Required for Jobs: Never or OnFailure
  backoffLimit: 3                    # retry up to 3 times on failure
```

### Job with All Options

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: batch-processor
spec:
  # --- Completion Settings ---
  completions: 5                     # job is done when 5 pods succeed
  parallelism: 2                     # run 2 pods at a time

  # --- Failure Handling ---
  backoffLimit: 4                    # max retries before marking job as failed
  activeDeadlineSeconds: 600         # kill the entire job after 10 minutes

  # --- Cleanup ---
  ttlSecondsAfterFinished: 3600     # auto-delete job 1 hour after completion

  template:
    metadata:
      labels:
        job: batch-processor
    spec:
      containers:
        - name: worker
          image: my-worker:v1.0
          env:
            - name: API_KEY
              valueFrom:
                secretKeyRef:
                  name: api-secrets
                  key: API_KEY
          resources:
            requests:
              cpu: "250m"
              memory: "256Mi"
            limits:
              cpu: "500m"
              memory: "512Mi"
      restartPolicy: OnFailure       # restart the container in the same pod on failure
```

### How completions and parallelism Work Together

| completions | parallelism | Behavior |
|-------------|-------------|----------|
| 1 (default) | 1 (default) | Run one pod, done when it succeeds |
| 5 | 1 | Run pods one at a time, done after 5 succeed |
| 5 | 3 | Run up to 3 pods at once, done after 5 total succeed |
| unset | 3 | Work queue mode: run 3 pods, done when any one succeeds |

### restartPolicy for Jobs

| Policy | Behavior |
|--------|----------|
| `Never` | On failure, create a NEW pod (old one stays for log inspection). Each attempt is a new pod. |
| `OnFailure` | On failure, restart the SAME pod's container. Fewer pods to clean up but harder to see logs from failed attempts. |
| `Always` | **Not allowed for Jobs** — only for Deployments/Pods. |

### CronJob

Runs a Job on a schedule.

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: nightly-report
spec:
  schedule: "0 2 * * *"             # cron format: minute hour day month weekday
  timeZone: "America/New_York"      # optional, defaults to cluster timezone

  # --- Concurrency ---
  concurrencyPolicy: Forbid          # what if the previous run is still going?
                                     # Allow: run anyway (default)
                                     # Forbid: skip this run
                                     # Replace: kill the old one, start new

  # --- History ---
  successfulJobsHistoryLimit: 3      # keep last 3 successful jobs
  failedJobsHistoryLimit: 5          # keep last 5 failed jobs

  # --- Deadline ---
  startingDeadlineSeconds: 120       # if the job can't start within 2 min, skip it

  # --- Job Template ---
  jobTemplate:
    spec:
      backoffLimit: 2
      template:
        spec:
          containers:
            - name: reporter
              image: my-reporter:v1.0
              command: ["python", "generate_report.py"]
          restartPolicy: OnFailure
```

### Cron Schedule Reference

```
┌───────── minute (0-59)
│ ┌─────── hour (0-23)
│ │ ┌───── day of month (1-31)
│ │ │ ┌─── month (1-12)
│ │ │ │ ┌─ day of week (0-6, Sunday=0)
│ │ │ │ │
* * * * *

Examples:
  "0 * * * *"      Every hour
  "*/15 * * * *"   Every 15 minutes
  "0 2 * * *"      Daily at 2:00 AM
  "0 9 * * 1"      Every Monday at 9:00 AM
  "0 0 1 * *"      First day of every month at midnight
```

### Job Lifecycle Commands

```bash
# Create a job
kubectl apply -f job.yaml

# Watch job progress
kubectl get jobs --watch

# See pods created by the job
kubectl get pods --selector=job-name=data-processor

# View logs from a job's pod
kubectl logs job/data-processor

# View logs from a specific pod (useful when completions > 1)
kubectl logs data-processor-abc123

# Delete a job (also deletes its pods)
kubectl delete job data-processor

# Manually trigger a CronJob immediately
kubectl create job manual-run --from=cronjob/nightly-report
```

---

## 3. ConfigMaps and Secrets

### ConfigMap — Quick Reference

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  # Simple key-value pairs
  DATABASE_HOST: "postgres.default.svc.cluster.local"
  DATABASE_PORT: "5432"
  LOG_LEVEL: "info"

  # Entire config file
  app.properties: |
    server.port=3000
    server.timeout=30
    feature.newCheckout=true
```

### Secret — Quick Reference

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-secrets
type: Opaque
# stringData lets you write plain text (K8s encodes it for you)
stringData:
  DATABASE_PASSWORD: "my-secret-password"
  API_KEY: "sk-abc123xyz"
```

Or with base64 (what's actually stored):

```bash
# Encode
echo -n "my-secret-password" | base64
# bXktc2VjcmV0LXBhc3N3b3Jk

# Decode
echo "bXktc2VjcmV0LXBhc3N3b3Jk" | base64 -d
# my-secret-password
```

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-secrets
type: Opaque
data:
  DATABASE_PASSWORD: bXktc2VjcmV0LXBhc3N3b3Jk
```

### Three Ways to Consume Them

**1. Individual env vars:**
```yaml
env:
  - name: DB_HOST
    valueFrom:
      configMapKeyRef:
        name: app-config
        key: DATABASE_HOST
  - name: DB_PASS
    valueFrom:
      secretKeyRef:
        name: app-secrets
        key: DATABASE_PASSWORD
```

**2. All keys at once:**
```yaml
envFrom:
  - configMapRef:
      name: app-config
  - secretRef:
      name: app-secrets
```

**3. Mounted as files:**
```yaml
volumeMounts:
  - name: config-vol
    mountPath: /etc/app/config
volumes:
  - name: config-vol
    configMap:
      name: app-config
```

### Key Behavior Differences

| | Env Vars | Volume Mounts |
|---|---|---|
| Auto-updates when ConfigMap changes? | No (need pod restart) | Yes (~60s delay) |
| Format | Key=value strings | Files in a directory |
| Best for | Simple values | Config files (nginx.conf, etc.) |

### CLI Commands

```bash
# Create from literals
kubectl create configmap app-config \
  --from-literal=DATABASE_HOST=postgres.internal \
  --from-literal=LOG_LEVEL=info

# Create from a file
kubectl create configmap nginx-config --from-file=nginx.conf

# Create a secret from literals
kubectl create secret generic app-secrets \
  --from-literal=DATABASE_PASSWORD=supersecret \
  --from-literal=API_KEY=sk-abc123

# View a ConfigMap
kubectl get configmap app-config -o yaml

# View a Secret (values are base64 encoded)
kubectl get secret app-secrets -o yaml

# Decode a specific secret value
kubectl get secret app-secrets -o jsonpath='{.data.DATABASE_PASSWORD}' | base64 -d
```

---

## 4. Container Images

### What a Container Image Is

A container image is a packaged, immutable snapshot of your application code, runtime, dependencies, and OS libraries. Think of it as a lightweight, portable filesystem that can run anywhere.

### Dockerfile Basics

```dockerfile
# Start from a base image
FROM node:20-alpine

# Set working directory inside the container
WORKDIR /app

# Copy dependency files first (better caching)
COPY package.json package-lock.json ./

# Install dependencies
RUN npm ci --production

# Copy application code
COPY . .

# Expose a port (documentation, doesn't actually open it)
EXPOSE 3000

# Default command when the container starts
CMD ["node", "server.js"]
```

### Building Images

```bash
# Build an image from a Dockerfile in the current directory
docker build -t my-app:v1.0 .

# Build with a specific Dockerfile
docker build -f Dockerfile.prod -t my-app:v1.0 .

# Build for a specific platform
docker build --platform linux/amd64 -t my-app:v1.0 .
```

### Running Images Locally

```bash
# Run a container
docker run my-app:v1.0

# Run with port mapping (host:container)
docker run -p 8080:3000 my-app:v1.0

# Run with environment variables
docker run -e DATABASE_HOST=localhost -e LOG_LEVEL=debug my-app:v1.0

# Run interactively (shell into it)
docker run -it my-app:v1.0 /bin/sh

# Run in the background
docker run -d --name my-app my-app:v1.0

# View logs
docker logs my-app

# Stop and remove
docker stop my-app && docker rm my-app
```

### Pushing to a Registry

```bash
# Tag for a registry
docker tag my-app:v1.0 registry.example.com/my-app:v1.0

# Push
docker push registry.example.com/my-app:v1.0

# Docker Hub specifically
docker tag my-app:v1.0 yourusername/my-app:v1.0
docker push yourusername/my-app:v1.0
```

### Using Images in Kubernetes

```yaml
spec:
  containers:
    - name: my-app
      image: my-app:v1.0              # local or registry image
      imagePullPolicy: IfNotPresent   # Always | IfNotPresent | Never
```

| imagePullPolicy | Behavior |
|-----------------|----------|
| `Always` | Pull from registry every time (default for `:latest` tag) |
| `IfNotPresent` | Use local cache if available (default for specific tags like `:v1.0`) |
| `Never` | Only use local images, never pull |

### For Local Development with Docker Desktop + Kubernetes

Docker Desktop shares its image cache with the built-in Kubernetes cluster. So if you build an image locally, Kubernetes can use it directly without pushing to a registry:

```bash
# Build locally
docker build -t my-job:v1.0 .

# Use it in a K8s manifest with imagePullPolicy: Never or IfNotPresent
```

```yaml
spec:
  containers:
    - name: my-job
      image: my-job:v1.0
      imagePullPolicy: Never         # don't try to pull, use local image
```

This is especially useful during the assessment — no need to push to Docker Hub.

### Private Registry Authentication

If pulling from a private registry, create an image pull secret:

```bash
kubectl create secret docker-registry my-registry-cred \
  --docker-server=registry.example.com \
  --docker-username=user \
  --docker-password=pass
```

```yaml
spec:
  imagePullSecrets:
    - name: my-registry-cred
  containers:
    - name: my-app
      image: registry.example.com/my-app:v1.0
```

---

## 5. Debugging Flow

When something goes wrong, follow this systematic approach.

### Step 1: Check Pod Status

```bash
kubectl get pods
```

```
NAME                  READY   STATUS             RESTARTS   AGE
my-app-abc123         1/1     Running            0          5m    ← healthy
my-app-def456         0/1     CrashLoopBackOff   3          2m    ← problem
my-app-ghi789         0/1     ImagePullBackOff   0          1m    ← problem
my-app-jkl012         0/1     Pending            0          30s   ← problem
my-app-mno345         0/1     Init:0/2           0          10s   ← init container running
```

### Common Pod Statuses and What They Mean

| Status | Meaning | Next Step |
|--------|---------|-----------|
| `Pending` | Pod can't be scheduled to a node | `kubectl describe pod` — check Events |
| `ContainerCreating` | Pulling image or setting up volumes | Wait, or check events if stuck |
| `Running` | Container is running | Check if it's actually healthy |
| `CrashLoopBackOff` | Container keeps crashing and restarting | `kubectl logs` — check app errors |
| `ImagePullBackOff` | Can't pull the container image | Check image name, tag, registry auth |
| `ErrImagePull` | Failed to pull image | Same as above |
| `Init:0/2` | Init containers are running (0 of 2 complete) | `kubectl logs <pod> -c <init-container>` |
| `OOMKilled` | Container exceeded memory limit | Increase memory limit or fix memory leak |
| `Error` | Container exited with non-zero code | `kubectl logs` — check app errors |
| `Terminating` | Pod is shutting down | Wait, or force delete if stuck |
| `Completed` | Container finished successfully (normal for Jobs) | This is fine for Jobs |

### Step 2: Describe the Pod

```bash
kubectl describe pod my-app-def456
```

This gives you everything: status, conditions, events, volumes, env vars. The **Events** section at the bottom is the most useful part.

**Example events for common problems:**

```
# ImagePullBackOff
Events:
  Warning  Failed     pull image "my-app:v9.9.9": not found
  Warning  Failed     Error: ErrImagePull
  Normal   BackOff    Back-off pulling image "my-app:v9.9.9"

# Pending (no resources)
Events:
  Warning  FailedScheduling  0/3 nodes are available: 3 Insufficient cpu

# CrashLoopBackOff
Events:
  Normal   Pulled     Container image "my-app:v1.0" already present
  Normal   Started    Started container my-app
  Warning  BackOff    Back-off restarting failed container
```

### Step 3: Check Logs

```bash
# Current container logs
kubectl logs my-app-def456

# Previous crashed container logs (critical for CrashLoopBackOff)
kubectl logs my-app-def456 --previous

# Logs from a specific container in a multi-container pod
kubectl logs my-app-def456 -c sidecar-container

# Follow logs in real time
kubectl logs my-app-def456 -f

# Logs from all pods matching a label
kubectl logs -l app=my-app --all-containers
```

### Step 4: Shell into the Pod (if it's running)

```bash
kubectl exec -it my-app-abc123 -- /bin/sh

# Once inside:
env                          # check environment variables
cat /etc/app/config/app.conf # check mounted config files
curl localhost:3000/healthz  # test the app internally
ping postgres-service        # test DNS resolution
nc -z postgres-service 5432  # test TCP connectivity
```

### Debugging Specific Problems

#### CrashLoopBackOff

The container starts, crashes, K8s restarts it, it crashes again, repeat with increasing backoff delays.

```bash
# 1. Check what the app printed before dying
kubectl logs <pod> --previous

# 2. Common causes:
#    - App error (null pointer, missing config, can't connect to DB)
#    - Missing environment variable or secret
#    - Wrong command/args in the YAML
#    - Port conflict
#    - OOM (check resource limits)

# 3. If you need to debug interactively, override the command:
kubectl run debug-pod --image=my-app:v1.0 --command -- sleep 3600
kubectl exec -it debug-pod -- /bin/sh
# Now you're inside the same image but it won't crash because it's just sleeping
```

#### ImagePullBackOff

K8s can't download the container image.

```bash
# 1. Check the exact error
kubectl describe pod <pod> | grep -A5 "Events"

# 2. Common causes:
#    - Typo in image name or tag
#    - Image doesn't exist in the registry
#    - Private registry without imagePullSecrets
#    - Network issue reaching the registry

# 3. Verify the image exists locally
docker images | grep my-app

# 4. Verify you can pull it
docker pull my-app:v1.0

# 5. For local images, make sure imagePullPolicy is not "Always"
```

#### Pending

Pod can't be scheduled to any node.

```bash
# 1. Check why
kubectl describe pod <pod> | grep -A5 "Events"

# 2. Common causes:
#    - Not enough CPU/memory on any node (reduce resource requests)
#    - Node selector or affinity doesn't match any node
#    - PersistentVolumeClaim can't be bound
#    - Taint on nodes that the pod doesn't tolerate

# 3. Check node resources
kubectl describe node <node-name> | grep -A5 "Allocated resources"
```

#### Job Failures

```bash
# Check job status
kubectl describe job my-job

# See all pods the job created (including failed ones)
kubectl get pods --selector=job-name=my-job

# Check logs from each attempt
kubectl logs my-job-abc123    # first attempt
kubectl logs my-job-def456    # second attempt (if restartPolicy: Never)
```

---

## 6. Working with APIs and API Keys

The assessment provides an API key, so you'll likely need to make HTTP requests from within a container.

### Storing the API Key as a Secret

```bash
kubectl create secret generic api-credentials \
  --from-literal=API_KEY=sk-or-v1-your-key-here
```

### Using the API Key in a Job

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: api-caller
spec:
  template:
    spec:
      containers:
        - name: caller
          image: python:3.11-slim
          env:
            - name: API_KEY
              valueFrom:
                secretKeyRef:
                  name: api-credentials
                  key: API_KEY
          command: ["python", "-c"]
          args:
            - |
              import os
              import urllib.request
              import json

              api_key = os.environ["API_KEY"]

              req = urllib.request.Request(
                  "https://api.example.com/data",
                  headers={
                      "Authorization": f"Bearer {api_key}",
                      "Content-Type": "application/json"
                  }
              )

              with urllib.request.urlopen(req) as resp:
                  data = json.loads(resp.read())
                  print(json.dumps(data, indent=2))
      restartPolicy: Never
  backoffLimit: 2
```

### Using curl from a Container

For quick tests, you can use a lightweight image with curl:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: api-test
spec:
  containers:
    - name: curl
      image: curlimages/curl:latest
      command: ["sh", "-c"]
      args:
        - |
          curl -s -H "Authorization: Bearer $API_KEY" \
               -H "Content-Type: application/json" \
               https://api.example.com/data
      env:
        - name: API_KEY
          valueFrom:
            secretKeyRef:
              name: api-credentials
              key: API_KEY
  restartPolicy: Never
```

### Parsing API Responses in Python

```python
import json
import os
import urllib.request

api_key = os.environ["API_KEY"]
base_url = "https://api.example.com"

def make_request(endpoint, method="GET", body=None):
    """Make an authenticated API request."""
    url = f"{base_url}{endpoint}"
    data = json.dumps(body).encode() if body else None

    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        method=method
    )

    try:
        with urllib.request.urlopen(req) as resp:
            status = resp.status
            response_data = json.loads(resp.read())
            print(f"{method} {endpoint} → {status}")
            return response_data
    except urllib.error.HTTPError as e:
        print(f"Error {e.code}: {e.read().decode()}")
        raise

# GET request
data = make_request("/items")

# POST request
result = make_request("/items", method="POST", body={
    "name": "test",
    "value": 42
})

# Handle paginated responses
all_items = []
page = 1
while True:
    resp = make_request(f"/items?page={page}&limit=100")
    all_items.extend(resp["items"])
    if not resp.get("has_more"):
        break
    page += 1

print(f"Total items: {len(all_items)}")
```

### Common API Patterns in Jobs

```yaml
# Pattern: Fetch data, process it, post results
apiVersion: batch/v1
kind: Job
metadata:
  name: data-pipeline
spec:
  template:
    spec:
      containers:
        - name: pipeline
          image: python:3.11-slim
          env:
            - name: API_KEY
              valueFrom:
                secretKeyRef:
                  name: api-credentials
                  key: API_KEY
            - name: API_BASE_URL
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: API_BASE_URL
          command: ["python", "-c"]
          args:
            - |
              import os, json, urllib.request

              api_key = os.environ["API_KEY"]
              base_url = os.environ["API_BASE_URL"]

              # Step 1: Fetch data
              req = urllib.request.Request(
                  f"{base_url}/tasks",
                  headers={"Authorization": f"Bearer {api_key}"}
              )
              with urllib.request.urlopen(req) as resp:
                  tasks = json.loads(resp.read())

              print(f"Fetched {len(tasks)} tasks")

              # Step 2: Process
              results = []
              for task in tasks:
                  result = {"id": task["id"], "processed": True}
                  results.append(result)

              # Step 3: Post results
              req = urllib.request.Request(
                  f"{base_url}/results",
                  data=json.dumps(results).encode(),
                  headers={
                      "Authorization": f"Bearer {api_key}",
                      "Content-Type": "application/json"
                  },
                  method="POST"
              )
              with urllib.request.urlopen(req) as resp:
                  print(f"Posted results: {resp.status}")
      restartPolicy: Never
  backoffLimit: 3
```

---

## 7. kubectl Cheat Sheet

### Core Commands

```bash
# --- Get Resources ---
kubectl get pods                          # list pods in default namespace
kubectl get pods -n payments              # list pods in a specific namespace
kubectl get pods -A                       # list pods in ALL namespaces
kubectl get pods -o wide                  # show extra info (node, IP)
kubectl get pods -o yaml                  # full YAML output
kubectl get pods --show-labels            # show labels
kubectl get pods -l app=my-app            # filter by label
kubectl get pods --watch                  # live updates
kubectl get all                           # pods, services, deployments, etc.

# --- Apply / Create ---
kubectl apply -f manifest.yaml            # create or update from file
kubectl apply -f ./manifests/             # apply all files in a directory
kubectl create -f manifest.yaml           # create only (errors if exists)

# --- Describe (detailed info + events) ---
kubectl describe pod my-pod
kubectl describe job my-job
kubectl describe node my-node

# --- Logs ---
kubectl logs my-pod                       # current logs
kubectl logs my-pod --previous            # logs from previous crash
kubectl logs my-pod -c my-container       # specific container
kubectl logs my-pod -f                    # follow/stream
kubectl logs job/my-job                   # logs from a job's pod

# --- Exec (shell into a pod) ---
kubectl exec -it my-pod -- /bin/sh
kubectl exec -it my-pod -c my-container -- /bin/bash
kubectl exec my-pod -- env               # run a command without interactive shell

# --- Delete ---
kubectl delete pod my-pod
kubectl delete job my-job
kubectl delete -f manifest.yaml           # delete everything defined in the file

# --- Port Forward (access a pod locally) ---
kubectl port-forward my-pod 8080:3000     # localhost:8080 → pod:3000
kubectl port-forward svc/my-service 8080:80

# --- Quick Run (create a pod without YAML) ---
kubectl run test-pod --image=busybox --command -- sleep 3600
kubectl run curl-test --image=curlimages/curl --rm -it -- curl http://my-service

# --- Debugging ---
kubectl get events --sort-by=.metadata.creationTimestamp
kubectl top pods                          # CPU/memory usage (requires metrics-server)
kubectl top nodes
```

### Context and Namespace

```bash
# See current context
kubectl config current-context

# Switch namespace for all commands
kubectl config set-context --current --namespace=payments

# Shorthand: use -n flag
kubectl get pods -n payments
```

---

## 8. Practice Exercises

Complete these before starting the assessment timer. Each builds on the previous.

### Exercise 1: Basic Pod

Create a pod that prints "Hello from Kubernetes!" and exits.

```bash
# Try it yourself first, then check:
kubectl run hello --image=busybox --restart=Never --command -- echo "Hello from Kubernetes!"
kubectl logs hello
kubectl delete pod hello
```

### Exercise 2: Job with Multiple Completions

Create a Job that runs 3 times (one at a time), where each run prints the pod name and a timestamp.

<details>
<summary>Hint</summary>

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: multi-job
spec:
  completions: 3
  parallelism: 1
  template:
    spec:
      containers:
        - name: worker
          image: busybox
          command: ["sh", "-c", "echo Pod: $HOSTNAME at $(date); sleep 2"]
      restartPolicy: Never
```

</details>

### Exercise 3: ConfigMap + Secret + Job

1. Create a ConfigMap with `API_URL=https://httpbin.org`
2. Create a Secret with `API_KEY=test-key-123`
3. Create a Job that reads both and makes an HTTP request

<details>
<summary>Hint</summary>

```bash
kubectl create configmap api-config --from-literal=API_URL=https://httpbin.org
kubectl create secret generic api-secret --from-literal=API_KEY=test-key-123
```

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: api-job
spec:
  template:
    spec:
      containers:
        - name: caller
          image: curlimages/curl:latest
          command: ["sh", "-c"]
          args:
            - |
              echo "URL: $API_URL"
              echo "Key: $API_KEY"
              curl -s -H "Authorization: Bearer $API_KEY" "$API_URL/get"
          env:
            - name: API_URL
              valueFrom:
                configMapKeyRef:
                  name: api-config
                  key: API_URL
            - name: API_KEY
              valueFrom:
                secretKeyRef:
                  name: api-secret
                  key: API_KEY
      restartPolicy: Never
```

</details>

### Exercise 4: Debug a Failing Pod

Apply this intentionally broken manifest and fix it:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: broken-pod
spec:
  containers:
    - name: app
      image: nginx:latesttttt
      ports:
        - containerPort: 80
      env:
        - name: CONFIG
          valueFrom:
            configMapKeyRef:
              name: nonexistent-config
              key: SOME_KEY
```

Practice your debugging flow:
1. `kubectl get pods` — what status do you see?
2. `kubectl describe pod broken-pod` — what do the events say?
3. Fix the issues and re-apply

<details>
<summary>Issues to Fix</summary>

1. Image tag `latesttttt` doesn't exist → change to `latest`
2. References a ConfigMap `nonexistent-config` that doesn't exist → either create the ConfigMap or remove the env var

</details>

### Exercise 5: Full Pipeline Job

Build a complete pipeline: create a Docker image that fetches data from an API, processes it, and outputs results. Deploy it as a Kubernetes Job.

1. Write a Python script that calls `https://httpbin.org/json` and prints the response
2. Write a Dockerfile for it
3. Build the image locally
4. Write a Job manifest that runs it with proper resource limits
5. Deploy, check logs, verify success

This mirrors what the actual assessment is likely to involve.

---

## Quick Reference: Assessment Day Checklist

Before starting the timer:

- [ ] Docker Desktop running with Kubernetes enabled
- [ ] `kubectl cluster-info` returns successfully
- [ ] `kubectl get nodes` shows a Ready node
- [ ] Git repo initialized and you know how to commit/push
- [ ] Claude Code installed and working
- [ ] Comfortable creating Jobs, reading logs, debugging pods

During the assessment:

- [ ] Read the full problem before writing code
- [ ] Get something working first, commit it, then improve
- [ ] Use `kubectl describe` and `kubectl logs` when things break
- [ ] Commit frequently — your last commit within 3 hours is what counts
- [ ] Don't forget `imagePullPolicy: Never` if using locally built images