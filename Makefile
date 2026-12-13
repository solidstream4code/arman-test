# Arman on Kubernetes. Run `make` to see all commands.
# We add targets one step at a time.

CLUSTER       := arman
CONTEXT       := kind-$(CLUSTER)
KIND_CONFIG   := kubernetes/kind-config.yaml
# Always target the Arman cluster explicitly, whatever your current context is.
KUBECTL       := kubectl --context $(CONTEXT)
NS            := arman
ENV_FILE      := kubernetes/.env
# Kustomize overlay for this cluster (base + local image tags).
OVERLAY       := kubernetes/overlays/local

# Image tag = current git commit, so you always know which code an image contains.
TAG           := $(shell git -C . rev-parse --short HEAD)
BACKEND_IMAGE := arman-backend:$(TAG)
BACKEND_BASE  := backend
FRONTEND_IMAGE := arman-frontend:$(TAG)
# Where the BROWSER reaches the API. Baked into the frontend at build time.
# Lesson 7 (port-forward): http://localhost:8000    Lesson 8 (Gateway): https://arman.localhost
PUBLIC_API_URL ?= http://localhost:8000
# Fixed container name, so a rerun can find and replace the old smoke-test container.
SMOKE_NAME    := arman-backend-smoke
# Port on your Mac for backend-run. Override: make backend-run RUN_PORT=8001
RUN_PORT      ?= 8000

.DEFAULT_GOAL := help
.PHONY: help cluster-up cluster-down cluster-status backend-build backend-run backend-stop backend-load \
        env namespace secrets secrets-check \
        db-status db-psql \
        set-image render diff apply backend-status backend-logs \
        frontend-build frontend-load \
        images deploy status seed open rollback restart \
        ci ci-backend ci-frontend ci-manifests test-backend test-frontend

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'
	@echo "  (image tag: $(TAG))"

## ---------- Step 0: cluster (laptop lab only) ----------

cluster-up: ## Create the "arman" kind cluster (safe to run twice)
	@if kind get clusters 2>/dev/null | grep -qx $(CLUSTER); then \
		echo "Cluster '$(CLUSTER)' already exists."; \
	else \
		kind create cluster --config $(KIND_CONFIG); \
	fi
	$(KUBECTL) wait --for=condition=Ready nodes --all --timeout=120s
	$(KUBECTL) get nodes -o wide

cluster-down: ## Delete the "arman" cluster and EVERYTHING in it
	kind delete cluster --name $(CLUSTER)

cluster-status: ## Show nodes and system Pods
	$(KUBECTL) get nodes -o wide
	$(KUBECTL) get pods -n kube-system -o wide

## ---------- Step 1: backend image ----------

backend-build: ## Build the backend image from backend/Dockerfile
	docker build -t $(BACKEND_IMAGE) $(BACKEND_BASE)
	docker images arman-backend

backend-run: backend-stop ## Smoke-test the image in Docker (SQLite), stopping any old one first
	@echo "Test with: curl http://localhost:$(RUN_PORT)/api/store-config/   (Ctrl+C to stop)"
	docker run --rm --name $(SMOKE_NAME) -p $(RUN_PORT):8000 \
		-e DJANGO_ALLOWED_HOSTS=localhost \
		-e SECURE_SSL_REDIRECT=false \
		$(BACKEND_IMAGE)

backend-stop: ## Stop any Arman backend container using RUN_PORT (any tag)
	@for c in $$(docker ps --filter publish=$(RUN_PORT) --format '{{.Names}}|{{.Image}}'); do \
		name=$${c%%|*}; image=$${c#*|}; \
		case "$$image" in \
			arman-backend:*) docker rm -f "$$name" >/dev/null && echo "Stopped $$name ($$image)." ;; \
			*) echo "Port $(RUN_PORT) is used by $$name ($$image), not an Arman container."; \
			   echo "Stop it yourself, or use: make backend-run RUN_PORT=8001"; exit 1 ;; \
		esac; \
	done

