import logging
import time
from typing import Any

import requests

from config import (
    PAYMENT_BACKOFF_BASE_SECONDS,
    PAYMENT_BACKOFF_MAX_SECONDS,
    PAYMENT_MAX_ATTEMPTS,
    PAYMENT_TIMEOUT_SECONDS,
    PAYMENTS_URL,
)

logger = logging.getLogger(__name__)


def charge_with_retries(order: dict[str, Any]) -> bool:
    payload = {
        "order_id": order["order_id"],
        "amount_cents": order["amount_cents"],
    }

    for attempt in range(1, PAYMENT_MAX_ATTEMPTS + 1):
        try:
            response = requests.post(
                f"{PAYMENTS_URL}/charge",
                json=payload,
                timeout=PAYMENT_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return True
        except requests.RequestException as ex:
            sleep_seconds = min(
                PAYMENT_BACKOFF_BASE_SECONDS * (2 ** (attempt - 1)),
                PAYMENT_BACKOFF_MAX_SECONDS,
            )

            logger.warning(
                "Payment failed order_id=%s attempt=%s/%s retry_in_seconds=%.2f error=%s",
                order["order_id"],
                attempt,
                PAYMENT_MAX_ATTEMPTS,
                sleep_seconds,
                ex,
            )

            time.sleep(sleep_seconds)

    return False