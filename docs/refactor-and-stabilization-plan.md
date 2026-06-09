# Expenses Tracker Refactor And Stabilization Plan

## Purpose

This document is the review plan for turning the current app into a stable, extensible expenses system. The goal is not to patch random symptoms. The goal is to establish one clear backend contract, migrate data safely, separate responsibilities, add tests, and leave the codebase in a shape where new features can be added without fighting old decisions.

No implementation phase should start until it has been reviewed and approved.

## Phase 0 Decisions

Status: Accepted on 2026-06-04. See `docs/adr-0001-canonical-architecture.md`.

- The modular backend is the canonical direction.
- Existing SQLite data does not need to be preserved.
- Receipt scanning is in scope.
- Receipt parsing should support store-specific formats because many purchases come from repeat stores with predictable receipt layouts.
- Phase 1 will use Alembic, default to `CAD`, keep `backend/main.py` temporarily, add FreshCo and Shoppers Drug Mart parser slots, use fallback parsing for miscellaneous restaurants, and show editable receipt review/itemization before saving.
- Implementation still requires review before each phase begins.

## Current Diagnosis

The repo is a React frontend plus FastAPI backend with SQLite. The main problem is that the codebase contains two partially overlapping versions of the backend:

- `backend/main.py` is a monolithic API using unprefixed routes like `/expenses/`, `/categories/`, `/analytics/summary`, `/export`, and `/import`.
- `backend/src/main.py` is a newer modular API using `/api/...` routes, service classes, receipt routes, and a relational category schema.

The frontend currently points mostly at the monolithic API, while several newer frontend files and forms send payloads shaped for the modular API. The local SQLite database also still has the old monolith schema.

This is why many issues are not isolated bugs. They are contract, schema, and architecture drift.

## Evidence Collected

- `npm run build` succeeds, but with ESLint warnings.
- `CI=true npm test -- --watchAll=false` fails because `@testing-library/jest-dom` is imported but not installed.
- Backend Python files compile successfully.
- FastAPI `TestClient` cannot run because `httpx` is missing from backend dependencies.
- The current SQLite DB has `categories(id, name)` and `expenses(id, amount, category, description, date)`.
- The modular backend models expect `categories.description`, `categories.is_protected`, `expenses.category_id`, and `expenses.receipt_path`; querying through those models fails against the current DB.
- Localhost smoke testing showed read endpoints loading but write/feature routes failing: frontend-shaped expense create returns `422`, category edit returns `405`, configured receipt scan returns `404`, and some frontend reads trigger `307` redirects because of trailing-slash mismatches.
- The worktree already has user/local changes and tracked runtime artifacts: SQLite DB, pycache, backend venv config, and receipt images.

## Critical Functionality Issues

### 1. Two Backend Applications Compete For Ownership

Files:

- `backend/main.py`
- `backend/src/main.py`
- `backend/render.yaml`
- `frontend/src/config.js`

What happens:

- Deployment starts `uvicorn main:app`, so production uses the monolithic API.
- The newer API lives in `backend/src/main.py`, mounted under `/api`.
- The frontend config uses monolith paths: `/expenses`, `/categories`, `/analytics/summary`.
- Receipt work exists only in the modular API.

Why it happens:

The app appears to have been incrementally refactored from a single file into a `src/` package, but the old entry point, deployment config, frontend config, and database schema were never cut over together.

Impact:

Any feature added now can accidentally target the wrong backend. Fixes in one backend may not affect the running app.

### 2. Database Schema Drift Breaks The Modular Backend

Files:

- `backend/data/expenses.db`
- `backend/src/db/models.py`
- `backend/main.py`

What happens:

- Current DB stores expense category as text.
- Modular models expect `category_id` foreign keys and extra category columns.
- `Base.metadata.create_all()` only creates missing tables. It does not migrate existing tables.

Why it happens:

There is no migration system. The schema evolved in code, but the existing SQLite database did not evolve with it.

