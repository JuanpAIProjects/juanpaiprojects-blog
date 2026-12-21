#!/usr/bin/env python3
"""Atajo histórico: la fuente CANÓNICA de esta puerta vive en
.github/scripts/check-sitemap.py (canon de puertas en el repo,
20 dic 2026). Los workflows invocan esta ruta de la raíz; no editar
aquí — editar la canónica."""
import runpy, sys
from pathlib import Path
sys.argv = [str(Path(__file__).resolve().parent / ".github" / "scripts" / "check-sitemap.py")] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
