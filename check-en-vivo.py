#!/usr/bin/env python3
"""Atajo histórico: la fuente CANÓNICA de esta puerta vive en
.github/scripts/check-en-vivo.py (canon de puertas en el repo,
20 dic 2026). Los workflows invocan esta ruta de la raíz; no editar
aquí — editar la canónica."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).resolve().parent / ".github" / "scripts" / "check-en-vivo.py"), run_name="__main__")
