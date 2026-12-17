.PHONY: up build
up:
	docker compose up --build

build:
	docker compose build

.PHONY: seed test-backend test-frontend generate
seed:
	docker compose exec backend python -m app.seed.seed

test-backend:
	docker compose exec db sh -c 'createdb -U "$$POSTGRES_USER" linia_test 2>/dev/null || true'
	docker compose exec -e POSTGRES_DB=linia_test backend sh -ec 'alembic upgrade head && pytest'

test-frontend:
	docker compose run --rm frontend npm test

generate:
	docker compose exec db sh -c 'createdb -U "$$POSTGRES_USER" linia_test 2>/dev/null || true'
	docker compose exec -e POSTGRES_DB=linia_test backend sh -ec 'alembic upgrade head && python -m app.seed.generate_lessons --count 10000'
