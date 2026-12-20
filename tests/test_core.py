import json
import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from catalogo_limpio.cli import main as cli_main
from catalogo_limpio.core import (clean_catalog, parse_price,
                                  render_clean_csv, render_markdown)


class TestPrecioEuropeo(unittest.TestCase):
    def test_formatos_europeos(self):
        self.assertEqual(parse_price("12,5"), Decimal("12.50"))
        self.assertEqual(parse_price("1.234,56"), Decimal("1234.56"))
        self.assertEqual(parse_price("€ 9,99"), Decimal("9.99"))
        self.assertEqual(parse_price("9,99 €"), Decimal("9.99"))
        self.assertEqual(parse_price("1.234"), Decimal("1234.00"))

    def test_formatos_anglosajones_e_invalidos(self):
        self.assertEqual(parse_price("12.50"), Decimal("12.50"))
        self.assertEqual(parse_price("1,234.56"), Decimal("1234.56"))
        self.assertIsNone(parse_price(""))
        self.assertIsNone(parse_price("gratis"))
        self.assertIsNone(parse_price("-5,00"))
        self.assertIsNone(parse_price("12,34,56,78x"))


class TestLimpieza(unittest.TestCase):
    def test_separador_punto_y_coma(self):
        r = clean_catalog("sku;nombre;precio;stock\nA1;Mate;12,5;10\n")
        self.assertEqual(r["resumen"]["separador"], ";")
        self.assertEqual(r["limpias"][0]["precio"], "12.50")

    def test_alias_columnas_es_en_it(self):
        es = clean_catalog("Código,Producto,Precio,Existencias\nA1,Mate,10,3\n")
        self.assertEqual(es["limpias"][0]["sku"], "A1")
        en = clean_catalog("code,name,price,quantity\nA1,Mate,10,3\n")
        self.assertEqual(en["limpias"][0]["nombre"], "Mate")
        it = clean_catalog("codice;nome;prezzo;giacenza\nA1;Mate;10,00;3\n")
        self.assertEqual(it["limpias"][0]["stock"], "3")

    def test_duplicado_sku_conserva_el_primero(self):
        r = clean_catalog("sku,nombre,precio,stock\n"
                          "A1,Mate,10,3\n"
                          "a1,Mate repetido,99,1\n")
        self.assertEqual(len(r["limpias"]), 1)
        self.assertEqual(r["limpias"][0]["precio"], "10.00")
        self.assertEqual(len(r["excluidas"]), 1)
        self.assertIn("duplicado", r["excluidas"][0]["motivo"])
        self.assertEqual(r["excluidas"][0]["fila"], 3)

    def test_precio_invalido_y_ausente_excluidos_no_inventados(self):
        r = clean_catalog("sku;nombre;precio;stock\n"
                          "A1;Mate;gratis;3\n"
                          "A2;Bombilla;;5\n"
                          "A3;Yerba;4,20;7\n")
        self.assertEqual([f["sku"] for f in r["limpias"]], ["A3"])
        self.assertEqual(len(r["excluidas"]), 2)
        self.assertIn("inválido", r["excluidas"][0]["motivo"])
        self.assertIn("sin precio", r["excluidas"][1]["motivo"])

    def test_informe_antes_despues_y_espacios(self):
        r = clean_catalog("sku;nombre;precio;stock\n"
                          " A1 ;  Mate   grande ; € 12,5 ; 010 \n")
        self.assertEqual(r["limpias"][0],
                         {"sku": "A1", "nombre": "Mate grande",
                          "precio": "12.50", "stock": "10"})
        precio = [c for c in r["correcciones"] if c["campo"] == "precio"][0]
        self.assertEqual((precio["fila"], precio["antes"], precio["despues"]),
                         (2, " € 12,5 ", "12.50"))
        md = render_markdown(r)
        self.assertIn("antes", md.lower())
        self.assertIn("12.50", md)

    def test_stock_negativo_y_nombre_vacio_reportados(self):
        r = clean_catalog("sku,nombre,precio,stock\nA1,,10,-3\n")
        self.assertEqual(len(r["limpias"]), 1)  # se reporta, no se excluye
        self.assertEqual(r["limpias"][0]["stock"], "-3")  # tal cual, sin inventar
        avisos = " ".join(a["aviso"] for a in r["avisos"])
        self.assertIn("negativo", avisos)
        self.assertIn("nombre vacío", avisos)

    def test_csv_limpio_y_json(self):
        r = clean_catalog("sku;nombre;precio;stock\nA1;Mate;12,5;10\n")
        self.assertEqual(render_clean_csv(r),
                         "sku,nombre,precio,stock\nA1,Mate,12.50,10\n")
        datos = json.loads(json.dumps(r, ensure_ascii=False))
        self.assertEqual(datos["resumen"]["filas_limpias"], 1)

    def test_cli_codigo_salida_1_si_hay_excluidas(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            entrada = Path(d) / "sucio.csv"
            salida = Path(d) / "limpio.csv"
            informe = Path(d) / "informe.json"
            entrada.write_text("sku;nombre;precio;stock\n"
                               "A1;Mate;12,5;10\nA1;Otro;9,99;1\n",
                               encoding="utf-8")
            codigo = cli_main([str(entrada), "--salida", str(salida),
                               "--informe", str(informe), "--json"])
            self.assertEqual(codigo, 1)
            self.assertIn("A1,Mate,12.50,10",
                          salida.read_text(encoding="utf-8"))
            self.assertEqual(json.loads(informe.read_text(encoding="utf-8"))
                             ["resumen"]["filas_excluidas"], 1)

    def test_sin_columna_precio_es_error(self):
        with self.assertRaises(ValueError):
            clean_catalog("sku,nombre\nA1,Mate\n")


if __name__ == "__main__":
    unittest.main()
