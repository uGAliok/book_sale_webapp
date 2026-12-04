#!/usr/bin/env bash
# Непрерывно шлет запросы через Envoy-прокси (Gateway eg) и печатает, какая версия бэкенда ответила.
# Сам пробрасывает локальный порт к Envoy, если он еще не проброшен.
#
#   k8s/strategies/traffic.sh                                  обычные запросы
#   HEADER='x-user-group: beta' k8s/strategies/traffic.sh       запросы с заголовком (A/B)
#   RATE=0.5 k8s/strategies/traffic.sh                          пауза между запросами, сек
set -uo pipefail

NS="deploy-demo"
EG_NS="envoy-gateway-system"
PORT="${PORT:-8888}"
RATE="${RATE:-0.3}"
HEADER="${HEADER:-}"
URL="http://localhost:${PORT}/health"

# Порт уже проброшен (например, вторым запуском скрипта) - пользуемся им
if ! curl -s -o /dev/null "$URL" 2>/dev/null; then
  SVC="$(kubectl get svc -n "$EG_NS" -l gateway.envoyproxy.io/owning-gateway-name=eg -o jsonpath='{.items[0].metadata.name}')"
  if [[ -z "$SVC" ]]; then
    echo "Не найден Envoy-прокси для Gateway eg. Проверьте: kubectl get gateway -n $NS" >&2
    exit 1
  fi
  kubectl port-forward -n "$EG_NS" "svc/$SVC" "${PORT}:80" >/dev/null 2>&1 &
  PF_PID=$!
  trap 'kill $PF_PID 2>/dev/null' EXIT
  for _ in $(seq 1 30); do curl -s -o /dev/null "$URL" && break; sleep 0.5; done
fi

echo "Запросы на $URL ${HEADER:+с заголовком $HEADER}. Ctrl+C - остановить"
while :; do
  body="$(curl -s -m 2 ${HEADER:+-H "$HEADER"} "$URL")"
  version="$(echo "$body" | sed -n 's/.*"version":"\([^"]*\)".*/\1/p')"
  instance="$(echo "$body" | sed -n 's/.*"instance":"\([^"]*\)".*/\1/p')"
  printf '%s | version=%s | %s\n' "$(date +%H:%M:%S)" "${version:-нет ответа}" "${instance:-$body}"
  sleep "$RATE"
done
