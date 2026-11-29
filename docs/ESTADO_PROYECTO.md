# CheapWatch R2 — Estado del proyecto (22 nov 2026)

Punto de partida para la próxima sesión. Leer junto con `DESIGN_BRIEF.md` (requisitos, arquitectura, piezas) y `Gate 4/Continuar Gate 4.md` (historial de Gate 4).

## 1. Decisiones de esta sesión

- **U4/U5 se quedan como 74HC595PW (TSSOP-16, LCSC C5948).** Se cancela el cambio a 74HC595BQ (DHVQFN-16, C730243). Esquemático, PCB, `DESIGN_BRIEF.md` y BOM ya dicen C5948, así que no hay nada que revertir.
  - La sección "Pendiente de implementar en U4 y U5" de `Gate 4/Continuar Gate 4.md` queda **anulada**.
- La huella a medias `CW_C730243` se **borró** de `CheapWatch Footprints.PcbLib` y la biblioteca está guardada.
- `74HC_HCT595.pdf` (ficha de Nexperia) queda en la carpeta del proyecto como referencia.

## 2. Estado comprobado en vivo

| Comprobación | Resultado |
|---|---|
| Hojas / componentes / pines | 7 hojas, **198 componentes**, 494 pines |
| SCH vs PCB | 198 = 198, sincronizados |
| Variantes | CW-64-ERM (11 NF), CW-32-ERM (43 NF), CW-64-PZ (14 NF), CW-32-PZ (46 NF) |
| PCB | Ø38 mm, 2 capas, 174 pistas, 13 vías, 0 polígonos, **323 conexiones sin rutear** |
| ERC | **674** (4 suprimidas). La gran mayoría son *Off-grid object* (avisos de colocación en LED Matrix / LED Drivers). Error real visto: **red SINK7 con un solo pin (R58-1)** en LED Drivers. Hay además un *No ERC* flotante en (210,82, 157,73) mm en LED Drivers. En Gate 3 había 0 errores y 8 avisos, así que esto empeoró o se añadieron comprobaciones. |
| DRC | **718** infracciones, veredicto *fail* (reglas sin aprobar en la línea base) |

Desglose del DRC:

| Regla | Infracciones |
|---|---|
| Un-Routed Net | 337 |
| Silk to Solder Mask 0,15 | 174 |
| Clearance 0,09 | 51 |
| Short-Circuit | 39 |
| Minimum Solder Mask Sliver 0,1 | 30 |
| Silk to Silk 0,15 | 28 |
| Component Clearance 0,254 | 26 (casi todas contra AE1, más J2–Q15 en la cara inferior) |
| Board Clearance (JLC routed edge) | 14 (textos de Bottom Overlay en el borde) |
| Routing Via 0,3/0,6 | 13 (las vías son de 0,5/0,3) |
| Net Antennae | 4 (vías GND junto a AE1) |
| Hole Size NPTH ≥ 0,5 | 2 |

## 2b. Actualización: AE1 pasada a la huella de 1,6 mm (22 nov)

- La huella de 1,6 mm no se había aplicado porque el símbolo de biblioteca `CW_WCH_PCB_ANTENNA` (CheapWatch R2.SchLib) seguía enlazado a la de 0,8 mm, y Altium servía una compilación vieja desde memoria. Cambiar solo el esquemático no basta: hay que cambiar también el símbolo de la biblioteca, cerrar y reabrir el proyecto, y luego actualizar el PCB.
- Ahora AE1 usa **`ANT-F-1-2.4G-1.6mmFR4-WCH`** en la biblioteca, en el esquemático (MCU and RF) y en el PCB. Todo está guardado.
- En el PCB, el pad 1 (RF) queda donde estaba, en (29,10, 31,30) mm, con rotación 0. El pad 0 (GND) queda ahora a **+1,48 mm a la derecha**; en la de 0,8 mm estaba a −0,53 mm a la izquierda.
- **El radiador de 1,6 mm es mayor y se extiende hacia la izquierda:** su caja va aproximadamente hasta x ≈ 15,7 mm y pisa U1 (CH592F), Y1, U3, U5, C40, C41, R10 y los LEDs D65–D86. **Hay que replantear la colocación de AE1**: rotación/espejo, su posición y la ventana de keepout y recortes, que siguen dibujados para la antena de 0,8 mm.
- **DRC tras el cambio: 603** (antes 718). Cortos 39 → 2, holgura 51 → 10, Component Clearance 26 → 18 (casi todo contra AE1), silk-to-mask 174 → 145. Sin rutear, 337, sin cambios.

