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

# Install CPU-only torch/torchvision first so ultralytics (pulled in by the
# analyzer package below) reuses this build instead of the default CUDA wheels.
# The server has no GPU; CARVE_DEVICE stays cpu.
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Install the analyzer package (ultralytics/opencv/numpy come with it; torch is
# already satisfied by the CPU build above).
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
