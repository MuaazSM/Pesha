-include .env
export

PY ?= .venv/bin/python

.PHONY: setup smoke titles parse eshram ingest evalsets e3 index cache gate calibrate eval readme web run image test audit lock check-live jobs schemes apprenticeships whatsapp

setup:
	python3.12 -m venv .venv && .venv/bin/pip install -e ".[build,test]"
smoke:
	$(PY) scripts/smoke.py
titles:
	$(PY) -m pipeline.scrape_titles
parse:
	$(PY) -m pipeline.fetch_pdfs && $(PY) -m pipeline.parse_descriptions
eshram:
	$(PY) -m pipeline.parse_eshram
ingest:
	$(PY) -m pipeline.build_records && $(PY) -m pipeline.build_texts && $(PY) -m pipeline.build_gate
evalsets:
	$(PY) -m pipeline.parse_index2004 && $(PY) -m pipeline.build_eval
e3:
	$(PY) -m pipeline.build_e3
index:
	$(PY) -m pipeline.embed_docs
cache:
	$(PY) -m pipeline.embed_queries --sets gate,e1,e2,e3,s1,s2,demo
gate:
	$(PY) -m pipeline.gate
calibrate:
	$(PY) -m evalkit.calibrate
eval:
	$(PY) -m evalkit.report && $(PY) -m evalkit.outputs
readme:
	$(PY) -m scripts.first_screen && $(PY) scripts/readme_tables.py
web:
	cd web && npm ci && NEXT_TELEMETRY_DISABLED=1 npm run build && node --test scripts/check-build.mjs scripts/units.test.mjs
run:
	$(PY) -m uvicorn app.main:app --port 7860
image:
	docker build --build-arg APP_VERSION=$$(git describe --tags --always) -t pesha .
test:
	$(PY) -m pytest -q
audit:
	$(PY) scripts/audit.py && $(PY) -m pytest -q tests/test_egress.py
lock:
	bash scripts/make_lock.sh
check-live:
	$(PY) scripts/check_live.py
jobs:
	$(PY) -m pipeline.build_jobs
schemes:
	$(PY) -m pipeline.build_schemes
apprenticeships:
	$(PY) -m pipeline.build_apprenticeships
whatsapp:
	bash scripts/run_whatsapp.sh
