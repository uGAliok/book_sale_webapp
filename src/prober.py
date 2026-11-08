import logging
import os
import time
import urllib.request

from prometheus_client import Counter, Histogram, disable_created_metrics, start_http_server

disable_created_metrics()

PROBE_URL = os.getenv("PROBE_URL", "http://frontend/api/v1/books/")
PROBE_INTERVAL = float(os.getenv("PROBE_INTERVAL", "2"))
PROBE_TIMEOUT = float(os.getenv("PROBE_TIMEOUT", "2"))

PROBES = Counter("bookstore_probe_total", "Проверки доступности приложения", ["result"])
PROBE_DURATION = Histogram("bookstore_probe_duration_seconds", "Время ответа на проверку", buckets=(0.05, 0.1, 0.25, 0.5, 1, 2))


def probe() -> None:
    # Запрос как от пользователя
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(PROBE_URL, timeout=PROBE_TIMEOUT) as response:
            ok = response.status == 200
    except Exception as error:
        logging.warning("Probe failed: %s", error)
        ok = False
    PROBE_DURATION.observe(time.perf_counter() - start)
    PROBES.labels("success" if ok else "failure").inc()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for result in ("success", "failure"):
        PROBES.labels(result)
    start_http_server(9100)
    while True:
        probe()
        time.sleep(PROBE_INTERVAL)
