import os
import socket

REDIS_URL: str = os.environ["REDIS_URL"]
PAYMENTS_URL: str = os.environ["PAYMENTS_URL"]

ORDERS_STREAM: str = os.getenv("ORDERS_STREAM", "orders")
GROUP_NAME: str = os.getenv("GROUP_NAME", "order-workers")
CONSUMER_NAME: str = os.getenv("CONSUMER_NAME", socket.gethostname())

PAYMENT_TIMEOUT_SECONDS: float = float(os.getenv("PAYMENT_TIMEOUT_SECONDS", "2"))
PAYMENT_MAX_ATTEMPTS: int = int(os.getenv("PAYMENT_MAX_ATTEMPTS", "10"))
PAYMENT_BACKOFF_BASE_SECONDS: float = float(os.getenv("PAYMENT_BACKOFF_BASE_SECONDS", "0.25"))
PAYMENT_BACKOFF_MAX_SECONDS: float = float(os.getenv("PAYMENT_BACKOFF_MAX_SECONDS", "2"))

READ_BATCH_SIZE: int = int(os.getenv("READ_BATCH_SIZE", "10"))
PENDING_BLOCK_MS: int = int(os.getenv("PENDING_BLOCK_MS", "100"))
NEW_MESSAGES_BLOCK_MS: int = int(os.getenv("NEW_MESSAGES_BLOCK_MS", "5000"))

PROCESSED_ORDERS_SET: str = os.getenv("PROCESSED_ORDERS_SET", "processed_orders")
PROCESSED_COUNT_KEY: str = os.getenv("PROCESSED_COUNT_KEY", "processed_count")
LEDGER_KEY_PREFIX: str = os.getenv("LEDGER_KEY_PREFIX", "ledger:")
PENDING_IDLE_MS: int = int(os.getenv("PENDING_IDLE_MS", "1000"))