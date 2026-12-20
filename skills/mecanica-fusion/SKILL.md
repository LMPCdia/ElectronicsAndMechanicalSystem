---
name: mecanica-fusion
description: Diseña caja, soportes y montaje de una placa KiCad y los lleva a Fusion (watcher de carpeta o MCP); usar tras tener el PCB o su JSON mecánico.
---
# Mecánica y Fusion

Flujo: `board_to_enclosure_json.py` → `placa.json` → **caja construida en Fusion** con operaciones nativas (`scripts/fusion_caja.py` + `scripts/caja_plan.py`, por el MCP de Fusion). Queda todo en la línea de tiempo (bocetos, extrusiones, cortes, redondeos) y el usuario lo edita a mano. CadQuery (`gen_enclosure.py`) es solo la alternativa sin Fusion.

Cómo ejecutarlo con el MCP (`execute_code`): mandar en una sola llamada el texto de `caja_plan.py` + `fusion_caja.py` + `DATOS = '<json de la placa, solo contorno/espesor_pcb/agujeros_montaje/huellas>'` + `construir(json.loads(DATOS), cfg, nuevo_documento=True, nombre="Caja X")`. Devuelve componentes, ventanas, LEDs, medidas y el reporte de alturas estimadas. Verificar después con `render_view` (vista iso) y `get_scene_info`.

1. Pedir al usuario: alturas reales de conectores/componentes altos, método de fijación (tornillos M3, encastre), conectores que deben salir, material e impresora (tolerancias).
2. Cargar `altura_mm` reales (datasheet) en el JSON; las alturas por defecto son **estimadas**.
3. Generar la caja: `"%CAJA_PYTHON%" gen_enclosure.py placa.json salida/ config.json` (en Linux/Mac, un Python con `cadquery`). Leer `caja_reporte.md`.
4. **Ver en Fusion:** copiar los STEP a la carpeta que vigila el add-in `FusionWatcher` (ver `fusion-watcher/README.md` del plugin); cada STEP nuevo se importa solo como componente. Con el MCP de Fusion (cuando esté instalado y revisado) se pueden crear/ajustar operaciones en vivo; una operación por llamada.
5. Si el usuario pide un cambio (ventana más grande, otro poste), cambiar `config.json`/JSON, regenerar y re-copiar; no editar los STEP a mano.
6. Verificar: interferencia placa/caja contra el STEP de KiPilot, ventanas alineadas con los conectores, espesor mínimo imprimible (≥1,2 mm en FDM).
Límites: las cajas son rectangulares con ventanas; formas orgánicas se hacen a mano en Fusion.
