PYTHON := .venv/bin/python
UVICORN := .venv/bin/uvicorn
STREAMLIT := .venv/bin/streamlit

.PHONY: install test api ui docker-up docker-down

install:
	python3.11 -m venv .venv
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m pytest backend/tests -v

api:
	$(UVICORN) backend.app.main:app --reload

ui:
	$(STREAMLIT) run frontend/app.py

docker-up:
	docker compose up --build

docker-down:
	docker compose down
