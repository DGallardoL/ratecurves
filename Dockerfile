FROM python:3.11-slim

LABEL maintainer="Damian Gallardo <damiangallardoloya@gmail.com>"
LABEL description="ratecurves — Yield Curve Construction & Fixed Income Analytics"

WORKDIR /app

# Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc && \
    rm -rf /var/lib/apt/lists/*

# Copy and install package
COPY pyproject.toml setup.py README.md LICENSE MANIFEST.in ./
COPY ratecurves/ ratecurves/
COPY tests/ tests/
COPY examples/ examples/

RUN pip install --no-cache-dir -e ".[all]"

# Default: run tests
CMD ["pytest", "tests/", "-v", "--tb=short"]
