FROM python:3.11-slim

WORKDIR /app

# mdbtools reads the old Access file; it cannot write one
RUN apt-get update && apt-get install -y --no-install-recommends mdbtools && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# The application does not run as root. New volumes take over the owner of these folders.
RUN useradd --system --create-home --uid 10001 app && mkdir -p /app/uploads /erasures && chown -R app /app/uploads /erasures
USER app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
