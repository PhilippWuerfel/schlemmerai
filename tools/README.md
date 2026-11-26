# `tools/` — non-runtime developer tooling

Code in this directory is **development / ETL tooling only**. It is never part
of the application runtime or the production image, and the Django app under
`backend/` does not import anything here. Tools produce **committed artifacts**
(e.g. seed JSON) that the app loads; the app never runs a tool itself.

| Tool | Language | What it does |
| --- | --- | --- |
| [`ingredients-ingest/`](./ingredients-ingest/) | Python (run via `uv`) | BLS 4.0 xlsx + custom entries → committed bilingual ingredient seed JSON |