Impact:

Switching to the modular backend will fail immediately against the existing DB unless we add a migration or reset the data.

### 3. Expense Create/Edit Payloads Do Not Match Active Backend

Files:

- `frontend/src/pages/Expenses.js`
- `backend/main.py`
- `backend/src/models/expense.py`

What happens:

- Frontend sends `category_id`.
- Monolith backend expects `category`.
- Frontend display expects `expense.category.name` in places.
- Monolith returns `expense.category` as a string.

Why it happens:

Frontend code was updated toward the modular relational schema, while runtime config still points at the old monolith API.

Impact:

Adding and editing expenses is likely broken or inconsistent depending on which backend is running.

### 4. Category Update UI Calls An Endpoint That Does Not Exist

Files:

- `frontend/src/pages/Categories.js`
- `backend/main.py`
- `backend/src/api/category_routes.py`
- `backend/src/services/category_service.py`

What happens:

- `Categories.js` calls `PUT /categories/{id}` when editing.
- The monolith backend does not define category update.
- The modular router also does not expose update, even though `CategoryService.update_category()` exists.

Why it happens:

UI behavior was added without a matching API contract and tests.

Impact:

Editing categories cannot work reliably.

### 5. Categories Page Exists But Is Not Routed

Files:

- `frontend/src/pages/Categories.js`
- `frontend/src/App.js`
- `frontend/src/components/Navbar.js`
- `README.md`

What happens:

- README tells users to use the Categories tab.
- `Categories.js` exists.
- App routes and navbar do not include `/categories`.
- Settings duplicates some category management.

Why it happens:

Feature placement drifted over time. Category management exists in two places but only one is reachable.

Impact:

Users cannot access the intended page, and future category changes will be duplicated or inconsistent.

### 6. Receipt Scanning Is Unreachable And Internally Broken

Files:

- `frontend/src/pages/ScanReceipt.js`
- `frontend/src/config.js`
- `frontend/src/App.js`
- `backend/src/api/receipt_routes.py`
- `backend/src/services/receipt_service.py`

What happens:

- `ScanReceipt.js` is not routed.
- Frontend posts to `/scan-receipt`.
- Modular backend exposes `/api/receipts/scan`.
- `upload_receipt()` calls `ReceiptService.save_receipt()`, but that method does not exist.
- OCR dependencies are installed, but actual OCR is a TODO and scan returns a dummy expense.

Why it happens:

Receipt scanning was started as a feature branch-style addition but not integrated end-to-end.

Impact:

Receipt upload/scan cannot be trusted as a feature and may fail at runtime.

### 7. Import/Export Exists Only In The Monolith

Files:

- `backend/main.py`
- `backend/src/main.py`
- `frontend/src/pages/Settings.js`

What happens:

- Settings hard-codes `http://localhost:8000/export` and `/import`.
- Modular API does not expose import/export.
- These calls bypass `config.js`.

Why it happens:

Data management was built before the API client/config layer was centralized, and it was not ported to the modular backend.

Impact:

Environment changes break import/export, and switching to `/api` loses the feature.

### 8. Analytics Response Shapes Are Inconsistent

Files:

- `backend/main.py`
- `backend/src/services/analytics_service.py`
- `frontend/src/pages/Dashboard.js`
- `frontend/src/pages/Analytics.js`
- `frontend/src/components/WeeklyChart.js`
- `frontend/src/components/MonthlyChart.js`

What happens:

- Monolith returns `monthlyTrend`.
- Modular service returns `monthlyTrends`.
- Some frontend code handles both, but not all.
- Dashboard assumes month keys like `YYYY-MM`; modular monthly trends use labels like `June 2026`.
- Weekly chart sorts on `chronological_key`, while fallback frontend-generated data uses `chronologicalKey`.
- Some insights reference fields like `highestDay.label` that are not present in the data.

Why it happens:

Analytics data contracts were shaped directly in UI and backend code without shared DTOs, tests, or examples.

