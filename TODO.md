# AnalyticsFlow TODO List

## Architecture & Orchestration
- [ ] **Supervisor Parallelisation:** Update `route_supervisor` and `SupervisorDecision` schema to return a list of actions instead of a single string. This will enable LangGraph to fan-out and execute multiple agents concurrently (e.g. running Code Executor and Semantic Retriever simultaneously).

## Agents
- [ ] Connect Data Strategist to the SQLite Metadata Database instead of mocked JSON data.
- [ ] Implement Semantic Retriever Agent to utilize the new RAG ingestion layer.
- [ ] Implement Code Executor Agent (Pandas/DuckDB).