## 2c. Reorganización de la colocación (22 nov)

Objetivo: el MCU con su bypass y su cristal bien agrupados, y un pasillo libre para la pista RF del MCU a la antena.

- **U1 (CH592F):** girado a 270° y bajado a (14,75, 27,90) mm. Ahora el **pin 21 RF queda en el lado derecho, arriba (16,75, 29,10)**, mirando a la antena. Antes estaba en la fila superior, encerrado por el cristal y C4.
- **Bypass del MCU:** C2 (VDCID 2,2 µF) en (11,4, 29,1), C3 (VDCID 1 µF) en (11,4, 28,3) junto al pin 3, y C1 (3V3 100 nF) en (11,4, 27,5) junto al pin 5. C5 (3V3 2,2 µF) pasa a la cara inferior bajo C3, y L1 (VSW) a la inferior en (10,6, 23,6), junto al pin 4.
- **C4 (VINTA)** pasa a la **cara inferior**, en (17,9, 28,7), bajo el pin 20. En la superior bloqueaba la salida RF.
- **Y1:** en (18,5, 28,0), junto a XIN y XOUT (pines 19 y 18, lado derecho).
- **Pasillo RF**, de y ≈ 29,0 a 29,9 mm y de x 17 a 30: libre. La pista debe ir del pin 21 hacia la derecha por debajo de la franja GND de la antena (y < 29,8) y subir al feed en x = 29,7 por el hueco entre las franjas. U3 se movió a (23,1, 28,0) y C40 a (27,9, 28,0) para dejar libre el pasillo.
- **Displays de 7 segmentos (D65–D85):** bajados 1,4 mm. El primer dígito se desplazó además 0,8 mm a la derecha y los otros dos 0,5 mm, para dejar sitio a Y1. **LEDs de estado (D87–D91)** bajados a y = 17,68 mm.
- **Otros movimientos** para hacer sitio: U4 a (15,25, 21,25), U7 a (24,0, 13,9) y C41 junto a U4 en (12,2, 24,3). C21 (4,7 µF de U2) pasa junto a U2, en (16,4, 15,0). C13 y C14 (entrada y salida del LDO U8) quedan junto a U8, en (29,1, 14,4) y (33,9, 13,2). C42 en (29,5, 17,4), y R31 en (16,25, 16,5). C11 (5V_IN) y C12 (VBAT) pasan junto a la zona del cargador, en (21,0, 39,3) y (27,9, 39,3).
- **DRC: 629.** No queda ningún choque entre pads de componentes distintos; el único corto es el intencionado de la antena. Suben serigrafía (165) y *Component Clearance* (26): los textos de los designadores no se han recolocado.
- **Pendiente de agrupar** (fuera de su bloque del esquemático, sin tocar todavía):
  - Pull-ups I2C R20 y R21: deberían ir junto a U1 o los sensores.
  - R30 y R31 (puerta del ERM): junto a Q2, que está en la cara inferior.
  - R32 y R33 (piezo): junto a J3.
  - R10–R14 y Q1 (cargador y NTC): junto a U6, en la cara inferior.
  - R40–R44, Q4 y Q5 (medida de VBAT).
  - C20: sin dueño claro.
  - C40 y C41: no quedan pegados a U5 y U4.

## 2d. U4/U5/U7 → 74HC595BQ y MCU bajo la antena (22 nov)

