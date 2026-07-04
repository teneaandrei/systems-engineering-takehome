from typing import Any

import redis

from config import LEDGER_KEY_PREFIX, PROCESSED_COUNT_KEY, PROCESSED_ORDERS_SET

LEDGER_SCRIPT = """
local processed_key = KEYS[1]
local ledger_key = KEYS[2]
local processed_count_key = KEYS[3]
local order_id = ARGV[1]
local amount = tonumber(ARGV[2])

if redis.call("SISMEMBER", processed_key, order_id) == 1 then
    return 0
end

redis.call("SADD", processed_key, order_id)
redis.call("INCRBY", ledger_key, amount)
redis.call("INCR", processed_count_key)

return 1
"""


def already_processed(redis_client: redis.Redis, order_id: str) -> bool:
    return bool(redis_client.sismember(PROCESSED_ORDERS_SET, order_id))


def record_ledger_once(redis_client: redis.Redis, order: dict[str, Any]) -> bool:
    """
    Atomically records the charge in the customer ledger.

    Duplicate order IDs are ignored so redelivered messages do not inflate
    the charged amount.
    """
    inserted = redis_client.eval(
        LEDGER_SCRIPT,
        3,
        PROCESSED_ORDERS_SET,
        f"{LEDGER_KEY_PREFIX}{order['customer_id']}",
        PROCESSED_COUNT_KEY,
        order["order_id"],
        order["amount_cents"],
    )

    return bool(inserted)