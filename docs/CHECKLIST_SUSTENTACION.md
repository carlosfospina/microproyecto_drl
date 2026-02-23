# ✅ Checklist de Sustentación - Microproyecto DRL en Angiografía

Este checklist te ayuda a preparar la defensa (y a verificar que la Entrega 2 esté completa).

---

## 1) Dataset y definición del problema
- [ ] Sé explicar qué es un DRL y por qué se usa P75 (percentil 75) como umbral.
- [ ] Puedo describir el dataset (variables, tamaño, balance de clases).
- [ ] Puedo explicar cómo se construye/valida la variable objetivo `excede_DRL`.

## 2) EDA
- [ ] Tablas exportadas a `results/`:
  - [ ] `estadisticas_descriptivas.csv`
  - [ ] `P75_por_procedimiento.csv`
  - [ ] `resumen_por_tipo.csv`
- [ ] Figuras exportadas a `results/`:
  - [ ] `fig1_distribuciones.png`
  - [ ] `fig2_boxplots.png`
  - [ ] `fig3_relaciones.png`
- [ ] Hallazgos clave (2-3 bullets) listos para el informe.

## 3) Modelado
- [ ] Comparé al menos 3 modelos (baseline + 2 avanzados).
- [ ] Reporté métricas: Accuracy, Precision, Recall, F1, ROC-AUC.
- [ ] Guardé matrices de confusión en `results/`.
- [ ] Guardé tabla comparativa en `results/comparacion_modelos.csv`.
- [ ] Seleccioné el mejor modelo con un criterio claro (p.ej., F1 balanceado).

## 4) MLflow (si aplica en tu curso)
- [ ] Experimento creado y documentado (nombre consistente).
- [ ] 1 run por modelo con params + metrics + artifacts.
- [ ] Sé mostrar evidencia (screenshot o explicación) en el informe.

## 5) API (FastAPI)
- [ ] Endpoint `POST /predict` funcionando.
- [ ] Validación con Pydantic (tipos y rangos).
- [ ] Manejo de errores (HTTP 400/500).
- [ ] Swagger en `/docs`.
- [ ] Tests simples (`api/test_api.py`) ejecutables.

## 6) Dashboard (Streamlit)
- [ ] Formulario de entrada (6 campos).
- [ ] Conecta a la API y muestra resultado.
- [ ] Incluye contexto (tabla P75 y/o figuras).

## 7) Informe técnico
- [ ] Máximo 10 páginas (según guía).
- [ ] Incluye: problema, datos, metodología, resultados, arquitectura, API, dashboard, conclusiones, referencias.

---

## Preguntas típicas y respuestas rápidas (para practicar)
- **¿Por qué P75?** Porque DRL se define como umbral de referencia en el percentil 75 por tipo de procedimiento.
- **¿Por qué 3 modelos?** Para comparar baseline vs modelos no lineales (ensemble) y justificar la elección.
- **¿Cómo se despliega?** Modelo serializado -> API -> Dashboard.
- **¿Qué falta para producción?** Autenticación, monitoreo, versionado formal de datos, CI/CD, contenedores (Docker), etc.
