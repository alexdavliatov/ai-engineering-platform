# 002 · Separate optional monitoring from admission

Accepted. A chat request should work even if tracing storage is offline. Keep the gateway database independent. Use a route-restricted Prometheus key and optional Langfuse on its own stores, following the [v3 deployment](https://github.com/langfuse/langfuse/blob/v3.227.1/docker-compose.yml). Disable clustering for a single ClickHouse node. Keeper and replication add recovery work here without independent fault domains.

Missing traces remain possible. Reconcile against spend logs and identify gaps before using reports. Revisit isolation, retention and storage redundancy before sharing across teams.
