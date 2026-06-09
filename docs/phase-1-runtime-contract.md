# Phase 1 Runtime Contract Review

Status: Approved for implementation

Depends on: `docs/adr-0001-canonical-architecture.md`

## Goal

Make the app run against one backend, one database schema, and one frontend API contract.

Phase 1 is allowed to reset the local SQLite database because existing data does not need to be preserved. It should not attempt the full architecture cleanup yet; that belongs to Phase 2. Phase 1 should create a stable contract that later refactors can preserve.

## Approved Decisions

- Use Alembic in Phase 1.
- Use `CAD` as the default currency.
- Keep `backend/main.py` temporarily as retired code after the modular backend is verified.
- Build receipt scanning with an editable review UI before saving.
- Add first-class parser slots for FreshCo and Shoppers Drug Mart.
- Use the fallback parser for miscellaneous Toronto restaurants and other unknown receipt formats until recurring formats justify dedicated parsers.

## Non-Goals

- Do not preserve or migrate old SQLite data.
- Do not build every advanced analytics view yet.
- Do not add auth unless explicitly approved.
- Do not complete every store-specific receipt parser yet.
- Do not migrate away from Create React App yet.

## Canonical Backend

Use the modular backend as the canonical app.

Recommended Phase 1 entry point:

```bash
cd backend
uvicorn src.main:app --reload
```

Deployment should point to the same app:

```bash
uvicorn src.main:app --host 0.0.0.0 --port $PORT
```

The old `backend/main.py` should be treated as retired once the modular API is verified. It can remain temporarily during Phase 1, but frontend and deployment must stop using it.

## Configuration Contract

Backend settings should come from environment variables with local defaults:

- `DATABASE_URL`: default `sqlite:///./data/expenses.db`
- `RECEIPT_STORAGE_DIR`: default `./data/receipts`
- `ALLOWED_ORIGINS`: default `http://localhost:3000`
- `DEFAULT_CURRENCY`: default `CAD`
- `MAX_RECEIPT_UPLOAD_MB`: default `10`

Frontend settings:

- `REACT_APP_API_URL`: default `http://localhost:8000/api`

No frontend page should hard-code `http://localhost:8000`.

## Clean Database Baseline

Because old data does not need preservation, Phase 1 should create a clean schema baseline.

Recommended tables:

### categories

- `id`
- `name`
- `description`
- `is_protected`
- `created_at`
- `updated_at`

Rules:

- `name` is unique.
- `Uncategorized` is seeded automatically.
- `Uncategorized` is protected from rename/delete.

### expenses

- `id`
- `amount_cents`
- `currency`
- `description`
- `date`
- `category_id`
- `receipt_id`
- `created_at`
- `updated_at`

Rules:

- Store money as integer cents internally.
- Expose `amount` to the frontend as a decimal number for usability.
- `category_id` defaults to `Uncategorized` when omitted.
- Deleting a category moves expenses to `Uncategorized`.

### receipts

- `id`
- `merchant_name`
- `store_key`
- `image_path`
- `ocr_text`
- `parser_name`
- `parse_status`
- `parsed_payload`
- `created_at`
- `updated_at`

Rules:

- Receipt files are stored under `RECEIPT_STORAGE_DIR`.
- Receipt image paths are internal storage paths, not blindly user-controlled paths.
- `parsed_payload` stores the normalized draft and parser confidence/debug details.

### receipt_items

- `id`
- `receipt_id`
- `name`
- `quantity`
- `amount_cents`
- `raw_text`

Rules:

- Item storage is in scope for Phase 1.
- Parsers may return an empty item list when item lines cannot be confidently extracted.
- Parsed item rows should be available to the frontend review UI so the user can edit them before saving.

## Schema Workflow

Recommended:

1. Add Alembic as the migration tool.
2. Create an initial migration for the clean modular schema.
3. Add a documented reset command for local development.
4. Seed default categories after schema creation.

Approved review decision: use Alembic now.

## Canonical API Endpoints

All application endpoints should live under `/api`.

Path rule:

- Canonical API paths should not use trailing slashes.
- Frontend API modules must call the exact canonical paths.
- Backend routers should be defined to avoid routine `307` trailing-slash redirects for normal frontend requests.

### Health

`GET /api/health`

Response:

```json
{
  "status": "ok"
}
```

### Categories

`GET /api/categories`

Query:

- `skip`
- `limit`
- `include_protected`

Response:

```json
{
  "items": [
    {
      "id": 1,
      "name": "Groceries",
      "description": "Food and household items",
      "is_protected": false
    }
  ],
  "total": 1
}
```

`POST /api/categories`

Request:

```json
{
  "name": "Groceries",
  "description": "Food and household items"
}
```

`PATCH /api/categories/{category_id}`

Request:

```json
{
  "name": "Groceries",
  "description": "Food and household items"
}
```

`DELETE /api/categories/{category_id}`

Response:

```json
{
  "message": "Category deleted",
  "moved_expenses_to_category_id": 1
}
```

### Expenses

`GET /api/expenses`

Query:

- `skip`
- `limit`
- `year`
- `category_id`
- `date_from`
- `date_to`
- `sort`, default `date_desc`

Response:

```json
{
  "items": [
    {
      "id": 1,
      "amount": 12.34,
      "currency": "CAD",
      "description": "Tomatoes",
      "date": "2026-06-04",
      "category": {
        "id": 2,
        "name": "Groceries"
      },
      "receipt_id": null
    }
  ],
  "total": 1
}
```

`POST /api/expenses`

Request:

```json
{
  "amount": 12.34,
  "currency": "CAD",
  "description": "Tomatoes",
  "date": "2026-06-04",
  "category_id": 2,
  "receipt_id": null
}
```

