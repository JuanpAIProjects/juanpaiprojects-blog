# -*- coding: utf-8 -*-
"""ASENTAR EL RETO (25 dic 2026): la salud de EL RETO se escribe
desde un script, no desde un heredoc del workflow, para que el
ciclo de regeneración del commit principal pueda re-asentarla
tras un reset --hard (el heredoc se perdía y reto-salud quedaba
fósil aunque la ronda saliera). Uso: asentar-reto.py ok|fail —
sin argumento, deriva el estado corriendo check-reto-juego.py."""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]

def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else "auto"
    if modo == "auto":
        p = subprocess.run([sys.executable, str(RAIZ / "check-reto-juego.py")],
                           capture_output=True, text=True, cwd=RAIZ)
        ok = p.returncode == 0
    else:
        ok = modo == "ok"
    ahora = datetime.now(ZoneInfo("America/Mexico_City"))
    salud = {"fecha": ahora.strftime("%Y-%m-%d"),
             "generado": ahora.strftime("%Y-%m-%d %H:%M"),
             "estado": "OK" if ok else "FALLÓ",
             "motivo": "ronda del día generada y su puerta en verde" if ok else
                       "generar-reto-juego o check-reto-juego reprobó; la ronda anterior no se republica como nueva y el resto de superficies sí sale"}
    (RAIZ / ".github" / "reto-salud.json").write_text(
        json.dumps(salud, ensure_ascii=False, indent=1), encoding="utf-8")
    print("reto-salud:", salud["estado"])
    return 0

if __name__ == "__main__":
    sys.exit(main())
