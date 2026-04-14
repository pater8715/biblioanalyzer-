"""
Configuración de pytest para BiblioAnalyzer.
Agrega src/ al path para que los tests puedan importar los módulos.
"""
import sys
import os

# Agregar src/ al path de Python
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