backend-load: ## Copy the backend image into the arman cluster's nodes
	kind load docker-image $(BACKEND_IMAGE) --name $(CLUSTER)

## ---------- Step 2: namespace + secrets ----------

env: ## Create kubernetes/.env with random secrets (never overwrites)
	@if [ -f $(ENV_FILE) ]; then \
		echo "$(ENV_FILE) already exists, leaving it alone."; \
	else \
		echo "POSTGRES_PASSWORD=$$(LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 24)" > $(ENV_FILE); \
		echo "DJANGO_SECRET_KEY=$$(LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 50)" >> $(ENV_FILE); \
		echo "DJANGO_SUPERUSER_PASSWORD=$$(LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 16)" >> $(ENV_FILE); \
		echo "Created $(ENV_FILE) (git-ignored)."; \
		echo "Admin login will be: admin / $$(grep DJANGO_SUPERUSER_PASSWORD $(ENV_FILE) | cut -d= -f2)"; \
	fi

namespace: ## Create the arman namespace
	$(KUBECTL) apply -f kubernetes/base/namespace.yaml

secrets: namespace ## Create/update Secret arman-secrets from kubernetes/.env
	@test -f $(ENV_FILE) || (echo "No $(ENV_FILE). Run 'make env' first." && exit 1)
	$(KUBECTL) create secret generic arman-secrets --from-env-file=$(ENV_FILE) -n $(NS) \
		--dry-run=client -o yaml | $(KUBECTL) apply -f -

secrets-check: ## Show the Secret's keys and sizes (never the values)
	$(KUBECTL) describe secret arman-secrets -n $(NS)

## ---------- Postgres helpers ----------

db-status: ## Show Postgres StatefulSet, Pod, disk and Services
	$(KUBECTL) get statefulset,pods,pvc,svc -n $(NS) -o wide

db-psql: ## Open psql inside postgres-0
	$(KUBECTL) exec -it postgres-0 -n $(NS) -- sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

## ---------- CI/CD step 1: Kustomize (base + overlays) ----------

set-image: ## Pin both images in the overlay to this commit's tag
	cd $(OVERLAY) && kustomize edit set image \
		arman-backend=arman-backend:$(TAG) \
		arman-frontend=arman-frontend:$(TAG)

render: ## Print the final YAML Kustomize builds (applies nothing)
	kubectl kustomize $(OVERLAY)

diff: ## Show what `make apply` would change in the cluster
	@echo "(kubectl diff exits 1 when there ARE differences, that's normal)"
	@$(KUBECTL) diff -k $(OVERLAY) || true

apply: secrets set-image ## RELEASE: apply the overlay, wait for migrations + rollouts
	@# A Job's Pod template can't be changed, so the old one goes first.
	@# -l app=migrate also removes the old per-tag Jobs (migrate-dbb9f34).
	$(KUBECTL) delete job -l app=migrate -n $(NS) --ignore-not-found
	@$(KUBECTL) diff -k $(OVERLAY) || true
	$(KUBECTL) apply -k $(OVERLAY)
	$(KUBECTL) rollout status statefulset/postgres -n $(NS) --timeout=180s
	@echo "Waiting for job/migrate (Complete or Failed)..."
	@for i in $$(seq 1 150); do \
		ok=$$($(KUBECTL) get job migrate -n $(NS) -o jsonpath='{.status.succeeded}'); \
		bad=$$($(KUBECTL) get job migrate -n $(NS) -o jsonpath='{.status.conditions[?(@.type=="Failed")].status}'); \
		if [ "$$ok" = "1" ]; then echo "Migration complete."; exit 0; fi; \
		if [ "$$bad" = "True" ]; then \
			echo "Migration FAILED. Logs:"; \
			$(KUBECTL) logs job/migrate -n $(NS) --all-containers; \
			exit 1; \
		fi; \
		sleep 2; \
	 done; echo "Timed out after 5 minutes."; exit 1
	$(KUBECTL) logs job/migrate -n $(NS)
	$(KUBECTL) rollout status deployment/backend -n $(NS) --timeout=300s
	$(KUBECTL) rollout status deployment/frontend -n $(NS) --timeout=180s

