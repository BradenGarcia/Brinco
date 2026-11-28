"""Corre funciones lentas (llamadas a la IA) sin congelar la interfaz.

    run_in_background(funcion_lenta, al_terminar)

`funcion_lenta` corre en otro hilo; `al_terminar(resultado)` se ejecuta de
vuelta en el hilo de la interfaz, donde es seguro tocar ventanas.
"""
import logging
import threading

from PySide6.QtCore import QObject, Qt, Signal, Slot

log = logging.getLogger(__name__)


class _Dispatcher(QObject):
    finished = Signal(object, object)

    def __init__(self):
        super().__init__()
        self.finished.connect(self._deliver, Qt.QueuedConnection)

    @Slot(object, object)
    def _deliver(self, callback, result):
        callback(result)


_dispatcher = None


def run_in_background(task, on_done=None):
    global _dispatcher
    if _dispatcher is None:
        _dispatcher = _Dispatcher()   # se crea en el hilo de la interfaz

    def worker():
        try:
            result = task()
        except Exception:   # noqa: BLE001 - un error acá nunca debe tirar la app
            log.exception("Error en tarea de fondo")
            result = None
        if on_done is not None:
            _dispatcher.finished.emit(on_done, result)

    threading.Thread(target=worker, daemon=True).start()
