# IMIA 1.6: research execution

The bounded proposal runtime can use a configurable HTTP chat-completions
provider, or the deterministic mock. No model output is automatically accepted
as scientific knowledge.

## Run locally

Install the project and run pytest. For a compatible live service, set
IMIA_CHAT_ENDPOINT (full HTTPS chat-completions URL), IMIA_CHAT_MODEL and
IMIA_CHAT_API_KEY in your environment. Use ChatProvider.from_env() with
research_execution.execute(provider, question, run_id). Supply evidence and
independent reviews when available. Do not commit credentials.

The executor retains partial proposals on provider failure; completed runs
produce a replay-checked ledger. Invalid inputs or review/ledger failures raise
exceptions. The benchmark uses three fixed questions and reports completion,
proposal counts and replay consistency. It does not measure scientific accuracy,
evidence quality, or independent reproduction. The mock is not a live model.

Live provider compatibility, costs and scientific quality require separate
evaluation. No live provider results are included in this change.