- **Decisión del usuario: opción B.** U4, U5 y U7 pasan a 74HC595BQ,115 (DHVQFN-16, LCSC C730243). El símbolo `C5948_ERC` y las tres instancias de LED Drivers.SchDoc apuntan a `CW_C730243`, con valor 74HC595BQ. La numeración de pines es idéntica a la del PW.
- **Huella CW_C730243: VACÍA.** La copié de QFN16_3X3 y reajusté los pads por script, pero el motor de Altium no veía esos pads: al colocar el componente salía sin pads, y el ECO daba error. Los pads fantasma ya están borrados. **Hay que dibujar los 17 pads a mano en Altium** con estas cotas (mm, origen en el centro, pads rectangulares):
  - 1: (−1,6576, −0,25), 0,665 × 0,28 · 16: (−1,6576, +0,25), 0,665 × 0,28
  - 2–7: y = −1,1575; x = −1,25 / −0,75 / −0,25 / 0,25 / 0,75 / 1,25; 0,28 × 0,665
  - 8: (+1,6576, −0,25) · 9: (+1,6576, +0,25); 0,665 × 0,28
  - 10–15: y = +1,1575; x = 1,25 / 0,75 / 0,25 / −0,25 / −0,75 / −1,25; 0,28 × 0,665
  - Pad central "8" (GND): (0, 0), 2,0 × 1,0
- **En el PCB**, U4 (35,2, 24,2), U5 (35,2, 20,6) y U7 (24,0, 14,0) están colocados sin pads. Después de dibujar la huella hay que actualizarlos desde la biblioteca y lanzar el ECO.
- **MCU bajo la antena:** U1 en (27,85, 27,00) mm, rotación 270°. El pin 21 RF termina a ~3 mm del feed de AE1 (29,7, 31,33): una pista corta y directa, sin red de adaptación, como en la placa de WeAct CH592F (`HDK/WeAct-CH573F_CH582F_CH592F_CoreBoard_V10_SchDoc.pdf`: ANT directo a la antena y cristal de 32 MHz sin condensadores de carga). Junto al MCU: Y1 en (31,9, 27,0); C1/C2/C3 en x = 24,2; C4 en la cara inferior (30,8, 27,8); C5 y L1 debajo.
- **Dígitos** desplazados al hueco izquierdo (x de 10,25 a 23,25). R56 y R65 pasan junto a U4/U5, y R10 a (30,5, 24,0).
- DESIGN_BRIEF.md y las BOM **todavía** dicen C5948. Hay que cambiarlos cuando la huella funcione.

## 3. Discrepancias y problemas abiertos

1. **AE1:** resuelto el cambio a 1,6 mm (ver 2b). **Recolocada en (29,70, 31,30) mm, rotación 0** (0,6 mm a la derecha) para que su franja GND libere el pad 15 de U1. La ventana provisional (15,71, 29,97)–(33,50, 37,04) ya estaba dibujada para esta antena: recorte en la cara superior, y recorte más keepout en la inferior. Se mantiene sin cambios; la franja GND sobresale 0,35 mm por la derecha, cosa aceptable porque es masa. Ya no hay pads ajenos sobre el cobre de la antena. DRC: **604**, con cortos 2 → 1 y holgura 10 → 8.
   - Las 22 *Component Clearance* contra AE1 salen sobre todo de la caja de la huella WCH, que incluye su nota en chino de Mechanical13 hasta 5,2 mm por debajo. No es cobre real. Opción: quitar esa nota de la huella o excluir AE1 de esa regla.
   - AE1 se subió después 0,03 mm, a **(29,70, 31,33) mm**, para separar la franja GND del pad 14 de U1 (estaba a 0,073 mm). **DRC: 603.**
   - **Diagnóstico del corto y las holguras que quedan (1 + 7):**
     - **Corto AE1-1 (RF) ↔ relleno de la propia antena, más su holgura "Collision":** es intencionado. La antena es una F invertida en la que el brazo de alimentación (RF) y el de cortocircuito a GND (pad 0) se unen en el radiador. Opción propuesta: marcar AE1 como **Net Tie (No BOM)** en el símbolo y en el esquemático, para que el DRC permita la unión dentro del componente. Además, es una antena impresa en la placa: no se compra y no debe salir en la BOM.
     - **CP1-1 y D97-2 (cara inferior) dentro del keepout inferior de la ventana** (borde izquierdo en x = 15,71 mm): hay que mover esas piezas o recortar el keepout. Las herramientas no pueden editar regiones keepout; hay que hacerlo a mano en Altium.
     - **4 vías de U2 (SC7A20) a 0,075 mm de sus pads** (17,95/18,55 mm, filas de pads en 17,275/19,225 mm): no se arreglan moviendo las vías, porque entre ellas solo hay 0,1 mm. Hace falta otra vía más pequeña (p. ej. 0,45/0,2 mm, si JLC lo admite) o rehacer el fan-out. Además, la regla de vías pide 0,6/0,3.
   - Siguen pendientes: validar la RF (feed desde U1, retorno a GND, cobre ajeno), revisar el corto y las 8 holguras que quedan, y decidir si U1 e Y1 se apartan más del borde izquierdo de la ventana.
