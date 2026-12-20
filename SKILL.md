# CatálogoLimpio — skill para agentes

Usá esta skill cuando haya que dejar un CSV de productos listo para vender
(tienda, marketplace, catálogo de cliente) sin inventar datos.

## Cuándo
- El usuario pasa un catálogo CSV desordenado: precios europeos mezclados,
  duplicados, espacios, filas sin precio.
- Vas a importar productos a una tienda y querés validar antes.

## Cómo
1. Guardá el CSV original tal cual; nunca lo sobrescribas.
2. Ejecutá:
   `PYTHONPATH=src python3 -m catalogo_limpio entrada.csv --salida limpio.csv --informe informe.md`
   (o `catalogo-limpio ...` si está instalado; `--json` para informe JSON).
3. Código de salida 1 = hay filas excluidas: mostrá el informe y pedí
   decisión humana sobre duplicados y precios inválidos/ausentes.
4. Nunca completes a mano un precio, nombre o stock que el informe marcó:
   eso es inventar datos. Lo que falta lo aporta el dueño del catálogo.

Sin nube, sin claves, sin enviar datos fuera de la máquina.
