# AI Usage Notes

AI was used as a development assistant throughout the assignment.

---

## AI Models

To improve confidence in the implementation, I intentionally consulted multiple AI assistants rather than relying on a single model.

Comparing different suggestions helped identify alternative approaches, validate architectural decisions and reduce the likelihood of accepting incorrect implementations without review.

All generated code and recommendations were reviewed, tested and refined before being incorporated into the final solution.

---

## Example Prompt

One representative prompt used during development was:

> Review this worker implementation and suggest improvements to make message processing resilient while avoiding duplicate charges and keeping the solution appropriate for a take-home assignment.

---

## Where AI Helped

AI assisted with:

- brainstorming architectural improvements;
- discussing delivery semantics;
- suggesting retry strategies;
- proposing Redis Consumer Groups;
- suggesting refactoring opportunities;
- reviewing readability and maintainability.

---

## What AI Got Wrong

One proposed implementation incorrectly assumed that checking the Redis response object was sufficient to determine whether pending messages existed.

During testing, I discovered that Redis can return a response object that contains no actual messages. As a result, the worker failed to switch from pending entries to newly arriving messages.

The polling logic was updated to explicitly verify whether the response actually contains messages before deciding whether to continue processing pending entries or read new ones.

During implementation I also identified the need to reclaim abandoned pending messages after worker restarts. The final solution therefore includes `XAUTOCLAIM`, allowing new workers to recover idle pending messages automatically.

Finally, I reviewed the acknowledgement flow to ensure that messages are acknowledged only after both the payment request and the ledger update complete successfully.

---

## Validation

The final implementation was validated by:

- rebuilding the environment from scratch using Docker Compose;
- running the provided acceptance scripts multiple times;
- verifying duplicate order handling;
- verifying retries against transient downstream failures;
- verifying worker recovery after container restart using Redis Consumer Groups and `XAUTOCLAIM`;
- reviewing the final implementation against the assignment requirements before submission.

---

## Final Notes

AI accelerated implementation and helped explore alternative designs, but all architectural decisions, code changes and validation were performed manually before submission.