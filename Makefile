.PHONY: train test benchmark up
train:
	python -m ml.train
	python -m ml.export_onnx
	python -m ml.compare
test: train
	ruff check ml backend
	python -m pytest -q
	cd frontend && npm ci && npm run build
benchmark: train
	python -m ml.benchmark
up:
	docker compose up --build
