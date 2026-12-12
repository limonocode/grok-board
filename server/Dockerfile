FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY grokboard ./grokboard
RUN pip install --no-cache-dir .
VOLUME ["/data"]
CMD ["python", "-m", "grokboard"]
