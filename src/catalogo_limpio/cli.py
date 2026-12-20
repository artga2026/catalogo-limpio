import argparse
import json
import sys
from pathlib import Path

from .core import clean_catalog, render_clean_csv, render_markdown


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="catalogo-limpio",
        description="Limpia un CSV de productos (precios europeos, "
                    "duplicados, espacios) sin inventar datos: sale el CSV "
                    "limpio y un informe de correcciones antes/después.")
    p.add_argument("entrada", help="CSV de productos desordenado")
    p.add_argument("--salida", help="dónde escribir el CSV limpio "
                                    "(por defecto: stdout)")
    p.add_argument("--informe", help="dónde escribir el informe "
                                     "(por defecto: stdout si hay --salida, "
                                     "si no, stderr)")
    p.add_argument("--json", action="store_true",
                   help="informe en JSON en vez de Markdown")
    a = p.parse_args(argv)

    try:
        text = Path(a.entrada).read_text(encoding="utf-8-sig")
        result = clean_catalog(text)
    except (OSError, ValueError) as e:
        print("catalogo-limpio: %s" % e, file=sys.stderr)
        return 2

    limpio = render_clean_csv(result)
    informe = (json.dumps(result, ensure_ascii=False, indent=2)
               if a.json else render_markdown(result))

    if a.salida:
        Path(a.salida).write_text(limpio, encoding="utf-8")
    else:
        sys.stdout.write(limpio)
    if a.informe:
        Path(a.informe).write_text(informe + "\n", encoding="utf-8")
    elif a.salida:
        print(informe)
    else:
        print(informe, file=sys.stderr)

    # 1 = hubo filas excluidas que una persona tiene que revisar.
    return 1 if result["resumen"]["filas_excluidas"] else 0


if __name__ == "__main__":
    sys.exit(main())
