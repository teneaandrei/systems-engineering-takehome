# ADR - Improving the Order Processing Pipeline

## Status

Accepted

---

## Context

The original implementation processed Redis Stream messages directly without consumer groups or explicit acknowledgement.

This resulted in several reliability issues:

- the worker terminated whenever the payment service returned an error;
- transient downstream failures caused messages to be lost;
- duplicate deliveries could produce duplicate business effects;
- worker restarts could leave messages unprocessed.

The objective was to improve reliability while keeping the implementation simple and appropriate for the scope of the assignment.

---

## Decision

### Redis Consumer Groups

The worker now consumes orders using Redis Consumer Groups.

Consumer Groups provide explicit ownership of messages and allow work to remain pending until processing completes successfully.

This makes message processing resilient to worker failures and enables horizontal scaling by adding additional consumers to the same group.

---

### Acknowledge After Successful Processing

Messages are acknowledged (`XACK`) only after:

1. the payment request succeeds;
2. the ledger update completes successfully.

If processing fails before either step completes, the message remains pending and can be retried.

This avoids message loss caused by premature acknowledgement.

---

### Retry Policy

Communication with the payment service now includes:

- request timeouts;
- configurable retry attempts;
- exponential backoff.

This improves resilience against temporary downstream failures without immediately abandoning work.

---

### Recovering Pending Messages

When a worker restarts, previously pending messages could remain assigned to the terminated consumer.

To address this, the worker periodically uses `XAUTOCLAIM` to reclaim messages that have been idle longer than a configurable threshold.

This allows processing to continue automatically after worker failures without manual intervention.

---

### Idempotent Ledger Updates

Distributed systems should assume duplicate message delivery.

To prevent duplicate business effects, ledger updates are protected by a Redis Lua script.

The script atomically:

- verifies whether an `order_id` has already been processed;
- records newly processed orders;
- updates the customer's ledger.

Because the entire operation executes atomically inside Redis, duplicate deliveries cannot inflate the customer's balance.

---

### Configuration

Operational parameters such as:

- retry attempts;
- timeout values;
- stream configuration;
- backoff strategy;

are configurable through environment variables instead of being hardcoded.

---

### Separation of Responsibilities

The worker implementation was refactored into dedicated modules:

- configuration;
- stream handling;
- payment client;
- ledger operations;
- worker orchestration.

This improves readability, maintainability and testability.

---

## Delivery Semantics

The solution provides **at-least-once delivery**.

Messages may be delivered multiple times if a worker fails before acknowledging them.

Business processing is made effectively-once through idempotent ledger updates based on `order_id`.

This combination is a common and practical pattern for distributed systems.

---

## Build vs Adopt

Redis Streams were already part of the supplied architecture, making them the most appropriate choice for this assignment.

For larger production systems I would evaluate alternatives such as Kafka or Amazon SQS depending on scalability, operational requirements and replay capabilities.

Given the assignment constraints, extending the existing Redis-based design minimized complexity while significantly improving reliability.

---

## CI/CD

The supplied GitHub Actions workflow validates the solution by rebuilding the containers and executing the acceptance tests.

In a production environment I would extend the pipeline to include:

- automated unit and integration tests;
- Docker image publishing;
- image promotion across development, staging and production;
- Infrastructure as Code or GitOps deployment;
- gradual deployment strategies such as rolling or blue/green deployments.

---

## Scaling Considerations

If throughput increased significantly, I would first evaluate:

- payment service latency;
- worker concurrency;
- Redis throughput;
- retry behavior under downstream failures;
- network latency.

The current design already supports horizontal scaling by running multiple workers within the same Redis Consumer Group.

Additional optimizations could include:

- asynchronous HTTP requests;
- batching where appropriate;
- metrics and distributed tracing.

---

## Consequences

### Advantages

- worker no longer crashes on transient downstream failures;
- messages are acknowledged only after successful processing;
- abandoned pending messages are automatically recovered;
- duplicate deliveries are handled safely;
- operational behavior is configurable;
- code responsibilities are clearly separated.

### Trade-offs

- retry attempts increase latency during downstream outages;
- Consumer Groups introduce additional operational complexity;
- processed order identifiers currently remain in Redis indefinitely and would require a retention strategy in a long-running production system.

---

## Future Improvements

If the service continued to evolve, I would consider:

- introducing a Dead Letter Queue (DLQ) for poison messages;
- adding metrics and distributed tracing;
- implementing retention/cleanup for processed order identifiers;
- exposing health and readiness endpoints.