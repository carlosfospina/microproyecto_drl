#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dashboard Streamlit - Microproyecto DRL en Angiografía

Ejecución:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
import plotly.graph_objects as go


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def main() -> None:
    st.set_page_config(page_title="Predictor DRL - Angiografía", layout="wide")
    st.title("🏥 Predictor de Excedencia de DRL en Angiografía")

    # Configuración API
    default_api_url = os.getenv("API_URL", "http://127.0.0.1:8000")
    api_url = st.sidebar.text_input("URL de la API", value=default_api_url)

    # Cargar tabla P75 si existe
    root = project_root()
    p75_path = root / "results" / "P75_por_procedimiento.csv"
    p75_df = pd.read_csv(p75_path) if p75_path.exists() else None

    # Obtener tipos desde API
    tipos = []
    try:
        tipos = requests.get(f"{api_url}/tipos-procedimiento", timeout=5).json()
    except Exception:
        st.sidebar.warning("No se pudo conectar a la API. Verifica que esté corriendo en la URL indicada.")

    tabs = st.tabs(["🔮 Predicción", "📌 DRLs (P75)", "📈 Resultados / Figuras"])

    # -----------------------------
    # Tab 1: Predicción
    # -----------------------------
    with tabs[0]:
        st.subheader("Ingresar datos del procedimiento")

        with st.form("predict_form"):
            c1, c2, c3 = st.columns(3)

            with c1:
                pka = st.number_input("PKA (Gy·cm²)", min_value=0.0, value=70.0, step=1.0)
                kar = st.number_input("Ka,r (mGy)", min_value=0.0, value=550.0, step=10.0)

            with c2:
                tiempo = st.number_input("Tiempo Fluoroscopia (min)", min_value=0.0, value=12.0, step=0.5)
                edad = st.number_input("Edad (años)", min_value=0, value=60, step=1)

            with c3:
                peso = st.number_input("Peso (kg)", min_value=0.0, value=75.0, step=1.0)
                tipo = st.selectbox("Tipo de Procedimiento", options=tipos if tipos else ["(API no disponible)"])

            submitted = st.form_submit_button("🔍 Predecir")

        if submitted and tipos:
            payload = {
                "PKA_Gycm2": float(pka),
                "Kar_mGy": float(kar),
                "Tiempo_Fluoroscopia_min": float(tiempo),
                "Edad": int(edad),
                "Peso": float(peso),
                "Tipo_Procedimiento": str(tipo),
            }

            try:
                resp = requests.post(f"{api_url}/predict", json=payload, timeout=10)
                if resp.status_code != 200:
                    st.error(f"Error {resp.status_code}: {resp.text}")
                else:
                    result = resp.json()
                    prob = float(result["probabilidad"]) * 100.0

                    fig = go.Figure(
                        go.Indicator(
                            mode="gauge+number",
                            value=prob,
                            title={"text": "Probabilidad de exceder DRL"},
                            gauge={"axis": {"range": [0, 100]}},
                        )
                    )
                    st.plotly_chart(fig, use_container_width=True)

                    if result["excede_DRL"]:
                        st.error(result["mensaje"])
                    else:
                        st.success(result["mensaje"])

                    st.caption(
                        f"Procedimiento: {result['procedimiento']} | DRL (P75): {result['umbral_DRL_P75']:.2f} Gy·cm²"
                    )

                    with st.expander("Ver JSON completo"):
                        st.json(result)

            except Exception as e:
                st.error(f"No fue posible obtener predicción: {e}")

    # -----------------------------
    # Tab 2: P75
    # -----------------------------
    with tabs[1]:
        st.subheader("DRLs (P75) por tipo de procedimiento")
        if p75_df is None:
            st.info("No se encontró results/P75_por_procedimiento.csv. Ejecuta el EDA primero.")
        else:
            st.dataframe(p75_df, use_container_width=True)

    # -----------------------------
    # Tab 3: Figuras
    # -----------------------------
    with tabs[2]:
        st.subheader("Figuras generadas por el pipeline (results/)")
        figs = [
            ("Distribuciones", root / "results" / "fig1_distribuciones.png"),
            ("Boxplots PKA por procedimiento", root / "results" / "fig2_boxplots.png"),
            ("Relación PKA vs Tiempo", root / "results" / "fig3_relaciones.png"),
            ("Comparación modelos", root / "results" / "fig4_comparacion_modelos.png"),
            ("Importancia de variables", root / "results" / "fig5_feature_importance.png"),
        ]
        for title, path in figs:
            st.markdown(f"**{title}**")
            if path.exists():
                st.image(str(path), use_column_width=True)
            else:
                st.caption(f"No existe: {path}. Ejecuta los scripts de notebooks/.")

    st.sidebar.markdown("---")
    st.sidebar.markdown("**Tips:**")
    st.sidebar.markdown("- Levanta la API con `uvicorn api.main:app --reload`")
    st.sidebar.markdown("- Luego ejecuta el dashboard con `streamlit run dashboard/app.py`")


if __name__ == "__main__":
    main()
