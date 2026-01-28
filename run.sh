#!/bin/bash

# Script de démarrage pour MCP-NetSim
# Ce script installe les dépendances et lance l'interface web

echo "⚡ MCP-NetSim - Script de démarrage"
echo "===================================="
echo ""

# Vérifier Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 n'est pas installé"
    exit 1
fi

echo "✓ Python trouvé: $(python3 --version)"
echo ""

# Vérifier pip
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 n'est pas installé"
    exit 1
fi

echo "✓ pip trouvé"
echo ""

# Installer les dépendances si nécessaire
echo "📦 Vérification des dépendances..."
echo ""

# Liste des packages essentiels
PACKAGES=("streamlit" "pypsa" "pandapower" "plotly" "numpy" "pandas" "matplotlib" "scipy" "openpyxl")

for package in "${PACKAGES[@]}"; do
    if python3 -c "import $package" 2>/dev/null; then
        echo "  ✓ $package est installé"
    else
        echo "  ⚠ $package n'est pas installé - installation en cours..."
        pip3 install --user --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org "$package" 2>&1 | grep -E "(Successfully|already|error)" || echo "    Installation de $package..."
    fi
done

echo ""
echo "🚀 Lancement de l'interface web..."
echo ""

# Lancer Streamlit
python3 -m streamlit run app.py
