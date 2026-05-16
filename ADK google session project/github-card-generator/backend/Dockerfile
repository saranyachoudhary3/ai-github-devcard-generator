FROM python:3.12-slim

WORKDIR /app

# Install uv for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uv/bin/

# Copy and install dependencies
COPY requirements.txt .
RUN /uv/bin/uv pip install --system -r requirements.txt

# Copy source code
COPY . .

# Create directory for static files
RUN mkdir -p static/cards

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
