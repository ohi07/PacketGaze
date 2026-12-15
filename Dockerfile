FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements.txt
COPY ml ml
COPY data/sample data/sample
RUN python -m ml.train && python -m ml.export_onnx && python -m ml.compare
COPY backend backend
CMD ["hypercorn","backend.app.main:app","-b","0.0.0.0:8000"]
