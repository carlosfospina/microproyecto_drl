#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Suite simple de tests para la API.

1) Levanta la API en otra terminal:
   uvicorn api.main:app --host 127.0.0.1 --port 8000

2) Ejecuta:
   python api/test_api.py
"""

from __future__ import annotations

import os
import sys
import time
import requests


BASE_URL = os.getenv("API_URL", "http://127.0.0.1:8000")


def assert_status(resp, expected=200):
    if resp.status_code != expected:
        raise AssertionError(f"Esperado {expected}, obtuve {resp.status_code}. Body: {resp.text}")


def main() -> int:
    print(f"[INFO] Probando API en: {BASE_URL}")

    # Espera corta por si el servidor está iniciando
    time.sleep(0.5)

    r = requests.get(f"{BASE_URL}/health", timeout=10)
    assert_status(r, 200)
    print("[OK] /health:", r.json())

    r = requests.get(f"{BASE_URL}/tipos-procedimiento", timeout=10)
    assert_status(r, 200)
    tipos = r.json()
    if not isinstance(tipos, list) or len(tipos) == 0:
        raise AssertionError("La lista de tipos de procedimiento está vacía.")
    print("[OK] /tipos-procedimiento:", tipos)

    # Payload de ejemplo (elige el primer procedimiento disponible)
    payload = {
        "PKA_Gycm2": 80.0,
        "Kar_mGy": 600.0,
        "Tiempo_Fluoroscopia_min": 12.0,
        "Edad": 60,
        "Peso": 75.0,
        "Tipo_Procedimiento": tipos[0],
    }

    r = requests.post(f"{BASE_URL}/predict", json=payload, timeout=10)
    assert_status(r, 200)
    pred = r.json()
    print("[OK] /predict:", pred)

    # Caso inválido: procedimiento inexistente
    payload_bad = dict(payload)
    payload_bad["Tipo_Procedimiento"] = "Procedimiento Inexistente"
    r = requests.post(f"{BASE_URL}/predict", json=payload_bad, timeout=10)
    assert_status(r, 400)
    print("[OK] /predict (bad procedure) devuelve 400")

    print("\n✅ Tests completados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
