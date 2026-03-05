# Runbook: Observability Triage for AI Systems

## When to use

- Users report degraded quality, latency spikes, or increased errors in an AI-powered product.

## Fast triage (10 minutes)

1) **Identify the release**
   - Which model/app version is serving traffic right now?
   - Was there a deploy in the last hour/day?
2) **Check golden signals**
   - Latency p95/p99, error rate, traffic, saturation
3) **Check AI-specific signals**
   - token usage, prompt/response size, cache hit rate
   - retrieval latency and recall (for RAG)
   - quality proxy metrics (acceptance, fallback rates)
4) **Use traces to answer “what broke”**
   - Correlate a failing request with trace ID and logs
   - Identify the slow hop (vector DB, LLM API, feature store, etc.)
5) **Mitigate**
   - Roll back to last known-good version
   - Reduce load (rate limits), enable caching, or adjust sampling

