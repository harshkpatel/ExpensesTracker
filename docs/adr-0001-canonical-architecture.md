# ADR 0001: Canonical Backend, Data Reset, And Receipt Scope

Date: 2026-06-04

Status: Accepted, updated 2026-06-09

## Context

The repo currently contains two backend implementations:

- `backend/main.py`, an older monolithic FastAPI app with unprefixed routes and a text-category SQLite schema.
- `backend/src/main.py`, a newer modular FastAPI app with `/api/...` routes, services, receipt endpoints, and relational category models.

The frontend, deployment config, and database are not aligned. Some frontend code expects the newer relational model, but the active config and Render command still target the monolith. The current SQLite database uses the old schema and does not need to be preserved.

Receipt scanning is a desired feature. The user commonly shops at the same stores, so the system should support store-specific parsing rules for known receipt formats.

## Decision

1. The modular backend will become the canonical backend.
2. Existing local SQLite data does not need to be preserved.
3. Phase 1 may reset/recreate the database schema instead of migrating old data.
4. Alembic will be introduced in Phase 1.
5. Default currency is `CAD`.
6. The old `backend/main.py` will be kept temporarily as retired code after the modular backend is verified.
7. Receipt scanning is in scope.
8. Receipt parsing should be designed around a parser registry:
   - OCR/extraction reads image text.
   - Store detection chooses the best parser.
   - Store-specific parser classes handle known receipt formats, starting with FreshCo and Shoppers Drug Mart.
   - A fallback parser handles unknown receipt formats and miscellaneous restaurant receipts.
   - Parsed receipt data, including detected line items when available, is reviewed and editable before creating or updating an expense.

## Consequences

- We can simplify the first implementation phase by removing the old schema and creating a clean modular schema baseline.
- Alembic becomes the repeatable schema workflow so future schema changes are controlled.
- The monolithic backend should be clearly marked as retired and kept temporarily, but frontend and deployment must stop using it.
- Receipt work should not be a blob of OCR logic inside an endpoint. It needs storage, OCR, detection, parsing, and review boundaries so new store formats can be added without rewriting the feature.
- The receipt review UI must support editing both the expense draft and parsed item rows before saving.

## Phase 1 Review Result

The detailed Phase 1 contract is approved for implementation with:

- backend entry point,
- Alembic-backed database reset/init approach,
- endpoint list,
- initial receipt pipeline shape,
- frontend route/API alignment.
