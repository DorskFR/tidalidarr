# Makefile
PYTHON ?= ./venv/bin/python
APP ?= tidalidarr
TESTS ?= tests
REPOSITORY_URL ?= ghcr.io/dorskfr/$(APP)
VERSION := $(shell sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)
IMAGE_TAG ?= $(VERSION)
TRIVY_IMAGE := aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36

setup:
	python -m venv venv
	$(PYTHON) -m pip install --upgrade pip setuptools wheel
	$(PYTHON) -m pip install -Ur requirements-dev.txt

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} \;
	find . -type d -name .cache -prune -exec rm -rf {} \;
	find . -type d -name .mypy_cache -prune -exec rm -rf {} \;
	find . -type d -name .pytest_cache -prune -exec rm -rf {} \;
	find . -type d -name .ruff_cache -prune -exec rm -rf {} \;
	find . -type d -name venv -prune -exec rm -rf {} \;

lint:
	$(PYTHON) -m ruff check ./$(APP) $(TESTS)
	$(PYTHON) -m ruff format --check ./$(APP) $(TESTS)
	$(PYTHON) -m mypy --cache-dir .cache/mypy_cache ./$(APP) $(TESTS)
	$(PYTHON) -m vulture --min-confidence=100 ./$(APP) $(TESTS)

lint/fix:
	$(PYTHON) -m ruff check --fix-only ./$(APP) $(TESTS)
	$(PYTHON) -m ruff format ./$(APP) $(TESTS)

run:
	$(PYTHON) -m $(APP)

test:
	$(PYTHON) -m pytest --rootdir=. -o cache_dir=.cache/pytest_cache $(TESTS) -s -x -v $(options)

docker/build:
	docker build \
		--platform linux/amd64 \
		--build-arg PROJECT_NAME=$(APP) \
		--build-arg PYTHON_VERSION=$(shell cat .python-version | awk -F. '{print $$1"."$$2}') \
		-t $(REPOSITORY_URL):$(IMAGE_TAG) \
		-t $(REPOSITORY_URL):latest \
		.

docker/push:
	docker push  $(REPOSITORY_URL):$(IMAGE_TAG)

scan:  ## Trivy, pinned by digest, on the built image (OS and Python packages); any finding fails
	mkdir -p tmp/scan
	docker save -o tmp/scan/image.tar $(REPOSITORY_URL):$(IMAGE_TAG)
	docker run --rm -v $(HOME)/.cache/trivy:/root/.cache/trivy -v $(CURDIR)/tmp/scan/image.tar:/image.tar:ro \
		$(TRIVY_IMAGE) image --scanners vuln --list-all-pkgs --exit-code 1 --input /image.tar; \
		status=$$?; rm -f tmp/scan/image.tar; exit $$status
	@$(MAKE) -s scan/list-age

scan/list-age:  ## Tell an old vulnerability list: Trivy takes it without a word and finds nothing newer in it
	@day=$$(sed -n 's/.*"UpdatedAt":"\([^T]*\).*/\1/p' $(HOME)/.cache/trivy/db/metadata.json); \
		age=$$((($$(date +%s) - $$(date -d "$$day" +%s)) / 86400)); \
		[ $$age -lt 2 ] || echo "WARNING: vulnerability list $$age days old ($$day): what became known since then is not found" >&2

docker/run:
	docker run --rm -it --name $(APP) $(REPOSITORY_URL):$(IMAGE_TAG)

.PHONY: $(shell grep -E '^([a-zA-Z_-]|\/)+:' $(MAKEFILE_LIST) | awk -F':' '{print $$2}' | sed 's/:.*//')
