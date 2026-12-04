# 1. Problem Definition

TrustGuard AI provides continuous auditing of autonomous voice-agent transcripts. It identifies PII, prohibited disclosures, authorization, accuracy and conduct risks while preserving evidence and review history.

# 2. Solution Approach and Trade-offs

We use deterministic regex/rule checks before optional Gemini contextual analysis. Deterministic checks remain functional if Gemini is unavailable, and every AI response is validated before storage. The trade-off is lower contextual recall than a full LLM-only system, but higher reliability and interpretability. A batch API, unique call IDs and idempotent analysis support concurrent and repeated submissions.

# 3. User Interface Design

The React/Tailwind interface provides overview cards, Recharts visualizations, recent flagged calls, individual transcript submissions, call audit detail, policy CRUD, enable/disable controls and Confirmed/False Positive/Needs Review actions.

# 4. System Architecture and Technical Approach

FastAPI routes separate ingestion, policy, analysis and reporting. SQLAlchemy stores calls, active policies, violations, reviews and audit logs. The safety engine combines rule and PII findings with Gemini JSON findings, consolidates duplicates and writes a completed, partial or failed status. PostgreSQL is used in Compose; SQLite permits isolated tests and local execution.

# 5. Invariants, Concurrency and Edge Conditions

Unique call and violation constraints prevent duplicate processing/storage. Completed calls are not reprocessed unintentionally; retry explicitly clears prior findings before a new analysis. Empty, overlong and malformed input is rejected. Blank/no-active-policy results remain valid zero-finding analyses. LLM timeout, malformed JSON and unavailable credentials set partial status instead of losing calls. Failed analysis is retryable and audit-visible. Review actions append rather than overwrite history.

# 6. Empirical Benchmarks and Performance Metrics

Run `python scripts/benchmark.py` against the API. It reports calls processed, average and p95 processing time, throughput and failure count. These are simulated local API measurements, not production claims. Automated tests cover validation, PII/rules, duplicate calls, batch submission, policies, reviews, audit history and invariants.

# 7. Trade-Off Analysis and Scalability Limits

The MVP synchronous analysis is suitable for bounded workloads but not 100,000 calls/day if Gemini latency dominates. Scale requires a durable queue, worker pool, database pooling, Gemini quotas/circuit breakers and partitioned indexes. At 10x volume, the likely bottlenecks are LLM API throughput, database writes, synchronous request duration and uniqueness checks. Improvements include bulk inserts, separate audit database/warehouse, cacheable policy snapshots and autoscaled workers.

# 8. Mandatory AI Assistance Audit Log

AI tools used: GitHub Copilot/Copilot SDK in VS Code for architecture, implementation and tests.

Actual flaw found and fixed: an initial React policy-submit handler called a nonexistent `preventEvent` helper instead of the browser `preventDefault` method. This could allow native form submission behavior alongside the API request. I replaced it with `e.preventDefault()`. A second implementation issue was identified before test execution: database policy rules could be persisted as JSON strings without consistently serializing/deserializing them for API responses. The fix centralized JSON conversion in `policy_service.serialize_policy` and policy update/create functions.
