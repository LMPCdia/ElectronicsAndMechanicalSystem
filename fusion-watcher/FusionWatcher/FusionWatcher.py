"""Add-in de Fusion: vigila una carpeta y, cuando aparece o cambia un .step/.stp, lo importa como componente nuevo.
Solo lee archivos de esa carpeta (no abre puertos, no ejecuta codigo recibido). Carpeta por defecto:
~/Documents/FusionWatcher; cambiar con la variable de entorno FUSION_WATCH_DIR o editando WATCH_DIR."""
import adsk.core, adsk.fusion, traceback, threading, os, time

WATCH_DIR = os.environ.get("FUSION_WATCH_DIR", os.path.join(os.path.expanduser("~"), "Documents", "FusionWatcher"))
EVENT_ID = "FusionWatcherImport"
POLL_S = 2.0
EXTS = (".step", ".stp")
_app = adsk.core.Application.get()
_ui = _app.userInterface
_handlers, _stop, _thread, _done, _pend = [], threading.Event(), None, {}, {}

def _log(t):
    try: _ui.palettes.itemById("TextCommands").writeText("FusionWatcher: " + t)
    except Exception: pass

class ImportHandler(adsk.core.CustomEventHandler):
    def notify(self, args):
        path = args.additionalInfo
        try:
            im = _app.importManager; opts = im.createSTEPImportOptions(path)
            design = adsk.fusion.Design.cast(_app.activeProduct) if _app.activeProduct else None
            ok = False
            if design:
                try:
                    ok = im.importToTarget(opts, design.rootComponent)
                except Exception as e:
                    # p. ej. documentos de "pieza" (sin componentes) rechazan la importacion: InternalValidationError
                    _log("no se pudo importar dentro del diseno abierto (%s); abro un documento nuevo" % str(e)[:80])
            if not ok:
                ok = im.importToNewDocument(im.createSTEPImportOptions(path)) is not None
            _done[path] = _pend.pop(path, None)                 # no reintentar en loop; se reintenta si el archivo cambia
            if ok: _app.activeViewport.fit(); _log("importado " + os.path.basename(path))
            else: _log("no se pudo importar " + os.path.basename(path))
        except Exception:
            _done[path] = _pend.pop(path, None)
            _log("error al importar %s:\n%s" % (os.path.basename(path), traceback.format_exc()))

def _loop():
    while not _stop.is_set():
        try:
            for n in sorted(os.listdir(WATCH_DIR)):
                if not n.lower().endswith(EXTS): continue
                p = os.path.join(WATCH_DIR, n); st = os.stat(p); key = (st.st_mtime, st.st_size)
                if time.time() - st.st_mtime < 1.5: continue            # esperar a que termine de escribirse
                if _done.get(p) == key or _pend.get(p) == key: continue
                _pend[p] = key                                          # se marca hecho solo si la importacion funciona
                _app.fireCustomEvent(EVENT_ID, p)
        except Exception:
            pass
        _stop.wait(POLL_S)

def _snapshot_inicial():
    """los archivos que ya estaban en la carpeta al arrancar no se importan de nuevo"""
    for n in os.listdir(WATCH_DIR):
        if n.lower().endswith(EXTS):
            p = os.path.join(WATCH_DIR, n); st = os.stat(p); _done[p] = (st.st_mtime, st.st_size)

def run(context):
    global _thread
    try:
        os.makedirs(WATCH_DIR, exist_ok=True); _snapshot_inicial()
        ev = _app.registerCustomEvent(EVENT_ID); h = ImportHandler(); ev.add(h); _handlers.append(h)
        _stop.clear(); _thread = threading.Thread(target=_loop, daemon=True); _thread.start()
        _log("activo, vigilando " + WATCH_DIR)
    except Exception:
        _ui.messageBox("FusionWatcher fallo:\n" + traceback.format_exc())

def stop(context):
    try:
        _stop.set(); _app.unregisterCustomEvent(EVENT_ID)
    except Exception:
        pass
