#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Use the namespace already assigned by the course.
kubectl get deployment bestcars --ignore-not-found >/dev/null
if [[ -z "$(kubectl get secret bestcars-django --ignore-not-found -o name)" ]]; then
  openssl rand -hex 32 | tr -d '\n' | kubectl create secret generic bestcars-django --from-file=key=/dev/stdin
fi
export IMAGE_TAG=${IMAGE_TAG:-$(git rev-parse HEAD)}
if [[ -z "${IMAGE_PREFIX:-}" ]]; then
  : "${SN_ICR_NAMESPACE:?Set IMAGE_PREFIX to a registry containing the capstone images}"
  export IMAGE_PREFIX="us.icr.io/$SN_ICR_NAMESPACE"
  # Compose reads the secret variable even when only building images.
  export DJANGO_SECRET_KEY="${DJANGO_SECRET_KEY:-$(openssl rand -hex 32)}"
  docker compose build web api sentiment
  docker compose push web api sentiment
fi
prefix=$IMAGE_PREFIX
tag=$IMAGE_TAG
storage_patch=()
session_filter=(cat)
if [[ "${LAB_SESSION_STORAGE:-0}" == 1 ]]; then
  # Omit the PVC and use a pod-local volume in lab clusters without a provisioner.
  session_filter=(awk '
    !after_claim { if ($0 == "---") after_claim=1; next }
    /^( *)persistentVolumeClaim: / {sub(/persistentVolumeClaim:.*/, "emptyDir: {}")}
    { print }
  ')
fi
if [[ -n "${SN_ICR_NAMESPACE:-}" ]]; then
  storage_patch=(-e '/^  accessModes:/a\  storageClassName: skills-network-learner')
fi
sed "${storage_patch[@]}" -e "s|WEB_IMAGE|$prefix/web:$tag|" -e "s|API_IMAGE|$prefix/api:$tag|" \
    -e "s|SENTIMENT_IMAGE|$prefix/sentiment:$tag|" deploy/lab.yaml | "${session_filter[@]}" | kubectl apply -f -
if ! kubectl rollout status deploy/bestcars --timeout=5m; then
  kubectl get pods -l app=bestcars
  kubectl describe pods -l app=bestcars
  exit 1
fi
echo 'Use Launch Application on port 8000 for Django or 5000 for the sentiment service.'
echo 'Leave this terminal running while using the lab URLs.'
exec kubectl port-forward service/bestcars --address=0.0.0.0 8000:8000 5000:5000
