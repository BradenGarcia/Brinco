"""Punto de entrada: crea la aplicación Qt, la ventana y el cerebro de Brinco."""
import logging
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QLockFile
from PySide6.QtWidgets import QApplication

from brinco import config
from brinco.memory import MemoryStore
from brinco.pet import Pet
from brinco.ui.tray import Tray, make_icon
from brinco.ui.window import PetWindow


def main() -> int:
    # Log en consola (si hay) y en %APPDATA%/Brinco/brinco.log (útil al abrir con iniciar.bat).
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    handlers = [logging.FileHandler(config.DATA_DIR / "brinco.log", encoding="utf-8")]
    if sys.stderr:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, handlers=handlers,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setQuitOnLastWindowClosed(False)   # el menú o los hijitos no cierran la app
    app.setWindowIcon(make_icon())

    # Una sola instancia a la vez.
    lock = QLockFile(str(Path(tempfile.gettempdir()) / f"{config.APP_NAME}.lock"))
    if not lock.tryLock(100):
        logging.info("%s ya está abierto.", config.APP_NAME)
        return 0

    if not config.GROQ_API_KEY:
        logging.warning("Falta GROQ_API_KEY en .env: Brinco funciona, pero no puede conversar.")

    window = PetWindow()
    pet = Pet(window, MemoryStore())
    window.place_initially()
    window.show()
    window.register_hotkey()

    tray = Tray(pet.usage_text)
    tray.talk_requested.connect(lambda: pet.window.chat_is_open() or pet.toggle_chat())
    tray.find_requested.connect(pet.bring_to_cursor)
    tray.quiet_toggled.connect(pet.set_quiet)
    tray.quit_requested.connect(app.quit)
    tray.show()

    app.aboutToQuit.connect(pet.save)

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
