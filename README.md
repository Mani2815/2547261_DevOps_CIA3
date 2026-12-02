# DevOps CIA 3 — Docker & Kubernetes Web Application

## Project Objective

Build, containerize, deploy, configure, monitor, and troubleshoot a minimal Python 3.12 Flask status dashboard on Kubernetes (Docker Desktop on macOS) for the MCA DevOps CIA 3 Kubernetes Practical Assessment at CHRIST (Deemed to be University).

The application dynamically reads configuration from a Kubernetes `ConfigMap` (`app-config`) and checks for credential presence from a `Secret` (`app-secret`) without ever exposing secret values in the UI, API responses, or logs.

## Project Structure

```text
cia3-devops/
├── app.py
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── templates/
│   └── index.html
├── static/
│   └── style.css
├── k8s/
│   ├── deployment.yaml
│   ├── service.yaml
│   ├── configmap.yaml
│   ├── secret.yaml
│   ├── job.yaml
│   └── cronjob.yaml
├── README.md
└── COMMANDS.md
```

## Prerequisites

- macOS (Apple Silicon ARM64 or Intel)
- **Docker Desktop for Mac** installed and running
- **Kubernetes enabled** in Docker Desktop (`Settings -> Kubernetes -> Enable Kubernetes`)
- `kubectl` installed and pointing to `docker-desktop`
- `curl` (preinstalled on macOS) and a web browser

Verify cluster readiness:

```bash
kubectl config use-context docker-desktop
kubectl get nodes
```

Expected output: A single node (`docker-desktop`) in `Ready` state.

---

## Docker Build and Local Test

Navigate into the project directory:

```bash
cd cia3-devops
```

Build the image (natively builds for ARM64 on Apple Silicon using `python:3.12-slim`):

```bash
docker build -t cia3-web:v1 .
```

Run and test the container locally:

```bash
docker run --rm -p 5000:5000 cia3-web:v1
```

In a second terminal, verify all endpoints:

```bash
curl -s http://localhost:5000/health
curl -s http://localhost:5000/config
```

Open `http://localhost:5000/` in your browser. Press `Ctrl+C` in the container terminal to stop it before moving to Kubernetes.

> **Expected Output (before ConfigMap/Secret):**
> - `/health` returns `{"hostname":"...","status":"healthy"}` with HTTP 200.
> - `/config` returns `"configmap_loaded": false`, `"secrets_configured": false`, and default values (`app_env: "development"`, `app_version: "0.1-default"`).

---

## Kubernetes Setup & Task-Wise Execution

### Task 1 — Deployment (4 marks)

Deploy the application (`web-app`) before creating the ConfigMap or Secret. Because `envFrom` marks both as `optional: true`, the Pod starts cleanly using defaults.

```bash
kubectl apply -f k8s/deployment.yaml
kubectl rollout status deployment/web-app
kubectl get deployments,pods -l app=web-app
```

Expected output: `deployment.apps/web-app` shows `1/1` ready and Pod status is `Running` with `READY 1/1`.

### Task 2 — Service (3 marks)

Expose the Deployment with NodePort `30080`:

```bash
kubectl apply -f k8s/service.yaml
kubectl get svc web-service
kubectl get endpoints web-service
```

Test access via NodePort:

```bash
curl -s http://localhost:30080/health
```

If NodePort `localhost:30080` is unavailable in your Docker Desktop network setup, use `port-forward`:

```bash
kubectl port-forward svc/web-service 8080:80
```

Then open `http://localhost:8080/` (or `http://localhost:30080/`).

### Task 3 — ConfigMap (3 marks)

Apply `app-config` and restart the Deployment so the Pod loads the new environment variables:

```bash
kubectl apply -f k8s/configmap.yaml
kubectl get configmap app-config -o yaml
kubectl rollout restart deployment/web-app
kubectl rollout status deployment/web-app
```

Verify ConfigMap injection:

```bash
curl -s http://localhost:30080/config
```

Expected output: `app_name` is `"CIA 3 Web Application"`, `app_env` is `"production"`, `app_version` is `"1.0"`, and `configmap_loaded` is `true`.

### Task 4 — Secret (3 marks)

Apply `app-secret` (dummy demo credentials) and restart the Deployment:

```bash
kubectl apply -f k8s/secret.yaml
kubectl get secret app-secret
kubectl rollout restart deployment/web-app
kubectl rollout status deployment/web-app
```

Verify Secret availability without exposing values:

```bash
curl -s http://localhost:30080/config
```

Expected output: `secrets_configured` is `true`. Neither `DB_USERNAME` nor `DB_PASSWORD` appears in the webpage, `/config` JSON, or `kubectl logs`.

### Task 5 — Job (3 marks)

Run the one-time BusyBox health check Job against `http://web-service/health`:

```bash
kubectl apply -f k8s/job.yaml
kubectl wait --for=condition=complete job/app-job --timeout=60s
kubectl get jobs app-job
kubectl logs job/app-job
```

Expected output: `app-job` shows `COMPLETIONS 1/1`, and logs print the UTC timestamp, JSON health response, and `Health check succeeded. Job completed successfully.`

### Task 6 — CronJob (3 marks)

Schedule the minute-by-minute BusyBox health check CronJob:

```bash
kubectl apply -f k8s/cronjob.yaml
kubectl get cronjob app-cronjob
```

Wait ~60–75 seconds for the first scheduled run, then inspect:

```bash
kubectl get jobs --watch
kubectl get pods --selector=job-name --sort-by=.metadata.creationTimestamp
```

