# Quality gates run inside containers; nothing is installed on the host (ADR-0001).
# `make check` is the blocking AUTO gate (.agents/pipeline.md §2).

COMPOSE  ?= docker compose
RUN_CPU  := $(COMPOSE) --profile cpu run --rm dev
RUN_NET  := $(COMPOSE) --profile cpu run --rm dev-net
GITLEAKS := ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f

.PHONY: help build lint format typecheck test secrets audit check ci shell

help: ## List targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

build: ## Build the CPU image
	$(COMPOSE) --profile cpu build dev

lint: ## Ruff lint + format check
	$(RUN_CPU) sh -c 'ruff check . && ruff format --check .'

format: ## Apply ruff formatting (modifies files)
	$(RUN_CPU) ruff format .

typecheck: ## mypy (strict) on src/
	$(RUN_CPU) mypy

test: ## Fast tests (excludes gpu and slow markers)
	$(RUN_CPU) pytest -m "not slow and not gpu"

secrets: ## Scan git history for secrets (gitleaks)
	docker run --rm --network none --user "$$(id -u):$$(id -g)" -v "$(CURDIR)":/repo:ro $(GITLEAKS) \
		git /repo --no-banner --redact

# Local version labels (e.g. torch 2.15.0+cpu) are not on PyPI; they are stripped so the
# public release with the same source (and the same advisories) is audited instead of skipped.
audit: ## Known-vulnerability check of locked dependencies (pip-audit; needs network)
	$(RUN_NET) sh -c 'set -e; \
		uv export --frozen --format requirements-txt --no-emit-project --no-hashes > /tmp/req.raw; \
		sed -E "s/\+[a-z0-9.]+//" /tmp/req.raw > /tmp/requirements.txt; \
		test -s /tmp/requirements.txt || { echo "audit: empty requirement list" >&2; exit 1; }; \
		pip-audit --disable-pip --no-deps -r /tmp/requirements.txt'

check: lint typecheck test secrets audit ## AUTO gate (blocking)

ci: build check ## Full local CI

shell: ## Interactive shell in the CPU container
	$(RUN_CPU) bash

# --- Optional ROCm profile (ADR-0003); not part of `check`/`ci` --------------------
RUN_ROCM     := $(COMPOSE) --profile rocm run --rm dev-rocm
RUN_ROCM_NET := $(COMPOSE) --profile rocm run --rm dev-rocm-net

.PHONY: build-rocm gpu-check shell-rocm audit-rocm

build-rocm: ## Build the ROCm image (~40 GB base image)
	$(COMPOSE) --profile rocm build dev-rocm

gpu-check: ## Validate PyTorch on the AMD GPU (JSON report)
	$(RUN_ROCM) python scripts/gpu_check.py

shell-rocm: ## Interactive shell in the ROCm container
	$(RUN_ROCM) bash

# Audits every Python package visible in the ROCm environment (image site-packages + venv),
# not just uv.lock. Local labels (+rocm...) are stripped; packages absent from PyPI are reported
# as skipped by pip-audit.
audit-rocm: ## Known-vulnerability check of the ROCm environment (needs network)
	$(RUN_ROCM_NET) sh -c 'set -e; \
		python -m pip list --format=freeze --exclude-editable > /tmp/req.raw; \
		sed -E "s/\+[a-z0-9.]+//" /tmp/req.raw > /tmp/requirements.txt; \
		test -s /tmp/requirements.txt || { echo "audit-rocm: empty package list" >&2; exit 1; }; \
		pip-audit --disable-pip --no-deps -r /tmp/requirements.txt'

.PHONY: data-manifest data-verify

data-manifest: ## Create the local raw data manifest once
	$(RUN_CPU) python -m deeplearning_redes_neurais.data_manifest create data/raw data/raw-manifest.json

data-verify: ## Verify raw data against the local manifest
	$(RUN_CPU) python -m deeplearning_redes_neurais.data_manifest verify data/raw data/raw-manifest.json

.PHONY: demo

demo: ## Run the CPU demonstration and save its local run record
	@set -e; commit=$$(git rev-parse HEAD); status=$$(git status --porcelain); \
	set --; if test -n "$$status"; then set -- --dirty; fi; \
	$(RUN_CPU) python scripts/validate_framework.py --commit "$$commit" "$$@"
