#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Use the namespace already assigned by the course.
kubectl get deployment bestcars --ignore-not-found >/dev/null
if [[ -z "$(kubectl get secret bestcars-django --ignore-not-found -o name)" ]]; then
  openssl rand -hex 32 | tr -d '\n' | kubectl create secret generic bestcars-django --from-file=key=/dev/stdin
fi
prefix=${IMAGE_PREFIX:-ghcr.io/yuhh1/xrwvm-fullstack_developer_capstone}
tag=${IMAGE_TAG:-$(git rev-parse HEAD)}
sed -e "s|WEB_IMAGE|$prefix/web:$tag|" -e "s|API_IMAGE|$prefix/api:$tag|" \
    -e "s|SENTIMENT_IMAGE|$prefix/sentiment:$tag|" deploy/lab.yaml | kubectl apply -f -
if ! kubectl rollout status deploy/bestcars --timeout=5m; then
  kubectl get pods -l app=bestcars
  kubectl describe pods -l app=bestcars
  exit 1
fi
echo 'Use Launch Application on port 8000 for Django or 5000 for the sentiment service.'
echo 'Leave this terminal running while using the lab URLs.'
exec kubectl port-forward service/bestcars --address=0.0.0.0 8000:8000 5000:5000
