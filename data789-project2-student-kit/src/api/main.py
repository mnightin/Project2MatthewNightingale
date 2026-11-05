"""
FastAPI serving app.

PROVIDED: app setup, model/feature-store load at startup, /health, /model/info,
and the request/response schemas (so input validation → HTTP 422 works for free).
YOU IMPLEMENT: the bodies of /predict and /predict_batch (graded: FastAPI Serving, 16 pts).
"""
from __future__ import annotations

import os
import time
from typing import List, Optional

from fastapi import FastAPI
from pydantic import BaseModel

from src.api.fraud_detector import FraudDetector
from src.streaming.feature_store import FeatureStore

app = FastAPI(title="TrustBank Fraud Detection API")

# Loaded once at startup (do NOT load the model per-request).
detector = FraudDetector()
store = FeatureStore()


class Transaction(BaseModel):
    customer_id: str
    amount: float
    merchant_category: str
    is_online: bool
    timestamp: str
    transaction_id: Optional[str] = None


class FraudPrediction(BaseModel):
    transaction_id: Optional[str] = None
    fraud_probability: float
    is_fraud: int
    model_version: str
    latency_ms: float


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/model/info")
async def model_info():
    return {"model_version": detector.model_version}


def _score(txn: Transaction, feats: Optional[dict], started: float) -> FraudPrediction:
    merged = {**(feats or {}), **txn.model_dump()}
    result = detector.predict(merged)
    return FraudPrediction(
        transaction_id=txn.transaction_id,
        latency_ms=round((time.perf_counter() - started) * 1000.0, 3),
        **result,
    )


@app.post("/predict", response_model=FraudPrediction)
async def predict_fraud(txn: Transaction):
    started = time.perf_counter()
    try:
        feats = store.get_customer_features(txn.customer_id)
    except Exception as exc:
        print(f"[api] feature lookup failed: {exc}", flush=True)
        feats = None
    return _score(txn, feats, started)


@app.post("/predict_batch", response_model=List[FraudPrediction])
async def predict_fraud_batch(txns: List[Transaction]):
    started = time.perf_counter()
    try:
        feats = store.get_customer_features_batch(list({t.customer_id for t in txns}))
    except Exception as exc:
        print(f"[api] batch feature lookup failed: {exc}", flush=True)
        feats = {}
    return [_score(t, feats.get(t.customer_id), started) for t in txns]
