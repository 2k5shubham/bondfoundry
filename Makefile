SHELL := /usr/bin/env bash

.PHONY: help demo test lint typecheck format migrate seed docs eval clean docker-build finos-render finos-coverage chain-verify evidence-pack ci-eval skills-sync plugin-check

help:  ## Show this help
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

demo:  ## docker compose up the full stack
	docker compose --env-file .env up --build

test:  ## Run every package's test suite
	uv run pytest -q

lint:  ## ruff check + format check
	uv run ruff check .
	uv run ruff format --check .

typecheck:  ## mypy strict on all src trees
	uv run mypy packages/*/src

format:  ## ruff format in-place
	uv run ruff format .

migrate:  ## Alembic upgrade head against DATABASE_URL
	cd packages/bondfoundry_engine && uv run alembic upgrade head

seed:  ## Seed the demo tenant + user + portfolio
	uv run bondfoundry-seed

docs:  ## Build the documentation site (mkdocs --strict)
	uv sync --group docs
	uv run mkdocs build --strict

docs-serve:  ## Serve the documentation site locally on :8002
	uv sync --group docs
	uv run mkdocs serve -a 0.0.0.0:8002

eval:  ## Run the four-dimension eval against a live agent service
	uv run bondfoundry-eval run \
	  --battery packages/bondfoundry_eval/src/bondfoundry_eval/batteries/accuracy.yaml \
	  --battery packages/bondfoundry_eval/src/bondfoundry_eval/batteries/policy.yaml \
	  --battery packages/bondfoundry_eval/src/bondfoundry_eval/batteries/robustness.yaml

clean:  ## Remove caches + venv artefacts
	find . -name __pycache__ -type d -exec rm -rf {} +
	find . -name "*.pyc" -delete
	rm -rf .pytest_cache .mypy_cache .ruff_cache site dist evals/results

docker-build:  ## Build all images
	docker compose build

eval-render:  ## Regenerate the eval batteries from the in-tree generator
	uv run python scripts/ci/build_eval_batteries.py

finos-render:  ## Regenerate auto-generated FINOS documentation pages
	uv run bondfoundry-finos mapping --out documentation/for-finos/aigf-mapping.md
	uv run bondfoundry-finos cross-framework --format markdown > documentation/for-finos/cross-framework.md
	uv run bondfoundry-finos submission render \
	  --out packages/bondfoundry_finos/src/bondfoundry_finos/submission/outputs

finos-coverage:  ## Static AIGF risk + mitigation coverage gate (no live agent needed)
	uv run bondfoundry-finos catalog-coverage --threshold 1.0

chain-verify:  ## Build + verify the synthetic hash-chain fixture
	uv run python scripts/ci/build_chain_fixture.py
	uv run bondfoundry-finos verify-chain --side engine \
	  --engine-fixture scripts/fixtures/audit_chain.json

evidence-pack:  ## Build an auditor evidence bundle from the current repo state
	uv run bondfoundry-finos evidence-pack --period 30d --out evidence

backup:  ## age-encrypted pg_dump of the live database to backups/
	@if [ -z "$$BONDFOUNDRY_BACKUP_RECIPIENT" ]; then \
	  echo "BONDFOUNDRY_BACKUP_RECIPIENT (age public key) required"; exit 1; \
	fi
	@mkdir -p backups
	@ts=$$(date +%Y%m%d-%H%M%S); \
	  pg_dump -Fc "$$DATABASE_URL" \
	    | age -r "$$BONDFOUNDRY_BACKUP_RECIPIENT" \
	          -o backups/bondfoundry-$$ts.dump.age \
	  && echo "wrote backups/bondfoundry-$$ts.dump.age"

verify-restore:  ## Decrypt + restore + chain-verify the most recent backup
	@latest=$$(ls -1t backups/*.dump.age 2>/dev/null | head -1); \
	  if [ -z "$$latest" ]; then echo "no backups found in backups/"; exit 1; fi; \
	  echo "verifying $$latest"; \
	  uv run bondfoundry-finos verify-restore \
	    --dump "$$latest" \
	    --identity "$$BONDFOUNDRY_BACKUP_IDENTITY"

ci-eval:  ## Run the eval batteries + AIGF coverage gate (uses live agent)
	$(MAKE) eval
	uv run bondfoundry-finos coverage --threshold 0.85

skills-sync:  ## Copy shared blocks from skills/*/SKILL.md into the agent role prompts
	uv run python scripts/ci/sync_skills.py

plugin-check:  ## Check the Claude Code / Codex plugin manifests, skills and sync blocks
	python3 scripts/ci/check_plugin.py
	uv run python scripts/ci/sync_skills.py --check