backend-status: ## Backend Deployment, Pods (with node), Service, endpoints
	$(KUBECTL) get deployment,pods,svc -n $(NS) -l app=backend -o wide
	$(KUBECTL) get endpointslices -n $(NS) -l kubernetes.io/service-name=backend

backend-logs: ## Follow logs of all backend Pods
	$(KUBECTL) logs -f -l app=backend -n $(NS) --prefix --max-log-requests=5

## ---------- Step 8 + 9: frontend image + Deployment ----------

frontend-build: ## Build the frontend image (API URL baked in: PUBLIC_API_URL)
	docker build -t $(FRONTEND_IMAGE) --build-arg VITE_API_BASE=$(PUBLIC_API_URL) frontend
	docker images arman-frontend

frontend-load: ## Copy the frontend image into the arman cluster's nodes
	kind load docker-image $(FRONTEND_IMAGE) --name $(CLUSTER)

## ---------- Step 10: release pipeline + day-2 operations ----------

images: backend-build frontend-build backend-load frontend-load ## Build + load both images for this commit

deploy: images apply status ## FULL RELEASE: build + load images -> secrets -> apply

status: ## Everything in the arman namespace
	$(KUBECTL) get deploy,sts,pods,svc,pvc,jobs -n $(NS) -o wide

seed: ## Load sample categories + products (safe to re-run)
	$(KUBECTL) exec deploy/backend -n $(NS) -- python manage.py seed

open: ## Port-forward: store on http://localhost:8080, API on http://localhost:8000
	@echo "Store:  http://localhost:8080"
	@echo "Admin:  http://localhost:8080/admin/login"
	@echo "API:    http://localhost:8000/api/store-config/"
	@echo "Ctrl+C to stop."
	@trap 'kill 0' INT TERM; \
		$(KUBECTL) port-forward svc/backend 8000:8000 -n $(NS) & \
		$(KUBECTL) port-forward svc/frontend 8080:8080 -n $(NS) & \
		wait

rollback: ## Undo the last backend + frontend rollout
	$(KUBECTL) rollout undo deployment/backend -n $(NS)
	$(KUBECTL) rollout undo deployment/frontend -n $(NS)
	$(KUBECTL) rollout status deployment/backend -n $(NS) --timeout=300s

restart: ## Restart backend + frontend (e.g. after changing config or secrets)
	$(KUBECTL) rollout restart deployment/backend deployment/frontend -n $(NS)

## ---------- CI/CD step 2: the same checks CI runs, on your Mac ----------

ci: ci-manifests ci-backend ci-frontend ## Run the CI checks locally before you push

ci-manifests: ## Build every overlay and validate it with kubeconform
	@for overlay in kubernetes/overlays/*/; do \
		echo "== $$overlay"; \
		kubectl kustomize "$$overlay" | kubeconform -strict -summary - || exit 1; \
	done

ci-backend: test-backend ## Django checks + missing-migration check + tests (uses backend/venv)
	cd backend && ./venv/bin/python manage.py check
	cd backend && ./venv/bin/python manage.py makemigrations --check --dry-run

test-backend: ## Run the backend tests with coverage (installs test tools into backend/venv)
	cd backend && ./venv/bin/python -m pip install -q -r requirements-dev.txt
	cd backend && ./venv/bin/python -m pytest --cov --cov-report=term-missing:skip-covered

ci-frontend: ## Clean install + unit tests + production build of the frontend
	cd frontend && npm ci && npm test && npm run build

test-frontend: ## Run the frontend unit tests (Vitest) with coverage
	cd frontend && npm run coverage
