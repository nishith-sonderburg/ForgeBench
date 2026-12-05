FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git less && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN git init . && git remote add origin https://github.com/pallets/click.git && git fetch --depth=1 origin cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 && git checkout --detach FETCH_HEAD
RUN pip install --no-cache-dir -e . pytest==8.4.2
ENV PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
