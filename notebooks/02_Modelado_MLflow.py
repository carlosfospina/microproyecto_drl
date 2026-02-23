#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
02_Modelado_MLflow.py
---------------------
Entrenamiento y comparación de modelos supervisados para predecir excedencia de DRL.

Incluye:
- Split train/test 75/25 (estratificado)
- 3 modelos: Logistic Regression (baseline), Random Forest, Gradient Boosting
- Métricas: Accuracy, Precision, Recall, F1, ROC-AUC
- Matrices de confusión (PNG)
- Tabla comparativa de modelos (CSV)
- Feature importance del modelo seleccionado (CSV + PNG)
- Serialización del mejor modelo + LabelEncoder (PKL)

MLflow:
- Si está instalado, registra un experimento con params/metrics/artefactos.
- Si no está instalado, el script sigue corriendo y solo imprime una advertencia.

Ejecución (desde la raíz del repo):
    python notebooks/02_Modelado_MLflow.py
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    ConfusionMatrixDisplay,
)

# Intentar importar MLflow (opcional)
try:
    import mlflow
    import mlflow.sklearn

    MLFLOW_AVAILABLE = True
except Exception:
    mlflow = None  # type: ignore
    MLFLOW_AVAILABLE = False


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


@dataclass
class ModelResult:
    model_name: str
    accuracy: float
    precision: float
    recall: float
    f1: float
    roc_auc: float
    cm_path: str


def save_confusion_matrix_png(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    out_path: Path,
    title: str,
) -> None:
    cm = confusion_matrix(y_true, y_pred)
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=["No excede", "Excede"])
    fig, ax = plt.subplots(figsize=(5, 5))
    disp.plot(ax=ax, values_format="d", cmap="Blues", colorbar=False)
    ax.set_title(title)
    plt.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def compute_feature_importance(model: Any, feature_names: list[str]) -> pd.DataFrame:
    # Tree models
    if hasattr(model, "feature_importances_"):
        importances = np.asarray(model.feature_importances_, dtype=float)
    # Pipeline -> LogisticRegression
    elif isinstance(model, Pipeline) and "clf" in model.named_steps and hasattr(model.named_steps["clf"], "coef_"):
        importances = np.abs(model.named_steps["clf"].coef_[0])
    else:
        importances = np.zeros(len(feature_names), dtype=float)

    # Normalizar
    s = importances.sum()
    if s > 0:
        importances = importances / s

    df_fi = pd.DataFrame({"Variable": feature_names, "Importancia": importances}).sort_values(
        "Importancia", ascending=False
    )
    return df_fi


