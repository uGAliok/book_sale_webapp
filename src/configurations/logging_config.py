import json
import logging
import socket
import sys
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    # Каждая запись лога превращается в одну строку JSON
    def __init__(self, service_name: str, service_version: str, environment: str):
        super().__init__()
        self.static_fields = {"service.name": service_name, "service.version": service_version, "deployment.environment.name": environment, "host.name": socket.gethostname()}

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            "message": record.getMessage(),
            "logger": record.name,
            **self.static_fields,
        }
        entry.update(getattr(record, "fields", {}))  # поля из extra={"fields": {...}}
        if record.exc_info:
            exc_type, exc_value, _ = record.exc_info
            entry["error.type"] = exc_type.__name__
            entry["error.message"] = str(exc_value)
            entry["error.stack"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False, default=str)


def setup_logging(level: str, service_name: str, service_version: str, environment: str, sql_echo: bool = False) -> None:
    # Все логи пишутся в stdout по одной строке JSON на запись
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(service_name, service_version, environment))
    logging.basicConfig(level=level.upper(), handlers=[handler], force=True)

    if sql_echo:
        logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO)
