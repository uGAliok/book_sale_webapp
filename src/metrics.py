from prometheus_client import Counter, Gauge, Histogram, disable_created_metrics

disable_created_metrics()

# Бизнес-метрики
SELLERS_REGISTERED = Counter("bookstore_sellers_registered_total", "Успешно зарегистрированные продавцы")
BOOKS_LISTED = Counter("bookstore_books_listed_total", "Книги, выставленные на продажу")
BOOKS_DELISTED = Counter("bookstore_books_delisted_total", "Книги, снятые с продажи")
OPERATIONS_REJECTED = Counter("bookstore_operations_rejected_total", "Операции, отклоненные бизнес-правилами", ["operation", "reason"])
BOOK_PAGES = Histogram("bookstore_book_pages", "Объем выставленных книг в страницах", buckets=(50, 100, 200, 300, 500, 800, 1200))

# Пул соединений с базой
DB_POOL_IN_USE = Gauge("bookstore_db_pool_connections_in_use", "Соединения пула, занятые запросами")
DB_POOL_IDLE = Gauge("bookstore_db_pool_connections_idle", "Свободные соединения в пуле")

# Все допустимые сочетания лейблов
for operation, reason in [("register_seller", "duplicate_email"), ("update_seller", "duplicate_email"), ("create_book", "seller_not_found"), ("update_book", "seller_not_found")]:
    OPERATIONS_REJECTED.labels(operation, reason)
