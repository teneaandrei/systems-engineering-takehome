import json
import logging
from typing import Any

import redis

from config import CONSUMER_NAME, REDIS_URL
from ledger import already_processed, record_ledger_once
from logging_config import configure_logging
from payments import charge_with_retries
from stream import (
    ack_message,
    claim_idle_messages,
    ensure_group,
    has_messages,
    read_new_messages,
    read_pending_messages,
)

logger = logging.getLogger(__name__)

redis_client = redis.from_url(REDIS_URL, decode_responses=True)


def process_message(message_id: str, fields: dict[str, Any]) -> None:
    """
    Processes one order message.

    The message is acknowledged only after the payment succeeds and the ledger
    update completes. Redis-side idempotency prevents duplicate ledger updates
    when messages are redelivered.
    """
    order = json.loads(fields["data"])
    order_id = order["order_id"]
    customer_id = order["customer_id"]
    amount_cents = order["amount_cents"]

    if already_processed(redis_client, order_id):
        ack_message(redis_client, message_id)
        logger.info("Duplicate ignored order_id=%s message_id=%s", order_id, message_id)
        return

    if not charge_with_retries(order):
        logger.error(
            "Payment failed after retries; leaving message pending order_id=%s message_id=%s",
            order_id,
            message_id,
        )
        return

    inserted = record_ledger_once(redis_client, order)
    ack_message(redis_client, message_id)

    if inserted:
        logger.info(
            "Processed order_id=%s customer_id=%s amount_cents=%s message_id=%s",
            order_id,
            customer_id,
            amount_cents,
            message_id,
        )
    else:
        logger.info("Order already recorded order_id=%s message_id=%s", order_id, message_id)


def main() -> None:
    configure_logging()
    logger.info("Worker started consumer=%s", CONSUMER_NAME)

    ensure_group(redis_client)

    while True:
        response = read_pending_messages(redis_client)

        if not has_messages(response):
            response = claim_idle_messages(redis_client)

        if not has_messages(response):
            response = read_new_messages(redis_client)

        if not has_messages(response):
            continue

        for _stream, messages in response:
            for message_id, fields in messages:
                process_message(message_id, fields)


if __name__ == "__main__":
    main()