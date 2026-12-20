# Equipo de ingeniería (KiCad + Fusion)

Plugin de Claude con un equipo de agentes que lleva un producto electrónico de la idea al prototipo: te entrevista, diseña el esquema y la placa en KiCad, genera la caja y la muestra en Fusion, revisa todo y arma la lista de compra y el plan de pruebas.

## Qué hace
| Pieza | Función |
|---|---|
| `/nuevo-producto` | Entrevista por bloques y escribe `brief.md` (requisitos, supuestos, decisiones). |
| Agente **director** | Lleva la entrevista y reparte el trabajo; confirma antes de cada etapa. |
| Agente **electrónico** | Arquitectura, lista de materiales, esquema y PCB (skill `kicad-kipilot-design`). |
| Agente **mecánico** | Caja y soportes paramétricos (STEP/STL) y los lleva a Fusion. |
| Agente **revisor** | Revisión independiente con scripts: redes, esquinas, cruces, interferencias. |
| Agente **prototipado** | BOM de compra, plan de pruebas e instrucciones de impresión. |

Reglas de diseño incluidas: pistas **sin esquinas de 90°** (chaflán 45°), **cruces entre capas de redes PWM/alta frecuencia a 90°**, colocación automática de piezas respetando barreras de aislación, ruteo con Freerouting.

## Requisitos
- Windows 10/11 (los scripts también corren en Linux/Mac, el instalador es para Windows).
- **KiCad 9 u 8** (los scripts usan el módulo `pcbnew` de Python, que las versiones de desarrollo de KiCad 10/11 ya no traen; convive con la versión que uses para diseñar).
- **Autodesk Fusion** (opcional, para ver y editar la caja).
- **Claude Code** para los agentes y el comando `/nuevo-producto`. En la app de Claude se puede usar solo la skill de KiCad (ver abajo).
- Java 17+, Freerouting y CadQuery: los instala el instalador.

## Cómo se usa
En Claude Code: `/nuevo-producto` (o contale tu idea). El director te entrevista de a pocas preguntas hasta que esté todo claro, te muestra el resumen y arranca recién cuando decís que sí. Después avanza por etapas y te pide aprobación en cada punto clave: lista de materiales, colocación de piezas y caja en Fusion.

## Instalar (Windows)
1. Cloná o descargá este repositorio.
2. En PowerShell, dentro de la carpeta: `powershell -ExecutionPolicy Bypass -File .\instalar.ps1`
3. Reiniciá la app de Claude y, en Fusion, ejecutá los complementos `FusionWatcher` y `Fusion360MCP` (Utilidades → Scripts y complementos → Complementos).

Solo Claude Code: `/plugin marketplace add LMPCdia/ElectronicsAndMechanicalSystem` y `/plugin install equipo-ingenieria@lmpc-ingenieria`.
Solo la skill en la app de Claude: subir `dist/kicad-kipilot-design.zip` como skill (Configuración → Capacidades → Skills).

## Contenido
- `agents/`, `commands/`, `skills/`: el plugin.
- `fusion-watcher/`: complemento de Fusion que importa solo los STEP que deja el equipo en `Documentos\FusionWatcher`.
- `fusion-mcp/`: complemento del MCP de Fusion ([faust-machines/fusion360-mcp-server](https://github.com/faust-machines/fusion360-mcp-server), MIT) con un parche de seguridad propio; ver su README.
- `tests/run_tests.py`: pruebas (con el Python de KiCad; `--rapido` saltea el ruteo completo).

## Estado (v0.3)
Probado de punta a punta en Windows con KiCad 9 y una interfaz RS232 aislada: esquema, colocación y ruteo automáticos (todos los tests pasan) y caja en Fusion. Las alturas de componentes de la caja son estimadas; revisá siempre el diseño antes de fabricar. Es una herramienta de diseño: no reemplaza la revisión de un ingeniero.

## Licencia
GPL v3 (ver `LICENSE`). Podés usarlo, modificarlo y compartirlo; si distribuís una versión modificada, tiene que ser con la misma licencia y con el código disponible. `fusion-mcp/` mantiene su licencia MIT original.

© 2026 Lautaro Morel Penco
