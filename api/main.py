#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FastAPI - Microproyecto DRL en Angiografía

Endpoints:
- GET  /               -> mensaje de bienvenida
- GET  /health         -> estado del servicio
- GET  /tipos-procedimiento -> lista de procedimientos válidos
- POST /predict        -> predicción de excedencia de DRL

Ejecución:
    uvicorn api.main:app --reload --host 127.0.0.1 --port 8000

Docs:
    http://127.0.0.1:8000/docs
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


class PredictRequest(BaseModel):
    PKA_Gycm2: float = Field(..., ge=0, description="Producto Kerma-Area (Gy·cm²)")
    Kar_mGy: float = Field(..., ge=0, description="Kerma en aire de referencia (mGy)")
    Tiempo_Fluoroscopia_min: float = Field(..., ge=0, description="Tiempo de fluoroscopia (min)")
    Edad: int = Field(..., ge=0, le=120)
    Peso: float = Field(..., ge=0, le=300)
    Tipo_Procedimiento: str = Field(..., description="Nombre del procedimiento (categoría)")


class PredictResponse(BaseModel):
    excede_DRL: bool
    probabilidad: float
    umbral_DRL_P75: float
    procedimiento: str
    mensaje: str


app = FastAPI(
    title="API - Predictor de Excedencia DRL (Angiografía)",
    version="1.0.0",
    description="API para inferencia de excedencia de DRL (P75) en procedimientos angiográficos.",
)

MODEL = None
ENCODER = None
P75_BY_PROC: Dict[str, float] = {}


@app.on_event("startup")
def load_artifacts() -> None:
    global MODEL, ENCODER, P75_BY_PROC

    root = project_root()

    model_path = root / "models" / "best_model.pkl"
    encoder_path = root / "models" / "label_encoder.pkl"

    if not model_path.exists():
        raise RuntimeError(f"No se encontró el modelo entrenado: {model_path}")
    if not encoder_path.exists():
        raise RuntimeError(f"No se encontró el encoder: {encoder_path}")

    MODEL = joblib.load(model_path)
    ENCODER = joblib.load(encoder_path)

    # Cargar P75 desde results si existe, si no, calcularlo desde data
    p75_path = root / "results" / "P75_por_procedimiento.csv"
    if p75_path.exists():
        p75_df = pd.read_csv(p75_path)
        # columnas esperadas: Tipo_Procedimiento, n, P75_PKA_Gycm2
        P75_BY_PROC = dict(zip(p75_df["Tipo_Procedimiento"], p75_df["P75_PKA_Gycm2"]))
    else:
        data_path = root / "data" / "angiografia_dataset_1000_clean.csv"
        df = pd.read_csv(data_path)
        p75 = df.groupby("Tipo_Procedimiento")["PKA_Gycm2"].quantile(0.75)
        P75_BY_PROC = p75.to_dict()


@app.get("/")
def root() -> dict:
    return {
        "message": "API activa. Visita /docs para documentación Swagger.",
        "docs": "/docs",
        "health": "/health",
        "predict": "/predict",
    }


@app.get("/health")
def health() -> dict:
    ok = MODEL is not None and ENCODER is not None and len(P75_BY_PROC) > 0
    return {"status": "ok" if ok else "error"}


@app.get("/tipos-procedimiento")
def tipos_procedimiento() -> List[str]:
    return sorted(list(P75_BY_PROC.keys()))


@app.post("/predict", response_model=PredictResponse)
def predict(payload: PredictRequest) -> PredictResponse:
    if MODEL is None or ENCODER is None:
        raise HTTPException(status_code=500, detail="Modelo no cargado.")

    proc = payload.Tipo_Procedimiento
    if proc not in P75_BY_PROC:
        raise HTTPException(
            status_code=400,
            detail=f"Tipo_Procedimiento inválido: '{proc}'. Usa /tipos-procedimiento para ver opciones.",
        )

    # Vector de características (mismo orden usado en entrenamiento)
    try:
        proc_enc = int(ENCODER.transform([proc])[0])
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"No se pudo codificar el procedimiento: {e}")

    X = [[
        payload.PKA_Gycm2,
        payload.Kar_mGy,
        payload.Tiempo_Fluoroscopia_min,
        payload.Edad,
        payload.Peso,
        proc_enc,
    ]]

    try:
        prob = float(MODEL.predict_proba(X)[0][1]) if hasattr(MODEL, "predict_proba") else float(MODEL.predict(X)[0])
        pred = 1 if prob >= 0.5 else 0
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error durante la predicción: {e}")

    umbral = float(P75_BY_PROC[proc])
    excede = bool(pred == 1)
    msg = (
        f"⚠️ Riesgo: el procedimiento podría exceder el DRL (P75={umbral:.2f} Gy·cm²)."
        if excede
        else f"✅ Bajo riesgo: el procedimiento probablemente NO excede el DRL (P75={umbral:.2f} Gy·cm²)."
    )

    return PredictResponse(
        excede_DRL=excede,
        probabilidad=prob,
        umbral_DRL_P75=umbral,
        procedimiento=proc,
        mensaje=msg,
    )


if __name__ == "__main__":
    # Permite ejecutar con: python api/main.py (desde la raíz)
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=False)