Impact:

Charts and insights can silently render wrong totals, bad labels, or undefined text.

### 9. Modular Service Methods Mix ORM Models And Pydantic Schemas

Files:

- `backend/src/services/expense_service.py`
- `backend/src/services/category_service.py`

What happens:

- `ExpenseService.update_expense()` calls `get_expense()`, which returns a Pydantic schema, then attempts to mutate and commit it as if it were an ORM row.
- `CategoryService.ensure_uncategorized_exists()` can receive a Pydantic schema from `create_category()` and then mutate `is_protected`, which does not update the database row.
- Service methods use deprecated Pydantic v1 methods such as `dict()` and `from_orm()` under Pydantic v2.

Why it happens:

The code introduced "service" classes but did not define clear boundaries between persistence models, domain objects, and response schemas.

Impact:

Some service methods are no-ops or broken even if their routers are later exposed.

### 10. Tests Are Missing Or Stale

Files:

- `frontend/src/App.test.js`
- `frontend/src/setupTests.js`
- `frontend/package.json`
- `backend/requirements.txt`
- `backend/tests/`

What happens:

- Frontend test imports a missing dependency.
- Frontend test still checks for "learn react".
- Backend has an empty tests directory.
- Backend dependencies do not include `httpx`, so FastAPI `TestClient` cannot run.

Why it happens:

Scaffolding tests were never updated as features were added, and there is no CI forcing test health.

Impact:

Regressions are currently easy to introduce and hard to detect.

### 11. Runtime And Private Artifacts Are Tracked

Files:

- `backend/data/expenses.db`
- `backend/receipts/*.png`
- `backend/__pycache__/*`
- `backend/venv/pyvenv.cfg`
- `.gitignore`

What happens:

- `.gitignore` excludes DBs, pycache, and venvs, but some are tracked already.
- Receipt images are tracked and not ignored.
- `package-lock.json` is both tracked and ignored.

Why it happens:

Generated/runtime files were committed before ignore rules were cleaned up.

Impact:

Git status stays noisy, user data may leak, and dependency reproducibility is unclear.

### 12. Configuration Is Hard-Coded

Files:

- `frontend/src/config.js`
- `frontend/src/pages/Settings.js`
- `backend/main.py`
- `backend/src/main.py`
- `backend/src/db/database.py`

What happens:

- API base URL is fixed to localhost.
- Settings bypasses config.
- Database path is fixed to `./data/expenses.db`.
- CORS origins are hard-coded and differ between backend versions.

Why it happens:

Configuration was placed inline while prototyping.

Impact:

Local, test, preview, and production environments cannot be managed cleanly.

### 13. Frontend State And API Calls Are Entangled

Files:

- `frontend/src/pages/Expenses.js`
- `frontend/src/pages/Dashboard.js`
- `frontend/src/pages/Analytics.js`
- `frontend/src/pages/Settings.js`

What happens:

- Pages call Axios directly.
- Data shaping, network calls, UI state, validation, alerts, and table/chart rendering are all mixed.
- A Node-style `EventEmitter` is imported in browser code and not explicitly listed as a dependency.
- Delete events refresh Dashboard and Analytics, but create/update flows do not consistently emit refresh events.

Why it happens:

Feature code was added page-by-page without an API layer, shared hooks, or a client-side data cache.

Impact:

Adding features means duplicating fetch logic and remembering which pages need manual refresh behavior.

### 14. UX Error Handling Is Prototype-Level

Files:

- Most frontend pages

What happens:

- Errors use `alert()`.
- Destructive actions use `window.confirm()`.
- Loading and empty states are inconsistent.
- Console logs remain in production-facing code.

Why it happens:

The app lacks shared UI primitives for feedback, confirmations, and errors.

Impact:

The app feels brittle, and users get generic messages even when the backend could return useful details.

### 15. Security And Data Safety Are Underdefined

Files:

