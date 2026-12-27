"""Lo primero que se ejecuta. Pone la versión nueva si la hay y abre el programa; si no arranca, vuelve a la anterior."""
import os
import runpy
import sys
import traceback
from pathlib import Path

APP = Path(__file__).resolve().parent
DATOS = Path(os.environ.get("SPOTTER_DATOS", APP))
MENSAJE = DATOS / "actualizando.txt"


def avisar(texto):
    MENSAJE.write_text(texto, encoding="utf-8")


def poner_al_dia():
    import actualizar

    a = actualizar.Actualizador(DATOS, APP)
    if a.sola or os.environ.get("SPOTTER_ACTUALIZAR"):
        a.aplicar(avisar)
    a.al_abrir(avisar)


def main():
    try:
        poner_al_dia()
    except Exception:
        # Si la actualización falla, se abre con lo que haya. Se volverá a intentar la próxima vez.
        with open(DATOS / "registro.txt", "a", encoding="utf-8") as f:
            f.write("Actualización fallida:\n" + traceback.format_exc())
    finally:
        MENSAJE.unlink(missing_ok=True)
    try:
        sys.modules.pop("actualizar", None)  # puede haber cambiado
        runpy.run_path(str(APP / "ventana.py"), run_name="__main__")
    except Exception as e:
        (DATOS / "motor_error.txt").write_text(f"{e}\n\n{traceback.format_exc()}", encoding="utf-8")
        with open(DATOS / "registro.txt", "a", encoding="utf-8") as f:
            f.write("No arranca:\n" + traceback.format_exc())
        os._exit(1)


if __name__ == "__main__":
    main()
