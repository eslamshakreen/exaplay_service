##
# Multi‑stage Dockerfile for ExaPlay API
#
# The build stage installs the Python dependencies and copies the
# application code.  The final image contains only the runtime
# environment with the installed dependencies and minimal tools.

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml ./

# Install runtime dependencies only
RUN pip install --no-cache-dir fastapi "pydantic>=2.6,<3.0" "uvicorn[standard]>=0.23,<0.25" \
    python-osc "httpx>=0.27,<0.29"

# Copy application code
COPY app ./app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]