- `backend/src/api/receipt_routes.py`
- `backend/src/services/receipt_service.py`
- `backend/src/main.py`
- `backend/main.py`

What happens:

- Receipt uploads check only `content_type`.
- Upload size is not limited.
- Receipt files are served statically.
- There is no auth, user isolation, or clear local-only threat model.
- Import can insert arbitrary data shape into the database.

Why it happens:

The app started as a local personal tool, but deployment and receipt upload features expanded the attack surface without a security pass.

Impact:

Before making this multi-user, cloud-hosted, or receipt-heavy, we need explicit data safety rules.

### 16. Frontend Endpoint Paths Trigger Redirects

Files:

- `frontend/src/config.js`
- `frontend/src/pages/Analytics.js`
- `backend/main.py`
- `backend/src/api/*_routes.py`

What happens:

- The current frontend calls paths such as `/expenses` and `/categories`.
- The monolithic backend defines those routes with trailing slashes, such as `/expenses/` and `/categories/`.
- FastAPI returns `307 Temporary Redirect` for those mismatched paths.
- The redirect is usually invisible during simple GETs, but it creates extra network noise and can become a real failure around non-GET requests, CORS, proxies, or clients that do not replay redirected requests as expected.

Why it happens:

Endpoint paths are duplicated as string literals across pages and config instead of being owned by one API client that matches the backend contract exactly.

Impact:

The app may appear to work in local reads while still depending on redirect behavior. This makes routing bugs harder to spot and weakens confidence in smoke tests.

## Target Architecture

### Backend Target

Adopt one backend package and remove the competing entry point. Recommended target:

```text
backend/
  app/
    main.py
    core/
      config.py
      errors.py
    db/
      session.py
      base.py
      migrations/
    expenses/
      models.py
      schemas.py
      repository.py
      service.py
      router.py
    categories/
      models.py
      schemas.py
      repository.py
      service.py
      router.py
    analytics/
      schemas.py
      service.py
      router.py
    receipts/
      models.py
      schemas.py
      ocr.py
      parser_registry.py
      parsers/
        base.py
        fallback.py
        freshco.py
        shoppers_drug_mart.py
      storage.py
      service.py
      router.py
    imports/
      service.py
      router.py
  tests/
```

Design rules:

- Routers only handle HTTP concerns: request, response, status codes.
- Services hold business rules.
- Repositories hold SQLAlchemy queries.
- ORM models represent persistence.
- Pydantic schemas represent API contracts.
- Settings come from environment variables.
- Alembic owns schema changes.
- Every endpoint has a request/response schema and tests.
- Receipt OCR, store detection, store-specific parsing, storage, and expense creation are separate responsibilities.

### Receipt Parsing Target

Receipts should be designed as an extensible pipeline:

```text
uploaded image
  -> secure storage
  -> OCR text extraction
  -> store detection
  -> store-specific parser or fallback parser
  -> normalized parsed receipt draft
  -> user review
  -> expense creation
```

Recommended classes/modules:

- `ReceiptStorage`: validates and stores uploaded receipt files.
- `ReceiptOcrService`: extracts text from image files.
- `ReceiptParserRegistry`: chooses a parser based on detected store signals.
- `ReceiptParser`: base interface for parser classes.
- `StoreReceiptParser`: one class per recurring store format, starting with `FreshCoReceiptParser` and `ShoppersDrugMartReceiptParser`.
- `FallbackReceiptParser`: extracts only obvious fields like total, date, and merchant when no store parser matches, including miscellaneous restaurant receipts.
- `ReceiptService`: orchestrates storage, OCR, parsing, and draft creation.

Why this matters:

Receipt scanning will evolve store-by-store. A parser registry keeps new formats isolated, testable, and easy to add without turning one service method into a pile of special cases.
The receipt UI should show an editable review state before saving so parsed expense fields and item rows can be corrected when OCR or store parsing is imperfect.

### Frontend Target

Recommended target:

