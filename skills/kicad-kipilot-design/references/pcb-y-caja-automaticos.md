# PCB y caja automáticos (spec → esquema → PCB → caja)

Cadena probada con la interfaz RS232 aislada (46 huellas, 27 redes). Todo corre con el Python de KiCad (`pcbnew`, variable `KICAD_PYTHON` en Windows; KiCad 10 ya no lo trae), salvo la caja (CadQuery, variable `CAJA_PYTHON`). Freerouting necesita Java 17+ (variable `JAVA`).

## Pasos
1. **spec.py** (PARTS, FOOT, HEADERS, NOTES): fuente única. `kicad_sch_builder.py spec.py PlacaX.kicad_sch` → esquema. `netlist_check.py` → redes coherentes.
2. **Colocación automática (recomendada):** `reglas.json` (ver `ejemplo_rs232/reglas.json`): tamaño de placa, `bordes` (conectores que salen por un borde; DSUB y BarrelJack se orientan solos, otros con `rot_borde`), `fijos`, `barrera` (x, ancho, bloque de la spec de cada lado), `gnd` por lado, `route`, `hf_nets`. `make_pcb.py spec.py reglas.json salida/` coloca (recocido simulado: mínima longitud de conexiones, sin solapar courtyards, cada pieza del lado de sus redes, piezas puente sobre la barrera con cada pad de su lado), rutea y reintenta con otra semilla si el ruteo no cierra. Mostrar `vista_colocacion.png` al usuario antes de seguir.
   - Prueba RS232 sin posiciones manuales: 42 piezas sin choques, 0 pads sin conectar, 0 errores de cobre, 0 esquinas a 90°, sin vías.
   - Límites: no conoce la mecánica (alturas, disipación térmica, LEDs que tienen que verse por la tapa): fijar esas piezas con `fijos`.
3. **layout.json manual** (alternativa) (ver `ejemplo_rs232/layout.json`): contorno (`w,h,chamfer`), `pos` `[x,y,rot]` por referencia (todas las de la spec), `holes`, `texts`, `route` (ancho, separación, clase de potencia, vía), `keepouts` (franja sin cobre, p. ej. barrera de aislación) y `zones` (planos de masa).
4. `pcb/make_pcb.py spec.py layout.json salida/ --jar freerouting.jar` → `placa.kicad_pcb`: huellas con `path` al símbolo (no duplica al "Actualizar PCB desde esquemático"), ruteo Freerouting, planos, y **todas las esquinas/T a 90° convertidas en chaflán de 45°**. Redes con prefijo `/` como el esquema.
5. `board_to_enclosure_json.py placa.kicad_pcb placa.json` → datos mecánicos.
6. `gen_enclosure.py placa.json carpeta [config.json]` → `base`/`tapa` en STEP y STL + `caja_reporte.md`. Parámetros en `config.json` (pared, piso, holgura, poste_alto, tapa_esp, borde_max, led_d, sin_ventana…).

## Regla de cruces PWM / alta frecuencia (90° entre capas)
Si dos pistas de redes PWM o de alta frecuencia pasan una sobre la otra (en capas distintas), el cruce tiene que ser a **90°** para minimizar el acoplamiento. Es complementaria a la regla de esquinas: dentro de una misma pista nunca 90° (chaflán 45°); entre pistas que se cruzan en capas distintas, siempre 90°.
- Declarar en `layout.json`: `"hf_nets": ["PWM*", "CLK", ...]` y opcional `"hf_cross": {"modo": "ambas"|"alguna", "tol_grados": 2, "h": 0.6}`. `ambas` (por defecto) = solo cruces entre dos redes HF; `alguna` = cualquier cruce que involucre una red HF.
- `make_pcb.py` la aplica sola después del ruteo: desvío local en S (sin esquinas de 90°) que cruza en perpendicular a lo largo de 2·h mm; cada desvío se valida con el DRC y se deshace si empeora.
- Chequeo independiente: `python pcb/cross90.py placa.kicad_pcb layout.json` (sale 1 si hay cruces fuera de regla).
- El desvío puede recorrer varios tramos seguidos de la misma pista (chaflanes incluidos, sin pasar por pads ni vías), prueba distintos largos y anchos y hasta 12 alternativas, de la más suave a la menos, hasta que una pase el DRC.
- Prueba exigente (RS232, 5 redes de datos como HF en modo `alguna`, misma placa ruteada): antes 1–4 de 8 cruces corregidos; ahora 6 de 8, 0 errores de DRC, 0 esquinas a 90°, ~30 s.
- Límite: si el cruce está pegado a un pad (≈1 mm) no hay lugar físico para el desvío sin violar separaciones; queda listado como "sin resolver" para corregir a mano o separar esas piezas (`fijos`) y volver a rutear.

## Resultado de la prueba (RS232)
- PCB regenerada desde la spec: 0 pistas sin conectar, 0 esquinas a 90°, redes idénticas a la spec (27/27), DRC igual que la placa hecha a mano (solo avisos de serigrafía y de biblioteca).
- Caja: 116.5 × 80.5 × 25.6 mm, ventanas en J1, J2, JK1, JK2, 3 agujeros de LED, 4 postes M3. STEP válidos (1 sólido cada uno).

## Límites conocidos (decirlos al usuario)
- Colocación: la hace el usuario o Claude a mano en `layout.json`; no hay autocolocación. El ruteo es automático pero no reemplaza revisar.
- Alturas de componentes de la caja son **estimadas por tipo de huella** (tabla ALTURAS); cargar `altura_mm` real (datasheet/modelo 3D) antes de imprimir.
- Las ventanas son rectángulos al ancho de la caja de la huella + 1 mm; verificar el conector real. La tapa encastra por fricción (labio, tolerancia 0.25): ajustar a la impresora.
- Los 3D del PCB no se usan para la caja (solo cajas envolventes): el STEP de KiPilot sirve para verificar interferencias a mano.
- Fusion: el MCP de Fusion permite importar/ejecutar scripts, pero la caja aquí se genera fuera; Fusion solo recibe el STEP. Fusion no crea PCB.
- Sin DRC/ERC de KiCad 10 hasta que el usuario lo pida; `drc.py` de KiCad 7 es solo orientativo.
