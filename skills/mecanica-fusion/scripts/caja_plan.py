"""Plan geometrico de la caja (Python puro, sin CAD): de los datos de la placa (board_to_enclosure_json.py) saca
medidas, postes, ventanas de conectores y agujeros de LED en mm. Lo usan fusion_caja.py (Fusion) y gen_enclosure.py.
Coordenadas: origen en la esquina sup-izq del contorno de la placa, X a la derecha, Y hacia abajo (como KiCad)."""

CFG = {"pared": 2.4, "piso": 2.0, "holgura": 0.8, "poste_alto": 4.0, "poste_d": 6.0, "poste_taladro": 2.6,
       "margen_sup": 3.0, "tapa_esp": 2.0, "labio": 1.6, "labio_esp": 1.6, "tol_labio": 0.25, "borde_max": 6.0,
       "ventana_margen": 1.0, "led_d": 3.6, "sin_ventana": [], "esquina_r": 2.0}
# altura estimada sobre la cara superior del PCB (mm), por fragmento del nombre de huella
ALTURAS = [("DSUB", 13.0), ("BarrelJack", 11.0), ("LED_D3", 9.0), ("LED_D5", 9.5), ("DIP", 5.0), ("SOIC", 2.0),
           ("C_Disc", 5.0), ("CP_Radial", 11.0), ("Fuse", 4.0), ("D_DO-15", 5.0), ("PinHeader", 9.0),
           ("R_Axial", 2.5), ("TestPoint", 0.5), ("MountingHole", 0.0), ("MF-RG", 4.0)]


def altura(h):
    if h.get("altura_mm") is not None: return h["altura_mm"], "dato"
    for k, v in ALTURAS:
        if k in h["huella"]: return v, "estimada"
    return 6.0, "supuesta"


def planificar(data, cfg=None):
    c = dict(CFG); c.update(cfg or {})
    W, H = data["contorno"]["ancho"], data["contorno"]["alto"]; t = data["espesor_pcb"]; hs = data["huellas"]
    for h in hs: h["_h"], h["_how"] = altura(h)
    hmax = max([h["_h"] for h in hs] + [0])
    ih = c["poste_alto"] + t + hmax + c["margen_sup"]                 # altura interior (piso a borde de pared)
    g, p = c["holgura"], c["pared"]
    cav = (-g, -g, W + g, H + g)                                       # cavidad interior
    ext = (-g - p, -g - p, W + g + p, H + g + p)                       # contorno exterior
    zpcb_inf = c["piso"] + c["poste_alto"]; zpcb_sup = zpcb_inf + t; ztop = c["piso"] + ih
    postes = [tuple(m["centro"]) for m in data["agujeros_montaje"]]
    ventanas = []
    for h in hs:
        if not h["ref"].startswith("J") or h["ref"] in c["sin_ventana"]: continue
        lado, dist = min(h["dist_borde"].items(), key=lambda kv: kv[1])
        if dist > c["borde_max"]: continue
        b, m = h["caja"], c["ventana_margen"]
        z0 = zpcb_sup - 0.5; z1 = min(zpcb_sup + h["_h"] + 1.0, ztop - 0.01)
        if lado in ("izq", "der"):
            y0, y1 = b["y"] - m, b["y"] + b["alto"] + m
            x0, x1 = (ext[0] - 1, cav[0] + 0.01) if lado == "izq" else (cav[2] - 0.01, ext[2] + 1)
        else:
            x0, x1 = b["x"] - m, b["x"] + b["ancho"] + m
            y0, y1 = (ext[1] - 1, cav[1] + 0.01) if lado == "arriba" else (cav[3] - 0.01, ext[3] + 1)
        ventanas.append({"ref": h["ref"], "lado": lado, "rect": (x0, y0, x1, y1), "z": (z0, z1)})
    leds = [(h["ref"], tuple(h["centro"])) for h in hs if "LED" in h["huella"]]
    tl = c["tol_labio"]
    labio_ext = (cav[0] + tl, cav[1] + tl, cav[2] - tl, cav[3] - tl)
    labio_int = tuple(v + s * c["labio_esp"] for v, s in zip(labio_ext, (1, 1, -1, -1)))
    return {"cfg": c, "W": W, "H": H, "ext": ext, "cav": cav, "ztop": ztop, "piso": c["piso"], "zpcb_inf": zpcb_inf,
            "postes": postes, "ventanas": ventanas, "leds": leds, "labio_ext": labio_ext, "labio_int": labio_int,
            "hmax": hmax, "estimadas": [(h["ref"], h["huella"], h["_h"], h["_how"]) for h in hs if h["_how"] != "dato" and h["_h"] > 2.6]}


def reporte(pl):
    e, c = pl["ext"], pl["cfg"]
    L = ["# Caja", "Exterior %.1f x %.1f x %.1f mm (base %.1f + tapa %.1f)" % (e[2] - e[0], e[3] - e[1], pl["ztop"] + c["tapa_esp"], pl["ztop"], c["tapa_esp"]),
         "Componente mas alto: %.1f mm" % pl["hmax"], "", "## Ventanas"] + \
        ["- %s: pared %s, %.1f x %.1f mm" % (v["ref"], v["lado"], max(v["rect"][2] - v["rect"][0], v["rect"][3] - v["rect"][1]) if v["lado"] in () else
                                            (v["rect"][3] - v["rect"][1] if v["lado"] in ("izq", "der") else v["rect"][2] - v["rect"][0]), v["z"][1] - v["z"][0]) for v in pl["ventanas"]] + \
        ["", "## LEDs en la tapa: " + (", ".join(r for r, _ in pl["leds"]) or "ninguno"), "", "## Alturas estimadas (REVISAR)"] + \
        ["- %s (%s): %.1f mm [%s]" % x for x in pl["estimadas"]]
    return "\n".join(L)
