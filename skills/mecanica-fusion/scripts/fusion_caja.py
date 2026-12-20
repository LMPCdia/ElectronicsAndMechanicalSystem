"""Construye la caja (base + tapa) con operaciones nativas de Fusion, a partir del plan de caja_plan.py.
Queda todo en la linea de tiempo (bocetos, extrusiones, cortes, redondeos) y se puede editar a mano.
Uso desde el MCP de Fusion (execute_code): ejecutar caja_plan.py + este archivo y luego
    construir(json.loads(DATOS), {"pared": 2.4, ...}, nuevo_documento=True)
Unidades: la API de Fusion trabaja en cm; el plan viene en mm. Y de KiCad (hacia abajo) se invierte."""
import adsk.core, adsk.fusion

MM = 0.1


def _p(x, y, z=0.0):
    return adsk.core.Point3D.create(x * MM, -y * MM, z * MM)


def _plano(comp, z):
    if abs(z) < 1e-9: return comp.xYConstructionPlane
    pi = comp.constructionPlanes.createInput()
    pi.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(z * MM))
    return comp.constructionPlanes.add(pi)


def _boceto(comp, z, nombre):
    sk = comp.sketches.add(_plano(comp, z)); sk.name = nombre; return sk


def _rect(sk, r):
    sk.sketchCurves.sketchLines.addTwoPointRectangle(_p(r[0], r[1]), _p(r[2], r[3]))


def _extruir(comp, sk, alto, op, nombre, perfiles=None):
    col = adsk.core.ObjectCollection.create()
    for pr in (perfiles if perfiles is not None else sk.profiles): col.add(pr)
    inp = comp.features.extrudeFeatures.createInput(col, op)
    inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal(alto * MM))
    f = comp.features.extrudeFeatures.add(inp); f.name = nombre; return f


def _redondear_verticales(comp, cuerpo, r, alto_min):
    col = adsk.core.ObjectCollection.create()
    bb = cuerpo.boundingBox
    for e in cuerpo.edges:
        a, b = e.startVertex.geometry, e.endVertex.geometry
        vertical = abs(a.x - b.x) < 1e-6 and abs(a.y - b.y) < 1e-6 and abs(a.z - b.z) >= alto_min * MM - 1e-6
        en_esquina = min(abs(a.x - bb.minPoint.x), abs(a.x - bb.maxPoint.x)) < 1e-6 and min(abs(a.y - bb.minPoint.y), abs(a.y - bb.maxPoint.y)) < 1e-6
        if vertical and en_esquina: col.add(e)
    if col.count == 0: return None
    fi = comp.features.filletFeatures.createInput()
    fi.addConstantRadiusEdgeSet(col, adsk.core.ValueInput.createByReal(r * MM), True)
    f = comp.features.filletFeatures.add(fi); f.name = "Esquinas redondeadas"; return f


def construir(data, cfg=None, nuevo_documento=True, nombre="Caja"):
    app = adsk.core.Application.get()
    pl = planificar(data, cfg); c = pl["cfg"]
    if nuevo_documento:
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = design.rootComponent
    for k in ("pared", "piso", "holgura", "tapa_esp", "poste_alto"):           # medidas a la vista en Parametros
        try: design.userParameters.add("caja_" + k, adsk.core.ValueInput.createByString("%g mm" % c[k]), "mm", "caja: " + k)
        except Exception: pass
    NEW, JOIN, CUT = (adsk.fusion.FeatureOperations.NewBodyFeatureOperation, adsk.fusion.FeatureOperations.JoinFeatureOperation,
                      adsk.fusion.FeatureOperations.CutFeatureOperation)
    ext, cav, ztop, piso = pl["ext"], pl["cav"], pl["ztop"], pl["piso"]

    # ---- base
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); base = occ.component; base.name = nombre + " - base"
    sk = _boceto(base, 0, "Contorno exterior"); _rect(sk, ext)
    f = _extruir(base, sk, ztop, NEW, "Bloque"); cuerpo = f.bodies.item(0); cuerpo.name = "Base"
    try: _redondear_verticales(base, cuerpo, c["esquina_r"], ztop * 0.9)
    except Exception: pass
    sk = _boceto(base, piso, "Cavidad"); _rect(sk, cav)
    _extruir(base, sk, ztop - piso + 1, CUT, "Vaciado")
    if pl["postes"]:
        sk = _boceto(base, piso, "Postes")
        for (x, y) in pl["postes"]: sk.sketchCurves.sketchCircles.addByCenterRadius(_p(x, y), c["poste_d"] / 2 * MM)
        _extruir(base, sk, c["poste_alto"], JOIN, "Postes M3")
        sk = _boceto(base, piso + 0.5, "Taladros postes")
        for (x, y) in pl["postes"]: sk.sketchCurves.sketchCircles.addByCenterRadius(_p(x, y), c["poste_taladro"] / 2 * MM)
        _extruir(base, sk, c["poste_alto"], CUT, "Taladros M3")
    for v in pl["ventanas"]:
        sk = _boceto(base, v["z"][0], "Ventana " + v["ref"]); _rect(sk, v["rect"])
        _extruir(base, sk, v["z"][1] - v["z"][0], CUT, "Ventana " + v["ref"])

    # ---- tapa (se arma encima de la base, separada 15 mm para verla; en la impresion va boca arriba)
    sep = 15.0; z0 = ztop + sep
    occ2 = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); tapa = occ2.component; tapa.name = nombre + " - tapa"
    sk = _boceto(tapa, z0, "Placa tapa"); _rect(sk, ext)
    f = _extruir(tapa, sk, c["tapa_esp"], NEW, "Placa"); ct = f.bodies.item(0); ct.name = "Tapa"
    try: _redondear_verticales(tapa, ct, c["esquina_r"], c["tapa_esp"] * 0.9)
    except Exception: pass
    sk = _boceto(tapa, z0 - c["labio"], "Labio"); _rect(sk, pl["labio_ext"])
    _extruir(tapa, sk, c["labio"], JOIN, "Labio")
    sk = _boceto(tapa, z0 - c["labio"] - 0.1, "Interior labio"); _rect(sk, pl["labio_int"])
    _extruir(tapa, sk, c["labio"] + 0.1, CUT, "Interior labio")
    if pl["leds"]:
        sk = _boceto(tapa, z0 - 0.1, "LEDs")
        for _, (x, y) in pl["leds"]: sk.sketchCurves.sketchCircles.addByCenterRadius(_p(x, y), c["led_d"] / 2 * MM)
        _extruir(tapa, sk, c["tapa_esp"] + 0.2, CUT, "Agujeros LED")
    app.activeViewport.fit()
    return {"base_cuerpos": base.bRepBodies.count, "tapa_cuerpos": tapa.bRepBodies.count,
            "ventanas": [v["ref"] for v in pl["ventanas"]], "leds": [r for r, _ in pl["leds"]],
            "exterior_mm": [round(ext[2] - ext[0], 1), round(ext[3] - ext[1], 1), round(ztop + c["tapa_esp"], 1)],
            "timeline": design.timeline.count, "reporte": reporte(pl)}