```text
frontend/src/
  api/
    httpClient.js
    expensesApi.js
    categoriesApi.js
    analyticsApi.js
    receiptsApi.js
  hooks/
    useExpenses.js
    useCategories.js
    useAnalytics.js
  pages/
  components/
    common/
    expenses/
    analytics/
    categories/
  state/
  utils/
```

Design rules:

- Pages compose features; they do not own low-level HTTP calls.
- API modules mirror backend contracts.
- Hooks own fetching, mutations, loading states, and errors.
- Components receive data and callbacks.
- Shared confirmation, toast, modal, form, and table components replace `alert()` and `window.confirm()`.
- Environment config controls API URL.

## Proposed Execution Phases

Each phase has a review gate. I will not execute a phase until you approve it.

### Phase 0: Baseline And Decision Record

Status: Approved and recorded in `docs/adr-0001-canonical-architecture.md`.

Goal:

Create a stable snapshot of what exists and decide the canonical direction.

Steps:

1. Confirm whether the modular backend should replace the monolith. Done: yes.
2. Confirm whether existing local SQLite data must be preserved. Done: no.
3. Decide whether receipt scanning is in scope now or should be parked behind a feature flag. Done: in scope.
4. Add a short architecture decision record documenting those choices. Done.

Deliverables:

- Approved canonical API shape.
- Approved data preservation strategy.
- Approved feature scope for receipts/import/export/categories.

Review gate:

You review the decision record before any refactor begins.

### Phase 1: Stabilize Runtime Contract

Status: Approved for implementation.

Goal:

Make frontend, backend, deployment, and database agree on one API.

Recommended approach:

Use the modular backend as the canonical app. Because existing data does not need to be preserved, create a clean schema baseline instead of migrating the old SQLite contents.

Steps:

1. Define the canonical endpoint list and request/response schemas.
2. Create a clean database initialization/reset path for the modular schema.
3. Add Alembic as the schema baseline workflow.
4. Seed default categories, including protected `Uncategorized`.
5. Update backend entry point and Render config to the canonical modular app.
6. Update frontend config to canonical `/api` routes.
7. Restore import/export routes in the canonical backend.
8. Define the initial receipt endpoints for upload, OCR parse, review, and expense creation.
9. Verify core flows: list, create, edit, delete expenses; list, create, edit, delete categories.

Why this comes first:

No OOP cleanup matters until the app has one contract. Without this, every later change risks targeting the wrong backend.

Review gate:

You review the schema reset plan, endpoint contract, and receipt pipeline contract before code changes.

### Phase 2: Backend OOP Refactor

Status: Blocked until Phase 1 approval.

Goal:

Make backend code maintainable, testable, and feature-friendly.

Steps:

1. Move from route-heavy modules to router, schema, service, repository boundaries.
2. Fix ORM/Pydantic separation.
3. Replace deprecated Pydantic v1 methods with Pydantic v2 equivalents.
4. Add domain-specific errors and map them to HTTP responses.
5. Centralize settings, CORS, database path, upload path, and environment config.
6. Add typed response schemas for analytics/import/export/receipts.

Why this phase matters:

Current service classes look OOP, but their boundaries are leaky. True scalability requires clear ownership of persistence, business rules, and API contracts.

Review gate:

You review the proposed backend folder structure and class boundaries before implementation.

### Phase 3: Frontend Architecture Refactor

Status: Blocked until Phase 2 approval.

Goal:

Make frontend code predictable and easier to extend.

Steps:

1. Add API client modules and remove direct Axios calls from pages.
2. Add hooks for expenses, categories, analytics, imports, and receipts.
3. Normalize API response shapes at the edge.
4. Add shared modal, confirmation, toast/error, loading, and empty-state components.
5. Route Categories and Scan Receipt intentionally, or remove parked pages from navigation.
6. Replace EventEmitter refresh behavior with explicit cache invalidation or shared state.

Why this phase matters:

Most frontend bugs are caused by pages privately inventing data-fetching and transformation logic.

