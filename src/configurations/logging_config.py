import logging
import sys


def setup_logging(level: str, sql_echo: bool = False) -> None:
    # Все логи пишутся потоком в stdout, файлами логов приложение не управляет
    logging.basicConfig(level=level.upper(), format="%(asctime)s %(levelname)s [%(name)s] %(message)s", stream=sys.stdout, force=True)

    if sql_echo:
        logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO)
