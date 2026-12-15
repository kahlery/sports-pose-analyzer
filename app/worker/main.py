"""Carve analysis worker — internal FastAPI service.

Two endpoints:
  GET  /health   -> {"status": "ok"}
  POST /analyze  -> runs the pose + ski pipeline on a video in the shared media
                    volume and returns the summary (see SPEC).

The heavy ML model is loaded per request inside `run_analysis`; the service is
meant to sit behind the Go backend, which calls it asynchronously after an
upload and persists the result.
"""

from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from analysis import run_analysis

MODEL_NAME = os.environ.get("CARVE_MODEL", "yolo11n-pose.pt")
DEVICE = os.environ.get("CARVE_DEVICE", "auto")

app = FastAPI(title="Carve Worker", version="0.1.0")


class AnalyzeRequest(BaseModel):
    input_path: str
    output_dir: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/analyze")
def analyze(req: AnalyzeRequest) -> dict:
    try:
        return run_analysis(
            input_path=req.input_path,
            output_dir=req.output_dir,
            model_name=MODEL_NAME,
            device=DEVICE,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - surface any pipeline failure to caller
        raise HTTPException(status_code=500, detail=str(exc)) from exc