Review gate:

You review the frontend module structure and route map before implementation.

### Phase 4: Feature Repair

Status: Blocked until Phase 3 approval.

Goal:

Restore user-facing features against the new architecture.

Steps:

1. Expenses: create, edit, delete, pagination, filtering, category assignment.
2. Categories: create, edit, delete, protected Uncategorized behavior.
3. Dashboard: totals, budget progress, recent transactions, category breakdown.
4. Analytics: weekly/monthly/yearly chart data with one stable contract.
5. Settings: import/export through config-driven API.
6. Receipts: upload, OCR extraction, store-specific parser registry, fallback parser, review screen, and expense creation.

Why this phase comes after architecture:

Repairing features before the contract and boundaries are stable would recreate the same mess in a cleaner-looking folder tree.

Review gate:

You review each feature acceptance checklist before implementation.

### Phase 5: Test And Quality System

Status: Blocked until Phase 4 approval.

Goal:

Make regressions visible.

Steps:

1. Fix frontend test dependencies and stale CRA test.
2. Add backend test dependencies such as `pytest` and `httpx`.
3. Add backend endpoint tests with isolated temporary SQLite databases.
4. Add service-level tests for category deletion, import/export, analytics, and migration.
5. Add frontend tests for major pages and forms.
6. Add lint/build/test commands to a documented local quality checklist.
7. Optionally add GitHub Actions or another CI runner.

Why this phase matters:

The original problem happened because changes could compile while functionality drifted.

Review gate:

You review test scope and tooling before dependencies or CI files are changed.

### Phase 6: Data, Security, And Deployment Hardening

Status: Blocked until Phase 5 approval.

Goal:

Make the app safe to run locally and sane to deploy.

Steps:

1. Stop tracking runtime DBs, pycache, venv files, build output, and receipt images.
2. Decide whether `package-lock.json` should be tracked; for this frontend app, tracking it is recommended.
3. Add receipt upload size/type validation and safe file storage.
4. Add backup/export safety checks before destructive imports.
5. Document local setup, migration, seed data, and deployment.
6. Decide whether auth/user isolation is needed before any non-local deployment.

Why this phase matters:

Expense data and receipts are sensitive. The repo currently treats runtime data and source code too similarly.

Review gate:

You review data retention and deployment assumptions before cleanup or security changes.

## Initial Recommended Order

1. Phase 0 is approved and recorded.
2. Define the Phase 1 endpoint contract and clean schema baseline.
3. Reset/recreate the local database using the modular schema.
4. Point frontend and deployment at the modular backend.
5. Add the first receipt parsing pipeline shape, even if only one parser and fallback parser are implemented initially.
6. Refactor internals after the app runs end-to-end.

## Open Questions For Review

Answered:

1. Existing data does not need to be preserved.
2. Receipt scanning should be implemented now.
3. The modular backend is the canonical direction.
4. Phase 1 should use Alembic.
5. The default currency is `CAD`.
6. FreshCo and Shoppers Drug Mart get first-class parser slots first.
7. Miscellaneous restaurants use fallback parsing for now.
8. Receipt review should show editable parsed fields and item rows before saving.
9. Keep `backend/main.py` temporarily as retired code.

Still open:

1. Should this remain single-user local-first, or should we design now for future accounts/auth?
2. Are you open to adding backend/frontend test dependencies and possibly React Query or a similar data-fetching library?
3. Should we keep Create React App for now, or plan a later move to Vite after stabilization?

## Definition Of Done For The Whole Refactor

- One backend entry point.
- One database schema with migrations.
- One frontend API contract.
- Expenses, categories, analytics, settings, and selected receipt behavior work end-to-end.
- Tests cover core backend services and API routes.
- Frontend build and tests pass.
- Runtime/private artifacts are not tracked.
- README reflects the real setup and feature set.
- Future feature work has obvious places to live.
- Receipt parser registry supports known store formats and a fallback parser.
