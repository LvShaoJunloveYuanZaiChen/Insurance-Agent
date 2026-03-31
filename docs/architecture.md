# System Architecture (Phase-1)

## Overview
- Backend: FastAPI + LangGraph StateGraph
- Frontend: Next.js App Router + TypeScript + Tailwind
- Config: YAML rules/prompts/schemas
- Fixtures: Mock case payloads for local test

## Graph Nodes
1. ingest_documents
2. classify_documents
3. extract_fields
4. normalize_schema
5. compute_derived_features
6. run_rules
7. aggregate_report
8. finalize_output

## Stage Scope
- Focus on stable project skeleton and clear extension points.
- Placeholder logic is intentionally marked by TODO comments.
