# Blue-Green Deployment Design

## 1. Strategy
Two identical copies of the API run side by side: `api-blue` (:8001) and `api-green` (:8002), both built from the same Dockerfile and sharing one Redis. nginx (:8080) is the only endpoint clients use, and its upstream points at exactly one of them. The idle copy is where a new version is started and checked before any user traffic reaches it.

## 2. Cutover
`deployment/switch_traffic.sh` comments out the active `server` line in `deployment/nginx/nginx.conf`, enables the other, and runs `nginx -s reload`. A reload starts new workers with the new config while old workers finish their in-flight requests and then exit, so no connection is cut and no request is dropped.

## 3. Health gate and rollback
Before editing the config the script polls `/health` on the target version for up to 40 seconds and aborts, staying on the current version, if it never answers 200. Rollback is the same script run again, since the previous version is still running.

## 4. Mapping to Kubernetes
The nginx upstream becomes a Service whose selector points at one of two Deployments (labels `version: blue` / `version: green`). Cutover is patching the selector, the health gate is a readiness probe, and rollback is patching it back.

## 5. Evidence
Run the load test through :8080 while switching, then record the output:
```bash
python tests/test_performance.py --n 2000 --url http://localhost:8080 &
bash deployment/switch_traffic.sh
wait
```
Add the terminal capture here, including the `errors` count from `results.json`.
