# Quality gates run inside containers; nothing is installed on the host (ADR-0001).
# `make check` is the blocking AUTO gate (.agents/pipeline.md §2).

COMPOSE  ?= docker compose
RUN_CPU  := $(COMPOSE) --profile cpu run --rm dev
RUN_NET  := $(COMPOSE) --profile cpu run --rm dev-net
GITLEAKS := ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f

.PHONY: help build lint format typecheck test secrets secrets-local audit check ci shell

help: ## List targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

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

# Local-only files: docs and agent config are ignored by .gitignore (user decision), so the history
# scan above never sees them (TD-007). Only existing paths are mounted: Docker would otherwise
# create a missing one on the host. .env is never mounted.
SECRETS_LOCAL_PATHS := docs .agents .claude AGENTS.md CLAUDE.md CLAUDE.local.md

secrets-local: ## Scan local-only files (docs, agent config) for secrets (gitleaks dir)
	@set -e; mounts=""; for p in $(SECRETS_LOCAL_PATHS); do \
		if test -e "$$p"; then mounts="$$mounts -v $(CURDIR)/$$p:/scan/$$p:ro"; fi; \
	done; \
	docker run --rm --network none --user "$$(id -u):$$(id -g)" $$mounts $(GITLEAKS) \
		dir /scan --no-banner --redact

# Local version labels (e.g. 2.15.0+cpu) are not on PyPI; they are stripped so the
# public release with the same source (and the same advisories) is audited instead of skipped.
# All groups, including `lab` (T-022a), which is not in the dev image.
audit: ## Known-vulnerability check of locked dependencies (pip-audit; needs network)
	$(RUN_NET) sh -c 'set -e; \
		uv export --frozen --all-groups --format requirements-txt --no-emit-project --no-hashes \
			> /tmp/req.raw; \
		sed -E "s/\+[a-z0-9.]+//" /tmp/req.raw > /tmp/requirements.txt; \
		test -s /tmp/requirements.txt || { echo "audit: empty requirement list" >&2; exit 1; }; \
		pip-audit --disable-pip --no-deps -r /tmp/requirements.txt'

check: lint typecheck test secrets secrets-local audit ## AUTO gate (blocking)

ci: build check ## Full local CI

shell: ## Interactive shell in the CPU container
	$(RUN_CPU) bash

# --- Optional ROCm profile (ADR-0003); not part of `check`/`ci` --------------------
RUN_ROCM     := $(COMPOSE) --profile rocm run --rm dev-rocm
RUN_ROCM_NET := $(COMPOSE) --profile rocm run --rm dev-rocm-net

.PHONY: build-rocm gpu-check shell-rocm audit-rocm

build-rocm: ## Build the ROCm image (~40 GB base image)
	$(COMPOSE) --profile rocm build dev-rocm

gpu-check: ## Validate TensorFlow on the AMD GPU (JSON report)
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

.PHONY: data-ingest data-manifest data-verify data-profile data-split

data-ingest: ## Download PlantVillage at the pinned revision into data/raw (network, ~2.2 GB)
	$(COMPOSE) --profile cpu run --rm data-net python -m deeplearning_redes_neurais.ingest data/raw

data-manifest: ## Create the local raw data manifest once
	$(RUN_CPU) python -m deeplearning_redes_neurais.data_manifest create data/raw data/raw-manifest.json

data-verify: ## Verify raw data against the local manifest
	$(RUN_CPU) python -m deeplearning_redes_neurais.data_manifest verify data/raw data/raw-manifest.json

# The repository is read-only in the container, so the host shell writes the reports. Temporary
# files keep a failed run from replacing the previous report.
PROFILE_DATASET := data/raw/plantvillage/9e97599868962bd0079b8db4b7f1efa9185fa1e7
PROFILE := reports/data/plantvillage-profile.json
data-profile: data-verify ## Measure the dataset and write reports/data (verifies raw data first)
	@mkdir -p reports/data
	$(COMPOSE) --profile cpu run --rm -T dev python -m deeplearning_redes_neurais.profiling \
		measure $(PROFILE_DATASET) data/raw-manifest.json > $(PROFILE).tmp
	mv $(PROFILE).tmp $(PROFILE)
	$(COMPOSE) --profile cpu run --rm -T dev python -m deeplearning_redes_neurais.profiling \
		render $(PROFILE) > reports/data/plantvillage.md.tmp
	mv reports/data/plantvillage.md.tmp reports/data/plantvillage.md

SPLIT := reports/data/split-color
data-split: data-verify ## Write the versioned color split (verifies raw data first)
	@mkdir -p reports/data
	$(COMPOSE) --profile cpu run --rm -T dev python -m deeplearning_redes_neurais.splits \
		build $(PROFILE_DATASET) data/raw-manifest.json > $(SPLIT).csv.tmp
	$(COMPOSE) --profile cpu run --rm -T dev python -m deeplearning_redes_neurais.splits \
		report $(SPLIT).csv.tmp data/raw-manifest.json > $(SPLIT).md.tmp
	mv $(SPLIT).csv.tmp $(SPLIT).csv
	mv $(SPLIT).md.tmp $(SPLIT).md
	cd $(dir $(SPLIT)) && sha256sum $(notdir $(SPLIT)).csv > $(notdir $(SPLIT)).csv.sha256

