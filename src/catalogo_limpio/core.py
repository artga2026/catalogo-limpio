"""CatálogoLimpio: limpia un CSV de productos sin inventar datos.

Regla de oro: ninguna corrección inventa datos. Todo cambio queda en el
informe con fila y antes/después; lo que no se puede corregir sin inventar
(precio ausente o inválido, SKU duplicado) se excluye del CSV limpio y se
lista en el informe para que una persona decida.
"""
import csv
import io
import re
import unicodedata
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

# Alias de columnas por idioma (ES/EN/IT), comparados sin acentos ni símbolos.
ALIASES = {
    "sku": {"sku", "codigo", "codice", "code", "id", "referencia", "ref",
            "articulo", "articolo", "item", "ean", "barcode"},
    "nombre": {"nombre", "name", "nome", "producto", "product", "prodotto",
               "descripcion", "description", "descrizione", "titulo",
               "title", "titolo"},
    "precio": {"precio", "price", "prezzo", "importe", "amount", "costo",
               "cost", "valor", "value", "valore", "pvp", "preziovendita",
               "precioventa", "saleprice"},
    "stock": {"stock", "existencias", "giacenza", "inventario", "inventory",
              "cantidad", "quantity", "quantita", "unidades", "units",
              "pezzi", "disponible", "disponibilita", "qty"},
}

CAMPOS = ["sku", "nombre", "precio", "stock"]


def _norm_header(h):
    h = unicodedata.normalize("NFKD", h or "")
    h = "".join(c for c in h if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", h.lower())


def detect_delimiter(text):
    """Separador por conteo en la cabecera: coma, punto y coma o tabulador."""
    first = text.splitlines()[0] if text.splitlines() else ""
    counts = {d: first.count(d) for d in (",", ";", "\t")}
    best = max(counts, key=counts.get)
    return best if counts[best] else ","


def detect_columns(headers):
    """Mapea campo canónico -> nombre de columna original."""
    found = {}
    for h in headers:
        n = _norm_header(h)
        for campo, alias in ALIASES.items():
            if n in alias and campo not in found:
                found[campo] = h
    return found


def parse_price(raw):
    """Precio europeo o anglosajón -> Decimal con 2 decimales, o None.

    Acepta: 12,5 / 1.234,56 / € 9,99 / 12.50 / 1,234.56 / 1.234 (miles).
    Devuelve None si está vacío, es negativo o no es un número reconocible:
    nunca se inventa un precio.
    """
    if raw is None:
        return None
    s = str(raw).strip()
    s = re.sub(r"(?i)\b(eur|usd|gbp)\b", "", s)
    s = s.replace("€", "").replace("$", "").replace("£", "")
    s = re.sub(r"[\s  ]", "", s)
    if not s or not re.fullmatch(r"[+-]?[0-9.,]+", s):
        return None
    if s.startswith("-"):
        return None
    s = s.lstrip("+")
    try:
        if "," in s and "." in s:
            # El último separador es el decimal; el otro, miles.
            if s.rfind(",") > s.rfind("."):
                s = s.replace(".", "").replace(",", ".")
            else:
                s = s.replace(",", "")
        elif "," in s:
            if s.count(",") > 1:  # 1,234,567 = miles anglosajones
                s = s.replace(",", "")
            else:
                s = s.replace(",", ".")
        elif "." in s and re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
            s = s.replace(".", "")  # 1.234 = mil doscientos treinta y cuatro
        value = Decimal(s)
    except InvalidOperation:
        return None
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _parse_stock(raw):
    """-> (texto_limpio, entero_o_None). No inventa: si no es número, queda
    el texto recortado tal cual y el llamador lo reporta."""
    s = (raw or "").strip()
    if not s:
        return "", None
    t = re.sub(r"[\s ]", "", s)
    if re.fullmatch(r"[+-]?\d+", t):
        n = int(t)
        return str(n), n
    if re.fullmatch(r"[+-]?\d+[.,]0+", t):  # 10,0 / 10.00
        n = int(re.split(r"[.,]", t)[0])
        return str(n), n
    return s, None


def clean_catalog(text):
    """Limpia el CSV (texto) y devuelve el resultado completo como dict."""
    text = text.lstrip("﻿")
    if not text.strip():
        raise ValueError("el CSV está vacío")
    delimiter = detect_delimiter(text)
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if not reader.fieldnames:
        raise ValueError("el CSV no tiene cabecera")
    columns = detect_columns(reader.fieldnames)
    if "precio" not in columns:
        raise ValueError(
            "no se encontró columna de precio (precio/price/prezzo) en: "
            + ", ".join(reader.fieldnames))
    if "sku" not in columns and "nombre" not in columns:
        raise ValueError(
            "no se encontró columna de SKU ni de nombre en: "
            + ", ".join(reader.fieldnames))

    limpias, correcciones, excluidas, avisos = [], [], [], []
    seen_sku = {}
    filas_entrada = 0

    def corr(fila, campo, antes, despues, tipo):
        if antes != despues:
            correcciones.append({"fila": fila, "campo": campo, "tipo": tipo,
                                 "antes": antes, "despues": despues})

    for i, row in enumerate(reader):
        fila = i + 2  # línea en el archivo: la cabecera es la 1
        raw = {c: (row.get(columns[c]) if c in columns else "") or ""
               for c in CAMPOS}
        if not any(v.strip() for v in raw.values()):
            continue  # línea en blanco: no es un producto
        filas_entrada += 1

        sku = raw["sku"].strip()
        corr(fila, "sku", raw["sku"], sku, "espacios")
        nombre = re.sub(r"\s+", " ", raw["nombre"]).strip()
        corr(fila, "nombre", raw["nombre"], nombre, "espacios")

        def excluir(motivo):
            excluidas.append({"fila": fila, "sku": sku, "motivo": motivo,
                              "valores": {c: raw[c] for c in CAMPOS}})

        # Precio: sin precio válido no hay producto vendible; no se inventa.
        precio_raw = raw["precio"]
        precio = parse_price(precio_raw)
        if precio is None:
            motivo = ("sin precio" if not precio_raw.strip()
                      else "precio inválido: %r" % precio_raw.strip())
            excluir(motivo + "; excluida del limpio, revisar a mano")
            continue
        precio_txt = format(precio, ".2f")
        corr(fila, "precio", precio_raw, precio_txt, "precio_normalizado")

        # Duplicado por SKU (sin distinguir mayúsculas): queda el primero.
        if sku:
            key = sku.casefold()
            if key in seen_sku:
                excluir("SKU duplicado de la fila %d; se conserva el primero"
                        % seen_sku[key])
                continue
            seen_sku[key] = fila
        else:
            avisos.append({"fila": fila, "campo": "sku",
                           "aviso": "SKU vacío; no se puede controlar duplicados"})


        stock_txt, stock_n = _parse_stock(raw["stock"])
        corr(fila, "stock", raw["stock"], stock_txt,
             "espacios" if raw["stock"].strip() == stock_txt
             else "stock_normalizado")
        if "stock" in columns:
            if stock_txt == "":
                avisos.append({"fila": fila, "campo": "stock",
                               "aviso": "stock vacío; queda vacío, no se inventa"})
            elif stock_n is None:
                avisos.append({"fila": fila, "campo": "stock",
                               "aviso": "stock no numérico: %r; queda tal cual"
                                        % stock_txt})
            elif stock_n < 0:
                avisos.append({"fila": fila, "campo": "stock",
                               "aviso": "stock negativo (%d); queda tal cual, "
                                        "revisar" % stock_n})
        if not nombre:
            avisos.append({"fila": fila, "campo": "nombre",
                           "aviso": "nombre vacío; queda vacío, no se inventa"})

        limpias.append({"sku": sku, "nombre": nombre,
                        "precio": precio_txt, "stock": stock_txt})

    return {
        "resumen": {
            "filas_entrada": filas_entrada,
            "filas_limpias": len(limpias),
            "filas_excluidas": len(excluidas),
            "correcciones": len(correcciones),
            "avisos": len(avisos),
            "separador": delimiter,
            "columnas_detectadas": columns,
        },
        "limpias": limpias,
        "correcciones": correcciones,
        "excluidas": excluidas,
        "avisos": avisos,
    }


def render_clean_csv(result):
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=CAMPOS, lineterminator="\n")
    w.writeheader()
    w.writerows(result["limpias"])
    return out.getvalue()


