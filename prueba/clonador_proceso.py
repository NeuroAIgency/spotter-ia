"""El clonador de voz, en un proceso propio: en Windows sus librerías chocan con las del reconocimiento.

Lee órdenes JSON por la entrada, una por línea, y contesta igual por la salida."""
import json
import os
import sys
import traceback
import wave


def preparar(clonar, lengua):
    import torch
    from pocket_tts import TTSModel

    torch.set_num_threads(2)
    if clonar:
        # Si esto falla, Pocket TTS cargaría sin avisar un modelo que no clona. Mejor que salte el error.
        import pocket_tts
        import yaml
        from pocket_tts.utils.utils import download_if_necessary

        ajustes = os.path.join(os.path.dirname(pocket_tts.__file__), "config", f"{lengua}.yaml")
        with open(ajustes, encoding="utf-8") as f:
            download_if_necessary(yaml.safe_load(f)["weights_path"])
    return TTSModel.load_model(language=lengua)


class Taller:
    def __init__(self):
        self.modelo = self.lengua = None
        self.voces = {}

    def cargar(self, clonar, lengua):
        if self.modelo is None or lengua != self.lengua or (clonar and not self.modelo.has_voice_cloning):
            self.modelo, self.lengua = preparar(clonar, lengua), lengua
            self.voces = {}
        if clonar and not self.modelo.has_voice_cloning:
            raise RuntimeError("El modelo se ha descargado sin la parte que clona.")
        return {}

    def aprender(self, wav, destino, lengua):
        from pathlib import Path

        from pocket_tts import export_model_state

        self.cargar(True, lengua)
        export_model_state(self.modelo.get_state_for_audio_prompt(Path(wav), truncate=True), destino)
        self.voces.pop(destino, None)
        return {}

    def hablar(self, voz, texto, destino, lengua):
        self.cargar(False, lengua)
        if voz not in self.voces:
            self.voces[voz] = self.modelo.get_state_for_audio_prompt(voz)
        audio = self.modelo.generate_audio(self.voces[voz], texto).squeeze().clamp(-1, 1)
        with wave.open(destino, "wb") as w:
            w.setparams((1, 2, self.modelo.sample_rate, 0, "NONE", "not compressed"))
            w.writeframes((audio * 32767).short().numpy().tobytes())
        return {"segundos": len(audio) / self.modelo.sample_rate}


def main():
    # Las librerías también escriben en la salida; se desvían para no mezclarlas con las respuestas.
    respuestas = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)
    taller = Taller()
    for linea in sys.stdin:
        orden = json.loads(linea)
        try:
            r = {"ok": True, **getattr(taller, orden.pop("que"))(**orden)}
        except Exception as e:
            traceback.print_exc()
            r = {"ok": False, "tipo": type(e).__name__, "error": str(e)}
        respuestas.write(json.dumps(r) + "\n")
        respuestas.flush()


if __name__ == "__main__":
    main()
