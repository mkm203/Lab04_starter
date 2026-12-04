# Lab 4 — REST Redesign (from RPC to REST)

MSA 302 · Microservice APIs Laboratory · Lab 4 project folder.
MboaChop is a fictional Douala meals-and-produce delivery platform used throughout the course.

## What is in this folder

| Path | Role | You edit it? |
|---|---|---|
| `data/vendor-api.yaml` | **the contract of the facade**: the resource table, the query parameters, the JSON Schemas of every representation and error body; the tests read it | no |
| `data/tablet_log.json` | the ten requests two tablets sent on Monday 5 October (`make replay` shows the answers) | no |
| `data/*.json` (four files) | the seed: orders, products, vendors, markets | no |
| `orderbook/` | the order book both APIs share: vendor views, the vendors' three actions, notes | no |
| `legacy_rpc/` | the legacy desk: `POST /api/doOrderAction`, level 0, working; its tests in `legacy_rpc/tests/` | no |
| `rest_api/api.py` | the ten path operations of the facade (M1) | **yes** |
| `rest_api/schemas.py` | response models (provided) and the request models `NoteIn`, `RejectIn` (M1) | **yes** (M1 part) |
| `rest_api/errors.py` | the handlers of 404, 405 (with `Allow`), 409 and 422 (M2) | **yes** |
| `rest_api/pages.py` | the query parameters of the two lists, and `page` (M3) | **yes** |
| `rest_api/links.py` | the `_links` of every representation (M3) | **yes** |
| `rest_api/app.py`, `paths.py`, `__main__.py` | the application factory, every URL, the runner | no |
| `tests/` | the visible tests (`make test`, `make test-m1` …); every response is checked against the contract | no |
| `tests_hidden/` | lecturer only (absent from the starter): the 12 code marks are measured with it | — |

## Commands

```
python3 -m venv .venv && . .venv/bin/activate   # once
make install          # pinned dependencies
make run              # facade + legacy endpoint on http://127.0.0.1:8000, docs on /docs
make run-frozen       # same, with the deterministic clock and note ids of the manual's examples
make replay           # what the legacy desk answered to the tablets' ten requests
make test             # visible tests;  make test-m1 / test-m2 / test-m3 for one milestone
make test-legacy      # the legacy desk's own tests (they pass from the start)
bash run_tests.sh     # one PASS/FAIL line per test + total, exit 1 on any failure
make lint             # compileall (+ pyflakes when installed)
make clean            # remove __pycache__ and friends before zipping
```

## Milestones

* **M1** resource URLs and methods: the ten operations of the resource table, `201` with
  `Location` for a new note, `204` for a deleted one, `NoteIn` and `RejectIn` — `make test-m1`
* **M2** the errors: `404`, `405` with an `Allow` header listing every method of the path,
  `409` for an illegal transition, `422` reduced to `loc`, `msg`, `type`; always
  `{"detail": ...}` — `make test-m2`
* **M3** `limit`/`offset` and the `status` filter, and the `_links` of every representation
  (actions only where the status allows them) — `make test-m3`

Submission: `make clean`, then zip this folder as `Lab04_<MATRICULE>.zip` together with your
report (`REPORT.md` or PDF, 1–2 pages, with the URL design table). Everything else is in the
lab manual.
