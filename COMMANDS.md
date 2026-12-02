# Copy-Paste Command Sequence (DevOps CIA 3 Assessment)

Run all commands from inside the `cia3-devops/` directory in macOS Terminal.

---

## 0. Pre-Flight Check & Directory

```bash
cd cia3-devops
kubectl config use-context docker-desktop
kubectl get nodes
```

---

## 1. Docker Build & Local Verification

```bash
docker build -t cia3-web:v1 .
docker images cia3-web
docker run --rm -d --name cia3-test -p 5000:5000 cia3-web:v1
curl -s http://localhost:5000/health
echo ""
curl -s http://localhost:5000/config
echo ""
open http://localhost:5000/
docker stop cia3-test
```

---

## 2. Task 1 — Deployment (4 marks)

```bash
kubectl apply -f k8s/deployment.yaml
kubectl rollout status deployment/web-app
kubectl get deployments,pods -l app=web-app
```

---

## 3. Task 2 — Service (3 marks)

```bash
kubectl apply -f k8s/service.yaml
kubectl get svc web-service
kubectl get endpoints web-service
curl -s http://localhost:30080/health
echo ""
curl -s http://localhost:30080/config
echo ""
open http://localhost:30080/
```

*(Alternative if NodePort `30080` is blocked — run in a separate terminal tab:)*

```bash
kubectl port-forward svc/web-service 8080:80
```

---

## 4. Task 3 — ConfigMap (3 marks)

```bash
kubectl apply -f k8s/configmap.yaml
kubectl get configmap app-config
kubectl rollout restart deployment/web-app
kubectl rollout status deployment/web-app
curl -s http://localhost:30080/config
echo ""
open http://localhost:30080/
```

---

## 5. Task 4 — Secret (3 marks)

```bash
kubectl apply -f k8s/secret.yaml
kubectl get secret app-secret
kubectl rollout restart deployment/web-app
kubectl rollout status deployment/web-app
curl -s http://localhost:30080/config
echo ""
open http://localhost:30080/
```

---

## 6. Task 5 — Job (3 marks)

```bash
kubectl apply -f k8s/job.yaml
kubectl wait --for=condition=complete job/app-job --timeout=60s
kubectl get jobs app-job
kubectl logs job/app-job
```

---

## 7. Task 6 — CronJob (3 marks)

```bash
kubectl apply -f k8s/cronjob.yaml
kubectl get cronjob app-cronjob
```

Wait ~65 seconds for the first scheduled execution, then run:

```bash
kubectl get jobs
kubectl get pods -l job-name --sort-by=.metadata.creationTimestamp
LATEST_CRON_POD=$(kubectl get pods -l job-name --sort-by=.metadata.creationTimestamp -o jsonpath='{.items[-1].metadata.name}')
kubectl logs "$LATEST_CRON_POD"
```

---

## 8. Task 7 — Controlled Troubleshooting Demo (4 marks)

```bash
kubectl set image deployment/web-app web=cia3-web:invalid
sleep 10
kubectl get pods -l app=web-app
FAILING_POD=$(kubectl get pods -l app=web-app --sort-by=.metadata.creationTimestamp -o jsonpath='{.items[-1].metadata.name}')
kubectl describe pod "$FAILING_POD"
kubectl get events --sort-by=.lastTimestamp | tail -n 15
```

Restore working image and verify recovery:

```bash
kubectl rollout undo deployment/web-app
kubectl rollout status deployment/web-app
kubectl get pods -l app=web-app
curl -s http://localhost:30080/health
echo ""
```

---

## 9. Task 8 — Final Demonstration & Verification (2 marks)

```bash
kubectl get all
kubectl get configmap app-config
kubectl get secret app-secret
kubectl exec deployment/web-app -- printenv | grep -E 'APP_NAME|APP_ENV|APP_VERSION'
curl -s http://localhost:30080/health
echo ""
curl -s http://localhost:30080/config
echo ""
```

---

## 10. Cleanup (After Assessment)

```bash
kubectl delete -f k8s/cronjob.yaml --ignore-not-found
kubectl delete -f k8s/job.yaml --ignore-not-found
kubectl delete -f k8s/secret.yaml --ignore-not-found
kubectl delete -f k8s/configmap.yaml --ignore-not-found
kubectl delete -f k8s/service.yaml --ignore-not-found
kubectl delete -f k8s/deployment.yaml --ignore-not-found
docker rmi cia3-web:v1
```
