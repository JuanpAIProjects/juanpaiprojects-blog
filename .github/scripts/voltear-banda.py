#!/usr/bin/env python3
"""Volteo post-evento de la banda «En desarrollo» (17 dic 2026).

La falla que lo nace: el 17 dic 2026 Micron reportó tras el cierre y
la banda siguió en futuro («reporta hoy tras el cierre… el consenso
espera») horas después del evento. Regla mecánica desde hoy: si la
hora del evento programado de la destacada ya pasó (hora MX) y el
texto sigue en futuro, el primer refresco posterior REESCRIBE la
banda a «resultado en curso de verificación» con su hora — nunca
deja texto en futuro tras la hora del evento. El desenlace con las
cifras reales verificadas lo asienta la corrida editorial siguiente
(hoy: el flip manual verificado contra el release de Micron); este
script garantiza el piso: jamás futuro vencido.

Corre en el workflow «Superficies editoriales vivas» (cada 30 min),
antes del commit. Sin llaves, sin fuentes externas: solo lee y, si
aplica, reescribe en-desarrollo.json del repo.
"""
import json, re, sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
ARCH = RAIZ / "en-desarrollo.json"
MX = ZoneInfo("America/Mexico_City")

FUTURO = ("reporta hoy", "reporta esta noche", "reporta tras el cierre",
          "reporta mañana", "se publica hoy", "sale hoy a las")
YA = ("ya reportó", "ya salio", "ya salió", "resultado en curso",
      "desenlace", "ya reporto")

def main():
    if not ARCH.exists():
        print("sin en-desarrollo.json: nada que voltear")
        return 0
    doc = json.loads(ARCH.read_text(encoding="utf-8"))
    ahora = datetime.now(MX)
    hoy = ahora.strftime("%Y-%m-%d")
    if doc.get("fecha") != hoy:
        print(f"banda de otro día ({doc.get('fecha')}): no se voltea")
        return 0
    texto = ((doc.get("titulo") or "") + " " + (doc.get("resumen") or "")).lower()
    m = re.search(r"\((\d{1,2}):(\d{2})", doc.get("resumen") or "")
    if "tras el cierre" in texto:
        h_ev, m_ev = (int(m.group(1)), int(m.group(2))) if m else (15, 0)
    elif m:
        h_ev, m_ev = int(m.group(1)), int(m.group(2))
    else:
        print("sin hora de evento detectable: no se voltea")
        return 0
    if (ahora.hour, ahora.minute) <= (h_ev, m_ev):
        print(f"evento a las {h_ev:02d}:{m_ev:02d} aún no ocurre: banda en futuro válida")
        return 0
    if any(s in texto for s in YA):
        print("la banda ya está en desenlace/verificación: no se toca")
        return 0
    if not any(s in texto for s in FUTURO):
        print("sin marcadores de futuro: no se toca")
        return 0
    hora = ahora.strftime("%H:%M")
    titulo = doc.get("titulo") or ""
    for viejo, nuevo in (("reporta esta noche", "reportó hoy"),
                         ("reporta hoy", "reportó hoy"),
                         ("reporta tras el cierre", "reportó tras el cierre"),
                         ("reporta mañana", "reportó")):
        titulo = titulo.replace(viejo, nuevo)
    doc["titulo"] = titulo
    doc["resumen"] = (
        f"El evento programado de hoy a las {h_ev:02d}:{m_ev:02d} (hora de México) ya ocurrió: "
        f"su resultado está en curso de verificación. Esta banda se volteó automáticamente a las "
        f"{hora} para no dejar el texto en futuro tras la hora del evento; el desenlace con las "
        f"cifras reales verificadas lo asienta la corrida editorial siguiente.")
    doc.setdefault("actualizaciones", []).append({
        "fecha": hoy, "hora": hora,
        "texto": "Volteo automático post-evento: la banda dejó el futuro y quedó en «resultado en curso de verificación» hasta el desenlace verificado."})
    doc["revision"] = f"{hoy} {hora}"
    ARCH.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"BANDA VOLTEADA a las {hora}: evento de las {h_ev:02d}:{m_ev:02d} ya ocurrió")
    return 0

if __name__ == "__main__":
    sys.exit(main())