def main() -> int:
    root = project_root()
    data_path = root / "data" / "angiografia_dataset_1000_clean.csv"
    results_dir = root / "results"
    models_dir = root / "models"
    results_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    if not data_path.exists():
        raise FileNotFoundError(f"No se encontró el dataset en: {data_path}")

    df = pd.read_csv(data_path)

    target = "excede_DRL"
    feature_cols = ["PKA_Gycm2", "Kar_mGy", "Tiempo_Fluoroscopia_min", "Edad", "Peso", "Tipo_Procedimiento"]

    for c in feature_cols + [target]:
        if c not in df.columns:
            raise ValueError(f"Falta la columna requerida: {c}")

    # Encoding del tipo de procedimiento
    le = LabelEncoder()
    df["Tipo_Procedimiento_enc"] = le.fit_transform(df["Tipo_Procedimiento"])

    X = df[["PKA_Gycm2", "Kar_mGy", "Tiempo_Fluoroscopia_min", "Edad", "Peso", "Tipo_Procedimiento_enc"]].copy()
    y = df[target].astype(int).values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    models: Dict[str, Any] = {
        "Logistic Regression": Pipeline(
            [("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=2000, random_state=42))]
        ),
        "Random Forest": RandomForestClassifier(n_estimators=300, random_state=42),
        "Gradient Boosting": GradientBoostingClassifier(random_state=42),
    }

    # MLflow setup
    experiment_name = "DRL_Angiografia_Prediction"
    if MLFLOW_AVAILABLE:
        mlflow.set_experiment(experiment_name)
        print(f"[MLflow] Experimento activo: {experiment_name}")
    else:
        print("[WARN] MLflow no está instalado. Se omitirá tracking. (pip install mlflow)")

    results: list[ModelResult] = []
    best_model_name: Optional[str] = None
    best_model: Optional[Any] = None
    best_f1: float = -1.0

    for model_name, model in models.items():
        run_ctx = mlflow.start_run(run_name=model_name) if MLFLOW_AVAILABLE else None
        try:
            print(f"\n[INFO] Entrenando: {model_name}")
            model.fit(X_train, y_train)

            y_pred = model.predict(X_test)
            y_prob = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else y_pred.astype(float)

            acc = accuracy_score(y_test, y_pred)
            prec = precision_score(y_test, y_pred, zero_division=0)
            rec = recall_score(y_test, y_pred, zero_division=0)
            f1 = f1_score(y_test, y_pred, zero_division=0)
            auc = roc_auc_score(y_test, y_prob)

            # Confusion matrix
            cm_path = results_dir / f"confusion_matrix_{model_name.replace(' ', '_')}.png"
            save_confusion_matrix_png(
                y_true=y_test,
                y_pred=y_pred,
                out_path=cm_path,
                title=f"Matriz de Confusión - {model_name}",
            )

            res = ModelResult(
                model_name=model_name,
                accuracy=acc,
                precision=prec,
                recall=rec,
                f1=f1,
                roc_auc=auc,
                cm_path=str(cm_path),
            )
            results.append(res)

            print(f"[OK] {model_name} | acc={acc:.4f} f1={f1:.4f} auc={auc:.4f}")

            if MLFLOW_AVAILABLE:
                # Params (solo algunos para no llenar demasiado)
                params: Dict[str, Any] = {"model_name": model_name, "random_state": 42}
                if hasattr(model, "get_params"):
                    # Guardar un subconjunto de parámetros relevantes
                    subset = {}
                    for k, v in model.get_params().items():
                        if k in {"n_estimators", "max_depth", "learning_rate", "C"}:
                            subset[k] = v
                    params.update(subset)

                mlflow.log_params(params)
                mlflow.log_metrics(
                    {"accuracy": acc, "precision": prec, "recall": rec, "f1": f1, "roc_auc": auc}
                )
                mlflow.log_artifact(str(cm_path))
                try:
                    mlflow.sklearn.log_model(model, artifact_path="model")
                except Exception:
                    pass

            if f1 > best_f1:
                best_f1 = f1
                best_model_name = model_name
                best_model = model

        finally:
            if run_ctx is not None:
                run_ctx.__exit__(None, None, None)  # cerrar run

    # Tabla comparativa
    df_comp = pd.DataFrame([asdict(r) for r in results]).drop(columns=["cm_path"])
    df_comp = df_comp.sort_values("f1", ascending=False)
    out_comp = results_dir / "comparacion_modelos.csv"
    df_comp.to_csv(out_comp, index=False)
    print(f"\n[OK] Comparación de modelos guardada: {out_comp}")

    # Gráfico comparativo (fig4)
    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(df_comp))
    ax.bar(x - 0.2, df_comp["accuracy"], width=0.2, label="Accuracy")
    ax.bar(x, df_comp["f1"], width=0.2, label="F1")
    ax.bar(x + 0.2, df_comp["roc_auc"], width=0.2, label="ROC-AUC")
    ax.set_xticks(x)
    ax.set_xticklabels(df_comp["model_name"], rotation=20)
    ax.set_ylim(0, 1.05)
    ax.set_title("Comparación de Modelos")
    ax.legend()
    plt.tight_layout()
    fig4 = results_dir / "fig4_comparacion_modelos.png"
    fig.savefig(fig4, dpi=200)
    plt.close(fig)
    print(f"[OK] Figura guardada: {fig4}")

    if best_model is None or best_model_name is None:
        raise RuntimeError("No se pudo seleccionar un mejor modelo.")

    # Feature importance del mejor modelo
    feature_names = list(X.columns)
    df_fi = compute_feature_importance(best_model, feature_names)
    out_fi = results_dir / "feature_importance.csv"
    df_fi.to_csv(out_fi, index=False)
    print(f"[OK] Feature importance guardada: {out_fi}")

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(df_fi["Variable"][::-1], df_fi["Importancia"][::-1])
    ax.set_title("Importancia de Variables (modelo seleccionado)")
    ax.set_xlabel("Importancia (normalizada)")
    plt.tight_layout()
    fig5 = results_dir / "fig5_feature_importance.png"
    fig.savefig(fig5, dpi=200)
    plt.close(fig)
    print(f"[OK] Figura guardada: {fig5}")

    # Serialización
    model_path = models_dir / "best_model.pkl"
    encoder_path = models_dir / "label_encoder.pkl"
    joblib.dump(best_model, model_path)
    joblib.dump(le, encoder_path)
    print(f"[OK] Modelo guardado: {model_path}")
    print(f"[OK] LabelEncoder guardado: {encoder_path}")

    print(f"\n✅ Modelado finalizado. Mejor modelo: {best_model_name} (F1={best_f1:.4f})")
    if MLFLOW_AVAILABLE:
        print("ℹ️  Puedes ver los experimentos con: mlflow ui --host 127.0.0.1 --port 5000")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