EXPLORE := data/interim/explore
build-lab: ## Build the JupyterLab image (local exploration, T-022a)
	$(COMPOSE) --profile lab build lab

lab-data: data-verify ## Copy a sample of color train/val images for the lab (never test images)
	$(COMPOSE) --profile cpu run --rm -T dev python -m deeplearning_redes_neurais.explore \
		build $(SPLIT).csv $(PROFILE_DATASET) $(EXPLORE)

lab: ## JupyterLab at http://172.30.88.10:8888 (token in the log; no internet)
	@test -d $(EXPLORE) || { echo "run 'make lab-data' first"; exit 1; }
	$(COMPOSE) --profile lab run --rm lab

weights-ingest: ## Download the pinned ImageNet weights of ResNet50 once (network, ~95 MB)
	@mkdir -p artifacts/pretrained
	$(COMPOSE) --profile cpu run --rm -T weights-net python -m deeplearning_redes_neurais.weights \
		artifacts/pretrained

# One run (T-024). The host supplies the commit, whether the tree is clean and its OS, which
# run.json records. GPU by default; SERVICE=dev trains on the CPU.
SERVICE ?= dev-rocm
train: ## Train one configuration: make train CONFIG=<yaml> RUN_ID=<id> [GATE_1=1] [SERVICE=dev]
	@test -n "$(CONFIG)" && test -n "$(RUN_ID)" || { echo "usage: make train CONFIG=<yaml> RUN_ID=<id>" >&2; exit 1; }
	@set -e; commit=$$(git rev-parse HEAD); status=$$(git status --porcelain); \
	set --; if test -n "$$status"; then set -- --dirty; fi; \
	if test -n "$(GATE_1)"; then set -- "$$@" --gate-1-passed; fi; \
	host_os=$$(. /etc/os-release && echo "$$PRETTY_NAME"); \
	$(COMPOSE) --profile $(if $(filter dev,$(SERVICE)),cpu,rocm) run --rm -T -e HOST_OS="$$host_os" \
		$(SERVICE) python -m deeplearning_redes_neurais.training "$(CONFIG)" --run-id "$(RUN_ID)" \
		--commit "$$commit" "$$@"

# The test split, once per frozen run, after Gate 8 (T-031). GPU by default; SERVICE=dev on the CPU.
test-eval: ## Evaluate frozen runs on the test split: make test-eval RUNS="<id> ..." GATE_8=1
	@test -n "$(RUNS)" && test -n "$(GATE_8)" || { echo "usage: make test-eval RUNS=\"<id> ...\" GATE_8=1" >&2; exit 1; }
	$(COMPOSE) --profile $(if $(filter dev,$(SERVICE)),cpu,rocm) run --rm -T $(SERVICE) \
		python -m deeplearning_redes_neurais.final_evaluation $(RUNS) --gate-8-passed

# Versioned results for the notebook (T-032): the repository is read-only in the container, so
# the host shell writes the file.
results: ## Bundle the stored run results into reports/results/results.json
	@mkdir -p reports/results
	$(COMPOSE) --profile cpu run --rm -T dev python -m deeplearning_redes_neurais.results experiments \
		> reports/results/results.json.tmp
	mv reports/results/results.json.tmp reports/results/results.json

# Leaf thumbnails for the notebook (T-035): one train image per class and seeded right/wrong examples
# on the validation split for the two frozen runs, on the CPU. Never reads the test split. Written to
# artifacts/samples (writable in the container), then copied to the versioned reports/samples.
SAMPLE_RUNS ?= t029-a-frac-0.5 t029-final-b
samples: data-verify ## Write reports/samples (leaf thumbnails + validation examples; CPU, no test images)
	$(RUN_CPU) python -m deeplearning_redes_neurais.samples $(SAMPLE_RUNS) --out artifacts/samples
	@mkdir -p reports/samples
	cp -R artifacts/samples/. reports/samples/

# The report notebook on the CPU, without network, reading only reports/ (RF-08, RNF-08).
# The versioned notebook has no outputs; the executed copy goes to notebooks/executed/ (ignored).
notebook: ## Execute notebooks/relatorio.ipynb on the CPU into notebooks/executed/ (no training)
	@mkdir -p notebooks/executed
	$(COMPOSE) --profile lab run --rm -T --user "$$(id -u):$$(id -g)" notebook jupyter nbconvert --to notebook --execute \
		--ExecutePreprocessor.timeout=600 relatorio.ipynb --output-dir executed --output relatorio.ipynb

.PHONY: build-lab lab-data lab weights-ingest demo train test-eval results samples notebook

demo: ## Run the CPU demonstration and save its local run record
	@set -e; commit=$$(git rev-parse HEAD); status=$$(git status --porcelain); \
	set --; if test -n "$$status"; then set -- --dirty; fi; \
	$(RUN_CPU) python scripts/validate_framework.py --commit "$$commit" "$$@"