2. **Cortos (39) y holgura 0,09 (51):** revisar sobre todo los rellenos de AE1 con red RF y el brazo de cortocircuito a GND (punto 1 de "Siguiente sesión" en `Continuar Gate 4.md`).
3. **Componentes dentro de la ventana de la antena:** R1, R10, R12, R14, R21, R32, R33, R41, R42, R52, R53, R60, R63, R67, R68, C40 y D11–D13, D72, D73, D79, D80, D84, D86. La colocación cerca de AE1 sigue sin resolver.
4. **Serigrafía:** 174 + 28 + 14 infracciones. La tarea pendiente era bajar los textos a 0,80 mm / 0,15 mm (ver `Continuar Gate 4.md`). El brief dice 1,00 mm; hay que decidir cuál vale.
5. **Reglas de vía:** la regla pide 0,6/0,3 y las vías son 0,5/0,3. O se cambia la regla o se cambian las vías.
6. **ERC:** arreglar SINK7 / R58 y el No ERC flotante. Decidir si los avisos off-grid se ignoran o se arreglan.

## 4. Posibles restos para limpiar (no borrado; confirmar antes)

- En `CheapWatch Footprints.PcbLib`: `PCBComponent_1` (sin nombre), `C383840_CANDIDATE`, y `C383840`, que parece duplicar a `CW_C383840`. Comprobar antes cuál usa Y1.
- En la carpeta: `Copy of CheapWatch R2.PcbLib`, `CheapWatch R2.PcbLib` (anterior), `debug.log`, `__pycache__/`, los scripts `build_*.py` / `make_diagram_xls.py` y `History/` (copias de seguridad automáticas de Altium).

## 5. Herramientas: problemas conocidos

- **eda-agent 0.8.2:** `lib_add_footprint_pads` **cuelga Altium** (Access violation en ScriptingSystem.DLL, lectura de la dirección 0) justo después de crear cada pad. Se reprodujo 4 veces, también tras reiniciar. **No usar para crear huellas.** Probable causa en `Library.pas` (`Lib_AddFootprintPads`, registro doble del pad hacia la placa de la biblioteca, líneas 2877-2890); sin confirmar. Las huellas nuevas hay que dibujarlas a mano en Altium o importarlas.
- Tras un cuelgue: cerrar el diálogo de error y relanzar **StartMCPServer**. Si luego Altium dice "A command is currently active…" al guardar, pulsar *No* y ejecutar `app_exit_active_command` antes de guardar.
- `EDA_AGENT_UI_AUTOMATION=0`: el agente no puede pulsar diálogos ni reiniciar el script; los tiene que cerrar el usuario.
- Las huellas que no se guardan se pierden al reiniciar Altium. **Guardar la biblioteca justo después de crear algo.**
- El bridge no descarga fichas de nexperia.com (error 403); hay que bajarlas a mano a la carpeta del proyecto.

## 6. Siguiente paso propuesto (Gate 4)

1. Confirmar la variante de AE1 (0,8 frente a 1,6 mm) y resolver los cortos y la holgura alrededor de la antena.
2. Despejar la ventana de la antena (mover los componentes de la sección 3.3).
3. Arreglar el ERC (SINK7 / R58, el No ERC flotante).
4. Serigrafía (altura de texto, borde, máscaras).
5. Ajustar la regla de vías, rutear, rellenar GND y repetir el DRC hasta cero. Gate 4 sigue abierto.