Inspect logs from the most recent CronJob Pod:

```bash
LATEST_CRON_POD=$(kubectl get pods -l job-name --sort-by=.metadata.creationTimestamp -o jsonpath='{.items[-1].metadata.name}')
kubectl logs "$LATEST_CRON_POD"
```

Expected output: Timestamp and `Scheduled health check succeeded.`

### Task 7 — Controlled Troubleshooting Demonstration (4 marks)

1. Intentionally break the Deployment with a non-existent image tag:

   ```bash
   kubectl set image deployment/web-app web=cia3-web:invalid
   ```

2. Observe the failing Pod (`ErrImagePull` / `ImagePullBackOff`):

   ```bash
   kubectl get pods -l app=web-app
   ```

3. Inspect the failing Pod's events and description:

   ```bash
   FAILING_POD=$(kubectl get pods -l app=web-app --sort-by=.metadata.creationTimestamp -o jsonpath='{.items[-1].metadata.name}')
   kubectl describe pod "$FAILING_POD"
   kubectl get events --sort-by=.lastTimestamp | tail -n 15
   ```

4. **Explanation for Viva (`ErrImagePull` vs `ImagePullBackOff`):**
   - `ErrImagePull`: Kubernetes tried to pull `cia3-web:invalid` because the tag does not exist locally (and `IfNotPresent` fell back to pulling from Docker Hub, where `library/cia3-web:invalid` does not exist or requires auth).
   - `ImagePullBackOff`: After repeated pull failures, kubelet pauses with exponential backoff delays before retrying.
   - Note that the existing healthy Pod stays running during a `RollingUpdate` (`maxUnavailable: 25%` rounds down for 1 replica, keeping 1 Pod available while the new ReplicaSet Pod fails).

5. Restore the working revision with `rollout undo`:

   ```bash
   kubectl rollout undo deployment/web-app
   kubectl rollout status deployment/web-app
   ```

6. Verify recovery:

   ```bash
   kubectl get pods -l app=web-app
   curl -s http://localhost:30080/health
   curl -s http://localhost:30080/config
   ```

### Task 8 — Full Verification (2 marks)

```bash
kubectl get all
kubectl get configmap app-config
kubectl get secret app-secret
kubectl exec deployment/web-app -- printenv | grep -E 'APP_NAME|APP_ENV|APP_VERSION'
curl -s http://localhost:30080/health
curl -s http://localhost:30080/config
```

---

## Troubleshooting Local Image Availability on Docker Desktop

If `web-app` fails with `ErrImagePull` even for `cia3-web:v1`:

1. **Check context:** Ensure `kubectl` targets Docker Desktop, not Minikube or another cluster:
   ```bash
   kubectl config current-context
   ```
   Switch if needed: `kubectl config use-context docker-desktop`.
2. **Verify `imagePullPolicy: IfNotPresent`:** Already set in `k8s/deployment.yaml` so Kubernetes uses the local `cia3-web:v1` image instead of trying to pull from Docker Hub.
3. **Verify image exists in Docker Desktop's local store:**
   ```bash
   docker images cia3-web
   ```
   If missing, rebuild from `cia3-devops/`: `docker build -t cia3-web:v1 .`.
4. **Docker Desktop containerd image store mismatch:** If you have multiple Docker contexts (`docker context ls`), ensure you built with the `desktop-linux` or `default` context used by Docker Desktop (`docker context use desktop-linux` or `docker context use default`).

---

## Screenshot Checklist

1. **Docker Build & Local Test:** `docker build -t cia3-web:v1 .` + `docker images cia3-web` + local `curl` / browser at `localhost:5000`.
2. **Task 1 (Deployment):** `kubectl get deployments,pods -l app=web-app` showing `Running` (`1/1`) using defaults.
3. **Task 2 (Service & Dashboard):** `kubectl get svc web-service` + browser at `http://localhost:30080/` (or `http://localhost:8080/` via `port-forward`) showing `ConfigMap: Not Loaded` and `Secret: Not Configured`.
4. **Task 3 (ConfigMap):** `kubectl get configmap app-config` + refreshed browser showing `CIA 3 Web Application`, `production`, `1.0`, and `ConfigMap: Loaded`.
5. **Task 4 (Secret):** `kubectl get secret app-secret` + refreshed browser & `curl http://localhost:30080/config` showing `Secret Credentials: Configured` (hidden).
6. **Task 5 (Job):** `kubectl get jobs app-job` (`1/1`) + `kubectl logs job/app-job`.
7. **Task 6 (CronJob):** `kubectl get cronjob app-cronjob` + `kubectl get jobs` + `kubectl logs` of a CronJob Pod.
8. **Task 7 (Troubleshooting):** `kubectl get pods -l app=web-app` showing `ErrImagePull` / `ImagePullBackOff`, `kubectl describe pod` events section, and `kubectl rollout undo deployment/web-app` + recovered `Running` Pod.
9. **Task 8 (Final Summary):** `kubectl get all` showing all healthy resources.

---

## Cleanup Commands

Remove all Kubernetes resources created for this assessment:

```bash
kubectl delete -f k8s/cronjob.yaml --ignore-not-found
kubectl delete -f k8s/job.yaml --ignore-not-found
kubectl delete -f k8s/secret.yaml --ignore-not-found
kubectl delete -f k8s/configmap.yaml --ignore-not-found
kubectl delete -f k8s/service.yaml --ignore-not-found
kubectl delete -f k8s/deployment.yaml --ignore-not-found
```

Optionally remove the local Docker image:

```bash
docker rmi cia3-web:v1
```