def render_markdown(result):
    r = result["resumen"]
    sep = {"\t": "tabulador"}.get(r["separador"], repr(r["separador"]))
    cols = ", ".join("%s←%s" % (c, r["columnas_detectadas"][c])
                     for c in CAMPOS if c in r["columnas_detectadas"])
    lines = [
        "# Informe CatálogoLimpio",
        "",
        "- Filas de entrada: %d" % r["filas_entrada"],
        "- Filas limpias: %d" % r["filas_limpias"],
        "- Filas excluidas: %d" % r["filas_excluidas"],
        "- Correcciones: %d" % r["correcciones"],
        "- Avisos: %d" % r["avisos"],
        "- Separador detectado: %s" % sep,
        "- Columnas detectadas: %s" % cols,
        "",
        "Ninguna corrección inventa datos: todo cambio está abajo con fila "
        "y antes/después.",
        "",
        "## Correcciones",
        "",
    ]
    if result["correcciones"]:
        lines += ["| Fila | Campo | Tipo | Antes | Después |",
                  "|---|---|---|---|---|"]
        for c in result["correcciones"]:
            lines.append("| %d | %s | %s | `%s` | `%s` |"
                         % (c["fila"], c["campo"], c["tipo"],
                            c["antes"], c["despues"]))
    else:
        lines.append("Sin correcciones.")
    lines += ["", "## Filas excluidas (revisar a mano)", ""]
    if result["excluidas"]:
        for e in result["excluidas"]:
            vals = "; ".join("%s=%r" % (c, e["valores"][c]) for c in CAMPOS)
            lines.append("- Fila %d (SKU `%s`): %s — %s"
                         % (e["fila"], e["sku"], e["motivo"], vals))
    else:
        lines.append("Ninguna.")
    lines += ["", "## Avisos", ""]
    if result["avisos"]:
        for a in result["avisos"]:
            lines.append("- Fila %d, %s: %s" % (a["fila"], a["campo"], a["aviso"]))
    else:
        lines.append("Ninguno.")
    lines.append("")
    return "\n".join(lines)
