import logging
from typing import Any

import redis
from redis.exceptions import ResponseError

from config import (
    CONSUMER_NAME,
    GROUP_NAME,
    NEW_MESSAGES_BLOCK_MS,
    ORDERS_STREAM,
    PENDING_BLOCK_MS,
    PENDING_IDLE_MS,
    READ_BATCH_SIZE,
)

logger = logging.getLogger(__name__)

StreamResponse = list[tuple[str, list[tuple[str, dict[str, Any]]]]]


def ensure_group(redis_client: redis.Redis) -> None:
    try:
        redis_client.xgroup_create(
            name=ORDERS_STREAM,
            groupname=GROUP_NAME,
            id="0",
            mkstream=True,
        )
        logger.info("Created consumer group stream=%s group=%s", ORDERS_STREAM, GROUP_NAME)
    except ResponseError as ex:
        if "BUSYGROUP" not in str(ex):
            raise

        logger.info("Consumer group already exists stream=%s group=%s", ORDERS_STREAM, GROUP_NAME)


def has_messages(response: StreamResponse | None) -> bool:
    if not response:
        return False

    return any(messages for _stream, messages in response)


def read_pending_messages(redis_client: redis.Redis) -> StreamResponse:
    return redis_client.xreadgroup(
        groupname=GROUP_NAME,
        consumername=CONSUMER_NAME,
        streams={ORDERS_STREAM: "0"},
        count=READ_BATCH_SIZE,
        block=PENDING_BLOCK_MS,
    )


def claim_idle_messages(redis_client: redis.Redis) -> StreamResponse:
    result = redis_client.xautoclaim(
        name=ORDERS_STREAM,
        groupname=GROUP_NAME,
        consumername=CONSUMER_NAME,
        min_idle_time=PENDING_IDLE_MS,
        start_id="0-0",
        count=READ_BATCH_SIZE,
    )

    messages = result[1] if len(result) > 1 else []

    if messages:
        logger.info("Claimed idle pending messages count=%s", len(messages))

    return [(ORDERS_STREAM, messages)]


def read_new_messages(redis_client: redis.Redis) -> StreamResponse:
    return redis_client.xreadgroup(
        groupname=GROUP_NAME,
        consumername=CONSUMER_NAME,
        streams={ORDERS_STREAM: ">"},
        count=READ_BATCH_SIZE,
        block=NEW_MESSAGES_BLOCK_MS,
    )


def ack_message(redis_client: redis.Redis, message_id: str) -> None:
    redis_client.xack(ORDERS_STREAM, GROUP_NAME, message_id)