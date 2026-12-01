"""Exporta informe/INFORME.md a informe/INFORME.pdf.

No es parte del juego: necesita la librería ``markdown`` y Microsoft Edge (o
Chrome) instalados.

Uso:
    python -m pip install markdown
    python herramientas/exportar_pdf.py [--navegador RUTA]
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import markdown

RAIZ = Path(__file__).resolve().parents[1]
ORIGEN = RAIZ / "informe" / "INFORME.md"
DESTINO = RAIZ / "informe" / "INFORME.pdf"
NAVEGADORES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
]

ESTILO = """
@page { size: A4; margin: 18mm 16mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1a1a1a; }
h1 { font-size: 20pt; border-bottom: 2px solid #333; padding-bottom: 4px; }
h2 { font-size: 15pt; margin-top: 22px; border-bottom: 1px solid #aaa; padding-bottom: 2px; page-break-after: avoid; }
h3 { font-size: 12.5pt; margin-top: 16px; page-break-after: avoid; }
table { border-collapse: collapse; margin: 8px 0 12px; font-size: 9.5pt; page-break-inside: avoid; }
th, td { border: 1px solid #999; padding: 3px 7px; text-align: left; vertical-align: top; }
th { background: #eee; }
pre { background: #f6f6f6; border: 1px solid #ddd; padding: 8px; font-size: 7.6pt; line-height: 1.3;
      white-space: pre; page-break-inside: avoid; }
code { font-family: Consolas, 'Courier New', monospace; }
p code, li code, td code { background: #f2f2f2; padding: 0 3px; font-size: 9pt; }
hr { border: 0; border-top: 1px solid #ccc; }
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Exporta el informe a PDF.")
    parser.add_argument("--navegador", type=Path, help="Ruta a msedge.exe o chrome.exe.")
    argumentos = parser.parse_args()
    navegador = argumentos.navegador or next((n for n in NAVEGADORES if n.is_file()), None)
    if navegador is None:
        raise SystemExit("No se encontró Edge ni Chrome; indique la ruta con --navegador.")

    cuerpo = markdown.markdown(ORIGEN.read_text(encoding="utf-8"),
                               extensions=["tables", "fenced_code", "sane_lists"])
    html = DESTINO.with_suffix(".html")
    html.write_text(f"<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'><title>Informe</title>"
                    f"<style>{ESTILO}</style></head><body>{cuerpo}</body></html>", encoding="utf-8")
    try:
        subprocess.run([str(navegador), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={DESTINO}", html.as_uri()], check=True)
    finally:
        html.unlink(missing_ok=True)
    print(f"Informe exportado a {DESTINO}")


if __name__ == "__main__":
    main()
