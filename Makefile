 .PHONY: db dump run stop test

COMPOSE ?= docker compose
DB_SERVICE ?= postgres
DB_NAME ?= payments
DB_USER ?= payments
DUMP_DIR ?= dumps

# Запустить только PostgreSQL. Уже работающий контейнер не перезапускается.
db:
	@if [ -n "$$($(COMPOSE) ps --status running -q $(DB_SERVICE))" ]; then \
		echo "Database container $(DB_SERVICE) is already running"; \
	else \
		$(COMPOSE) up -d $(DB_SERVICE); \
	fi

# Сохранить SQL dump PostgreSQL в dumps/ с временной меткой.
dump:
	@mkdir -p $(DUMP_DIR)
	@dump_file="$(DUMP_DIR)/$(DB_NAME)_$$(date +%Y%m%d_%H%M%S).sql"; \
	$(COMPOSE) exec -T $(DB_SERVICE) pg_dump -U $(DB_USER) -d $(DB_NAME) > "$$dump_file"; \
	status=$$?; \
	if [ $$status -eq 0 ]; then echo "Database dump saved: $$dump_file"; else rm -f "$$dump_file"; exit $$status; fi

# Собрать образы и запустить проект, не затрагивая уже запущенный PostgreSQL.
run: db
	$(COMPOSE) up -d --wait rabbitmq
	$(COMPOSE) up --build -d --no-deps api consumer

# Остановить и удалить контейнеры, сохранив volume с данными PostgreSQL.
stop:
	$(COMPOSE) down

# Запустить тесты локальным Poetry-окружением.
test:
	poetry run python -m pytest -v