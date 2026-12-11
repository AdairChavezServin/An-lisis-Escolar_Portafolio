"""Crea control_academico.db ejecutando sql/Trabajo_Final.sql sentencia por sentencia.

El script SQL incluye pruebas que fallan a propósito (para demostrar que los
triggers y restricciones rechazan datos inválidos). Por eso no se usa
executescript(), que se detendría en el primer error: aquí cada error esperado
se reporta y la ejecución continúa.
"""
import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ / "sql" / "Trabajo_Final.sql"
BASE = RAIZ / "control_academico.db"


def sentencias(texto):
    """Separa el script en sentencias completas (respeta triggers y comentarios)."""
    acumulado = ""
    for linea in texto.splitlines(keepends=True):
        acumulado += linea
        if sqlite3.complete_statement(acumulado):
            yield acumulado
            acumulado = ""


def main():
    if BASE.exists():
        BASE.unlink()
    con = sqlite3.connect(BASE)
    con.isolation_level = None  # el script maneja sus propias transacciones
    texto = SCRIPT.read_text(encoding="utf-8")
    rechazos = []
    for s in sentencias(texto):
        cuerpo = "\n".join(l for l in s.splitlines() if not l.strip().startswith("--")).strip()
        if not cuerpo:
            continue
        try:
            con.execute(cuerpo).fetchall()
        except sqlite3.Error as e:
            rechazos.append((cuerpo.splitlines()[0][:60], str(e)))

    print("Base creada:", BASE.name)
    tablas = ["departamento", "carrera", "profesor", "estudiante", "materia",
              "materia_requisito", "periodo", "grupo", "inscripcion", "calificacion"]
    for t in tablas:
        n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t:18}{n:>6}")
    print(f"\nSentencias rechazadas durante la ejecución: {len(rechazos)}")
    for inicio, msg in rechazos:
        print(f"  - {inicio}... -> {msg}")
    con.close()


if __name__ == "__main__":
    main()
