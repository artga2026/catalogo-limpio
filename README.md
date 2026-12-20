# CatálogoLimpio — CSV de productos listo para vender

[Español](#español) · [English](#english) · [Italiano](#italiano)

## Español

Entra un CSV de productos desordenado, sale un CSV limpio listo para tu
tienda **más un informe de correcciones**. Regla de oro: **ninguna
corrección inventa datos** — todo cambio queda en el informe con fila y
antes/después, y lo que no se puede arreglar sin inventar se excluye y se
lista para que lo revises a mano. Local, sin nube ni claves, Python stdlib
cero dependencias.

Qué hace:

- Detecta columnas `sku / nombre / precio / stock` por alias ES/EN/IT
  (`código, producto, precio, existencias` · `code, name, price, quantity` ·
  `codice, nome, prezzo, giacenza`, entre otros) y el separador `,` o `;`
  automáticamente.
- Recorta espacios (también los internos repetidos del nombre).
- Normaliza precios europeos y anglosajones: `12,5` → `12.50`,
  `1.234,56` → `1234.56`, `€ 9,99` → `9.99`, `1,234.56` → `1234.56`.
- Duplicados por SKU: conserva el primero, reporta los demás. Nunca inventa.
- Filas sin precio o con precio inválido: excluidas del limpio, listadas en
  el informe. Nombres vacíos y stock negativo: reportados, quedan tal cual.

### Uso

```bash
pip install .            # o sin instalar: PYTHONPATH=src python3 -m catalogo_limpio ...
catalogo-limpio catalogo_sucio.csv --salida limpio.csv
catalogo-limpio catalogo_sucio.csv --salida limpio.csv --informe informe.md
catalogo-limpio catalogo_sucio.csv --salida limpio.csv --json   # informe JSON
```

Sin `--salida`, el CSV limpio va a stdout y el informe a stderr.
Código de salida: `0` todo limpio · `1` hubo filas excluidas para revisar ·
`2` error (archivo ilegible o sin columna de precio).

### Ejemplo

Entrada (`examples/catalogo_sucio.csv`):

```csv
Código;Producto;Precio;Existencias
 A001 ; Mate de calabaza ; € 12,5 ; 10
A002;Bombilla de acero;9,99;25
A003;Yerba mate 1kg;1.234,56;3
A001;Mate repetido;15,00;2
A004;Termo 1L;gratis;8
A005;;4,20;-2
A006;Azúcar 1kg;;40
```

```bash
PYTHONPATH=src python3 -m catalogo_limpio examples/catalogo_sucio.csv --salida limpio.csv
# código de salida 1: hay filas excluidas
```

CSV limpio:

```csv
sku,nombre,precio,stock
A001,Mate de calabaza,12.50,10
A002,Bombilla de acero,9.99,25
A003,Yerba mate 1kg,1234.56,3
A005,,4.20,-2
```

Informe (extracto): 7 filas de entrada, 4 limpias, 3 excluidas — el
duplicado `A001`, el precio inválido `gratis` y la fila sin precio —, cada
corrección con fila y antes/después, y avisos por nombre vacío y stock
negativo en la fila 7.

### Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## English

A messy product CSV goes in; a clean, store-ready CSV **plus a corrections
report** comes out. Golden rule: **no correction invents data** — every
change is in the report with row and before/after, and anything that can't
be fixed without inventing is excluded and listed for manual review.
Local, no cloud, no keys, Python stdlib, zero dependencies.

- Detects `sku / name / price / stock` columns by ES/EN/IT aliases and the
  `,` or `;` separator automatically.
- Trims whitespace; normalizes European and US prices (`12,5` → `12.50`,
  `1.234,56` → `1234.56`, `€ 9,99` → `9.99`).
- Duplicate SKUs: first one wins, the rest are reported. Rows with a
  missing or invalid price are excluded and listed; empty names and
  negative stock are reported and left as-is.

```bash
pip install .
catalogo-limpio messy.csv --salida clean.csv            # report to stdout
catalogo-limpio messy.csv --salida clean.csv --json     # JSON report
```

Exit codes: `0` all clean · `1` rows were excluded · `2` error.
See the Spanish example above — same input, same output.

## Italiano

Entra un CSV di prodotti disordinato, esce un CSV pulito pronto per il
negozio **più un rapporto di correzioni**. Regola d'oro: **nessuna
correzione inventa dati** — ogni cambiamento è nel rapporto con riga e
prima/dopo, e ciò che non si può sistemare senza inventare viene escluso ed
elencato per la revisione manuale. Locale, senza cloud né chiavi, Python
stdlib, zero dipendenze.

- Rileva le colonne `sku / nome / prezzo / giacenza` tramite alias ES/EN/IT
  e il separatore `,` o `;` automaticamente.
- Taglia gli spazi; normalizza i prezzi europei e anglosassoni (`12,5` →
  `12.50`, `1.234,56` → `1234.56`, `€ 9,99` → `9.99`).
- SKU duplicati: resta il primo, gli altri vengono segnalati. Righe senza
  prezzo o con prezzo non valido: escluse ed elencate; nomi vuoti e
  giacenza negativa: segnalati e lasciati così come sono.

```bash
pip install .
catalogo-limpio catalogo.csv --salida pulito.csv        # rapporto su stdout
catalogo-limpio catalogo.csv --salida pulito.csv --json # rapporto JSON
```

Codici di uscita: `0` tutto pulito · `1` righe escluse da rivedere ·
`2` errore. Vedi l'esempio in spagnolo qui sopra: stesso input, stesso output.

## Licencia / License / Licenza

MIT © 2026 Gaston. Ver `LICENSE`.
