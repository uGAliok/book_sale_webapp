#!/usr/bin/env bash
# Убирает приложение и маршруты предыдущей стратегии
set -euo pipefail
NS="deploy-demo"

kubectl delete httproute backend -n "$NS" --ignore-not-found
kubectl delete deployment backend backend-v1 backend-v2 -n "$NS" --ignore-not-found
kubectl delete service backend backend-v1 backend-v2 -n "$NS" --ignore-not-found
echo "Можно применять следующую стратегию."
