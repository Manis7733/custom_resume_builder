FROM python:3.12-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    XDG_CACHE_HOME=/app/data/tectonic_cache \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

# # Install runtime dependencies required by Tectonic (XeTeX/HarfBuzz/Fontconfig) and curl
# RUN apt-get update && apt-get install -y --no-install-recommends \
#     ca-certificates \
#     curl \
#     fontconfig \
#     libfontconfig1 \
#     libfreetype6 \
#     libgraphite2-3 \
#     libharfbuzz0b \
#     libharfbuzz-icu0 \
#     libicu72 \
#     libpng16-16 \
#     libssl3 \
#     zlib1g \
#     && rm -rf /var/lib/apt/lists/*

# Download and install Tectonic binary (supports both x86_64 and ARM64/aarch64)
ARG TECTONIC_VERSION=0.17.0   # check the Releases page of tectonic-typesetting/tectonic and use the latest
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && curl -fsSL "https://github.com/tectonic-typesetting/tectonic/releases/download/tectonic%40${TECTONIC_VERSION}/tectonic-${TECTONIC_VERSION}-x86_64-unknown-linux-musl.tar.gz" \
       | tar -xz -C /usr/local/bin \
    && rm -rf /var/lib/apt/lists/* \
    && tectonic --version

WORKDIR /app

# Install Python dependencies first for better Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Ensure persistent directories exist
RUN mkdir -p /app/data/tectonic_cache /app/data/output /app/templates

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

CMD ["streamlit", "run", "main.py"]