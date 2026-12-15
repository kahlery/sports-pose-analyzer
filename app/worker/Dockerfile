# Carve analysis worker.
# Build context MUST be the repository root so that `pip install .` can pull in
# the local `analyzer` package (which also brings torch / ultralytics / opencv).
#
#   docker build -f app/worker/Dockerfile -t carve-worker .
FROM python:3.12-slim

# OpenCV runtime needs libGL and glib; ffmpeg helps with video I/O.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install the analyzer package (torch/ultralytics/opencv/numpy come with it).
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

# Worker web deps.
COPY app/worker/requirements.txt ./app/worker/requirements.txt
RUN pip install --no-cache-dir -r app/worker/requirements.txt

# Worker source.
COPY app/worker ./app/worker

ENV CARVE_DEVICE=cpu \
    PYTHONUNBUFFERED=1

WORKDIR /app/app/worker
EXPOSE 9000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "9000"]