`PATCH /api/expenses/{expense_id}`

Request:

```json
{
  "amount": 12.34,
  "description": "Tomatoes",
  "date": "2026-06-04",
  "category_id": 2
}
```

`DELETE /api/expenses/{expense_id}`

Response:

```json
{
  "message": "Expense deleted"
}
```

### Analytics

`GET /api/analytics/summary`

Query:

- `time_range`: `week`, `month`, `year`, or `all`

Response shape:

```json
{
  "total_expenses": 123.45,
  "currency": "CAD",
  "category_breakdown": [
    {
      "category_id": 2,
      "category": "Groceries",
      "total": 50.0
    }
  ],
  "monthly_trend": [
    {
      "month": "2026-06",
      "total": 123.45
    }
  ],
  "weekly_trend": [
    {
      "week_start": "2026-05-29",
      "week_end": "2026-06-04",
      "total": 123.45
    }
  ],
  "daily_trend": [
    {
      "date": "2026-06-04",
      "total": 12.34
    }
  ],
  "recent_expenses": []
}
```

Naming rule:

- Backend uses snake_case.
- Frontend API client may map to camelCase if desired.
- The mapping must happen in one API layer, not scattered across pages.

### Receipts

`POST /api/receipts/parse`

Input:

- Multipart image file.

Behavior:

1. Validate file size and content type.
2. Store image.
3. Run OCR.
4. Detect store.
5. Run matching parser or fallback parser.
6. Return a reviewable draft.

Response:

```json
{
  "receipt_id": 1,
  "merchant_name": "Example Store",
  "store_key": "example_store",
  "parser_name": "FallbackReceiptParser",
  "confidence": 0.62,
  "draft_expense": {
    "amount": 12.34,
    "currency": "CAD",
    "description": "Example Store receipt",
    "date": "2026-06-04",
    "category_id": null
  },
  "items": [
    {
      "name": "Tomatoes",
      "quantity": "1",
      "amount": 4.99,
      "raw_text": "TOMATOES 4.99"
    }
  ],
  "warnings": []
}
```

`GET /api/receipts/{receipt_id}`

Returns stored receipt metadata and parsed payload.

`POST /api/receipts/{receipt_id}/expense`

Creates an expense from a reviewed receipt draft.

Request:

```json
{
  "amount": 12.34,
  "currency": "CAD",
  "description": "Example Store receipt",
  "date": "2026-06-04",
  "category_id": 2
}
```

### Import And Export

`GET /api/export`

Response:

```json
{
  "version": 1,
  "exported_at": "2026-06-04T00:00:00Z",
  "categories": [],
  "expenses": [],
  "receipts": []
}
```

`POST /api/import`

Behavior:

- Validate version.
- Validate records before writing.
- For Phase 1, import can replace all data only after frontend confirmation.

## Receipt Parser Contract

Each parser should implement the same interface:

```python
class ReceiptParser:
    store_key: str
    display_name: str

    def matches(self, ocr_text: str) -> float:
        ...

    def parse(self, ocr_text: str) -> ParsedReceiptDraft:
        ...
```

Rules:

- `matches()` returns confidence from `0.0` to `1.0`.
- The registry picks the highest-confidence parser above a threshold.
- If no parser matches, use `FallbackReceiptParser`.
- Store-specific parsers should be covered by text-fixture tests.
- Parser output should include warnings when fields are guessed.

Initial parser set for Phase 1:

- `FallbackReceiptParser`
- `FreshCoReceiptParser`
- `ShoppersDrugMartReceiptParser`

Future parser examples:

- `WalmartReceiptParser`
- `CostcoReceiptParser`
- `TargetReceiptParser`
- Dedicated restaurant parsers only after recurring restaurant formats emerge
- Custom local grocery parsers

## Frontend Runtime Contract

Routes:

- `/`: dashboard
- `/expenses`: expense management
- `/categories`: category management
- `/analytics`: analytics
- `/receipts/scan`: receipt scan and review
- `/settings`: import/export and app settings

Frontend API modules:

- `api/httpClient.js`
- `api/expensesApi.js`
- `api/categoriesApi.js`
- `api/analyticsApi.js`
- `api/receiptsApi.js`
- `api/settingsApi.js`

Phase 1 UI acceptance:

- No page calls Axios directly.
- No page hard-codes localhost.
- API modules call exact canonical paths and do not rely on trailing-slash redirects.
- Receipt scan page is routed.
- Receipt scan page shows an editable review state before saving, including the expense draft and any parsed item rows.
- Categories page is routed.
- Settings import/export uses the API client.

## Phase 1 Acceptance Criteria

Phase 1 is complete only when:

- Frontend uses `/api` routes only.
- Render/dev command starts the modular backend.
- Fresh local DB can be initialized with the modular schema.
- Default protected `Uncategorized` category exists.
- Expense CRUD works end-to-end.
- Category CRUD works end-to-end.
- Frontend-driven expense/category reads do not generate routine `307` trailing-slash redirects.
- Analytics summary returns one documented response shape.
- Receipt parse endpoint returns a reviewable draft using fallback parsing at minimum.
- Receipt scan page can create an expense from a reviewed draft.
- Receipt scan page allows the user to edit parsed expense fields and item rows before saving.
- Import/export routes exist in the modular backend.
- `npm run build` succeeds.
- Backend imports compile.

## Review Decisions Before Implementation

1. Use Alembic in Phase 1.
2. Add FreshCo and Shoppers Drug Mart parser slots first; use fallback parsing for miscellaneous restaurants.
3. Use `CAD` as the default currency.
4. Show editable receipt itemization in the UI immediately when items are parsed.
5. Keep `backend/main.py` temporarily as retired code once the modular app is verified.
