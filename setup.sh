#!/bin/bash
# ============================================================================
# SCRIPT DE SETUP RÁPIDO
# Microproyecto: DRL en Angiografía
# ============================================================================

echo "================================================================"
echo "  SETUP AUTOMÁTICO - MICROPROYECTO DRL ANGIOGRAFÍA"
echo "================================================================"

# Verificar Python
echo ""
echo "[1/5] Verificando Python..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 no encontrado. Por favor instala Python 3.9 o superior."
    exit 1
fi
PYTHON_VERSION=$(python3 --version)
echo "✓ $PYTHON_VERSION encontrado"

# Crear entorno virtual si no existe
echo ""
echo "[2/5] Configurando entorno virtual..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Entorno virtual creado"
else
    echo "✓ Entorno virtual ya existe"
fi

# Activar entorno virtual
echo ""
echo "[3/5] Activando entorno virtual..."
source venv/bin/activate
echo "✓ Entorno activado"

# Instalar dependencias
echo ""
echo "[4/5] Instalando dependencias..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements/requirements.txt
echo "✓ Dependencias instaladas"

# Verificar estructura de directorios
echo ""
echo "[5/5] Verificando estructura de directorios..."
mkdir -p data models results mlruns
echo "✓ Directorios verificados"

echo ""
echo "================================================================"
echo "  ✅ SETUP COMPLETADO"
echo "================================================================"
echo ""
echo "📋 PRÓXIMOS PASOS:"
echo ""
echo "1. Ejecutar EDA:"
echo "   cd notebooks && python 01_EDA_Completo.py"
echo ""
echo "2. Entrenar modelos:"
echo "   cd notebooks && python 02_Modelado_MLflow.py"
echo ""
echo "3. Ver experimentos en MLflow:"
echo "   mlflow ui --host 127.0.0.1 --port 5000"
echo ""
echo "4. Iniciar API:"
echo "   cd api && python main.py"
echo ""
echo "5. Iniciar Dashboard:"
echo "   cd dashboard && streamlit run app.py"
echo ""
echo "================================================================"
