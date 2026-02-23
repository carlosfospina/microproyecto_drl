#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
01_EDA_Completo.py
------------------
Análisis exploratorio de datos (EDA) para el microproyecto:
"Niveles de Referencia Diagnósticos (DRL) en Angiografía".

Este script:
- Carga el dataset limpio (CSV)
- Valida nulos/duplicados y tipos de datos
- Calcula DRLs por procedimiento (P75 de PKA)
- Exporta tablas (CSV) para el informe
- Genera visualizaciones (PNG) para el informe

Ejecución (desde la raíz del repo):
    python notebooks/01_EDA_Completo.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def main() -> int:
    root = project_root()
    data_path = root / "data" / "angiografia_dataset_1000_clean.csv"
    results_dir = root / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    if not data_path.exists():
        raise FileNotFoundError(f"No se encontró el dataset en: {data_path}")

    print(f"[INFO] Cargando dataset: {data_path}")
    df = pd.read_csv(data_path)

    # Tipos y limpieza ligera
    if "Fecha" in df.columns:
        df["Fecha"] = pd.to_datetime(df["Fecha"], errors="coerce")

    # Validaciones mínimas
    print("[INFO] Shape:", df.shape)
    print("[INFO] Columnas:", list(df.columns))

    nulos = df.isna().sum().sort_values(ascending=False)
    print("\n[INFO] Nulos por columna (top):\n", nulos.head(10))

    dup = df.duplicated().sum()
    print(f"\n[INFO] Duplicados: {dup}")

    # Variables numéricas de interés
    numeric_cols = ["PKA_Gycm2", "Kar_mGy", "Tiempo_Fluoroscopia_min", "Edad", "Peso"]
    for col in numeric_cols:
        if col not in df.columns:
            raise ValueError(f"Falta la columna requerida: {col}")

    # Estadísticas descriptivas
    desc = df[numeric_cols].describe().T
    out_desc = results_dir / "estadisticas_descriptivas.csv"
    desc.to_csv(out_desc, index=True)
    print(f"[OK] Tabla guardada: {out_desc}")

    # P75 por procedimiento (DRL de referencia)
    if "Tipo_Procedimiento" not in df.columns:
        raise ValueError("Falta la columna Tipo_Procedimiento")

    p75 = (
        df.groupby("Tipo_Procedimiento")["PKA_Gycm2"]
        .quantile(0.75)
        .reset_index()
        .rename(columns={"PKA_Gycm2": "P75_PKA_Gycm2"})
    )
    p75["n"] = df.groupby("Tipo_Procedimiento").size().values
    p75 = p75[["Tipo_Procedimiento", "n", "P75_PKA_Gycm2"]].sort_values("P75_PKA_Gycm2")

    out_p75 = results_dir / "P75_por_procedimiento.csv"
    p75.to_csv(out_p75, index=False)
    print(f"[OK] Tabla guardada: {out_p75}")

    # Resumen por tipo (útil para análisis y para el informe)
    target_col = "excede_DRL"
    if target_col not in df.columns:
        # Si el dataset no trae el target, lo construimos con base en P75 por procedimiento
        # (definición de DRL típica: excede si PKA > P75 del procedimiento).
        umbrales = dict(zip(p75["Tipo_Procedimiento"], p75["P75_PKA_Gycm2"]))
        df[target_col] = df["Tipo_Procedimiento"].map(umbrales)
        df[target_col] = (df["PKA_Gycm2"] > df[target_col]).astype(int)
        print("[WARN] La columna excede_DRL no existía. Se creó a partir de P75.")

    resumen = (
        df.groupby("Tipo_Procedimiento")[numeric_cols + [target_col]]
        .agg(
            n=("PKA_Gycm2", "size"),
            PKA_mean=("PKA_Gycm2", "mean"),
            PKA_std=("PKA_Gycm2", "std"),
            PKA_median=("PKA_Gycm2", "median"),
            Kar_mean=("Kar_mGy", "mean"),
            Tiempo_mean=("Tiempo_Fluoroscopia_min", "mean"),
            tasa_excede=(target_col, "mean"),
        )
        .reset_index()
    )

    out_resumen = results_dir / "resumen_por_tipo.csv"
    resumen.to_csv(out_resumen, index=False)
    print(f"[OK] Tabla guardada: {out_resumen}")

    # -----------------------------
    # Visualizaciones (PNG)
    # -----------------------------
    # Figura 1: Distribuciones + distribución de la variable objetivo
    fig, axes = plt.subplots(2, 3, figsize=(14, 8))
    axes = axes.flatten()
    for i, col in enumerate(numeric_cols):
        axes[i].hist(df[col].dropna(), bins=30)
        axes[i].set_title(f"Distribución de {col}")
        axes[i].set_xlabel(col)
        axes[i].set_ylabel("Frecuencia")

    # Distribución target
    counts = df[target_col].value_counts().sort_index()
    axes[5].bar(["No excede", "Excede"], counts.values)
    axes[5].set_title("Distribución de la variable objetivo")
    axes[5].set_ylabel("Conteo")

    plt.tight_layout()
    fig1 = results_dir / "fig1_distribuciones.png"
    fig.savefig(fig1, dpi=200)
    plt.close(fig)
    print(f"[OK] Figura guardada: {fig1}")

    # Figura 2: Boxplots PKA por procedimiento
    procedures = list(df["Tipo_Procedimiento"].unique())
    data_box = [df.loc[df["Tipo_Procedimiento"] == proc, "PKA_Gycm2"].values for proc in procedures]

    fig, ax = plt.subplots(figsize=(14, 6))
    ax.boxplot(data_box, labels=procedures, vert=True, showfliers=False)
    ax.set_title("PKA (Gy·cm²) por Tipo de Procedimiento")
    ax.set_ylabel("PKA_Gycm2")
    ax.tick_params(axis="x", rotation=30)

    plt.tight_layout()
    fig2 = results_dir / "fig2_boxplots.png"
    fig.savefig(fig2, dpi=200)
    plt.close(fig)
    print(f"[OK] Figura guardada: {fig2}")

    # Figura 3: Relación PKA vs Tiempo (coloreando por excedencia)
    fig, ax = plt.subplots(figsize=(10, 6))
    mask = df[target_col] == 1
    ax.scatter(
        df.loc[~mask, "Tiempo_Fluoroscopia_min"],
        df.loc[~mask, "PKA_Gycm2"],
        label="No excede",
        alpha=0.6,
    )
    ax.scatter(
        df.loc[mask, "Tiempo_Fluoroscopia_min"],
        df.loc[mask, "PKA_Gycm2"],
        label="Excede",
        alpha=0.6,
    )
    ax.set_title("Relación entre Tiempo de Fluoroscopia y PKA")
    ax.set_xlabel("Tiempo_Fluoroscopia_min")
    ax.set_ylabel("PKA_Gycm2")
    ax.legend()

    plt.tight_layout()
    fig3 = results_dir / "fig3_relaciones.png"
    fig.savefig(fig3, dpi=200)
    plt.close(fig)
    print(f"[OK] Figura guardada: {fig3}")

    print("\n✅ EDA finalizado. Revisa la carpeta /results para tablas y figuras.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
