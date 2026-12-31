"""Genera una canción con ACE-Step en un proceso aparte.

    python -m estudio.musica peticion.json salida.wav

Va en su propio proceso para que toda la memoria del modelo vuelva al sistema al terminar.
"""
import gc
import json
import os
import sys
import time

from . import rutas

ESTILOS = {
    "alegre": ("Alegre con palmas", 112, "cheerful, playful, bright, ukulele, glockenspiel, hand claps"),
    "nana": ("Nana para dormir", 72, "gentle lullaby, soft, tender, music box, celesta, warm strings, calm"),
    "baile": ("Para bailar", 124, "energetic kids dance pop, bouncy bass, synth, claps, party"),
    "tropical": ("Tropical", 100, "happy tropical, marimba, bongos, acoustic guitar, sunny"),
    "clasica": ("Ronda infantil", 104, "traditional nursery rhyme, piano, recorder flute, tambourine, simple melody"),
}


def descripcion(estilo):
    return ("Spanish children's song, cute little kids choir singing, high-pitched child vocals, "
            "clear vocals, clear pronunciation, " + ESTILOS[estilo][2])


def _aligerar(modelo):
    """Guarda los pesos de las capas lineales en bfloat16 y los expande a float32 solo al usarlos.

    El modelo se publica en bfloat16, así que no pierde nada: calcula igual que en float32 con la
    mitad de memoria. Calcular directamente en bfloat16 es lentísimo en los procesadores domésticos.
    """
    import types

    import torch

    def expandir(self, x):
        sesgo = None if self.bias is None else self.bias.float()
        return torch.nn.functional.linear(x, self.weight.float(), sesgo)

    for m in modelo.modules():
        if type(m) is torch.nn.Linear:
            m.forward = types.MethodType(expandir, m)
            continue
        for p in m.parameters(recurse=False):
            p.data = p.data.float()
        for nombre, b in m.named_buffers(recurse=False):
            if b.is_floating_point():
                setattr(m, nombre, b.float())
        if hasattr(m, "rope_init_fn"):  # las tablas de posición sí perderían precisión: se recalculan
            m.inv_freq = m.rope_init_fn(m.config, "cpu")[0].float()
            m.original_inv_freq = m.inv_freq


def _crear_motor():
    import torch
    from acestep.handler import AceStepHandler

    class Motor(AceStepHandler):
        def _load_main_model_from_checkpoint(self, **k):
            if self.device != "cpu":
                return super()._load_main_model_from_checkpoint(**k)
            self.dtype = torch.bfloat16
            r = super()._load_main_model_from_checkpoint(**k)
            self.dtype = torch.float32
            _aligerar(self.model)
            silencio = os.path.join(k["model_checkpoint_path"], "silence_latent.pt")
            self.silence_latent = torch.load(silencio, weights_only=True).transpose(1, 2).float()
            return r

        def _load_text_encoder_and_tokenizer(self, **k):
            if self.device != "cpu":
                return super()._load_text_encoder_and_tokenizer(**k)
            self.dtype = torch.bfloat16
            r = super()._load_text_encoder_and_tokenizer(**k)
            self.dtype = torch.float32
            _aligerar(self.text_encoder)
            return r

        def _ensure_models_present(self, **_):
            return None  # ya los descargó motor.py; evita bajar 3,7 GB que no se usan

        def tiled_decode(self, latentes, *_, **__):
            if self.device == "cpu":
                self.model = None
                self.text_encoder = None
                gc.collect()
                if sys.platform == "linux":
                    import ctypes
                    ctypes.CDLL("libc.so.6").malloc_trim(0)
                return super().tiled_decode(latentes, chunk_size=128, overlap=16)
            return super().tiled_decode(latentes)

    return Motor()


def generar(peticion, salida):
    import soundfile as sf
    sys.path.insert(0, str(rutas.MOTOR))
    os.environ["ACESTEP_CHECKPOINTS_DIR"] = str(rutas.MODELOS)
    from acestep.inference import GenerationConfig, GenerationParams, generate_music
    from acestep.llm_inference import LLMHandler

    motor = _crear_motor()
    estado, bien = motor.initialize_service(
        project_root=str(rutas.MOTOR), config_path="acestep-v15-turbo", device="auto")
    if not bien:
        raise RuntimeError(estado)
    semilla = int(peticion["semilla"])
    parametros = GenerationParams(
        caption=descripcion(peticion["estilo"]), lyrics=peticion["letra"], vocal_language="es",
        bpm=ESTILOS[peticion["estilo"]][1], keyscale="C major", timesignature="4",
        duration=float(peticion["duracion"]), inference_steps=8, shift=3.0, seed=semilla,
        fade_out_duration=1.5, thinking=False, use_cot_metas=False, use_cot_caption=False,
        use_cot_language=False)
    config = GenerationConfig(batch_size=1, audio_format="wav", use_random_seed=False, seeds=[semilla])
    r = generate_music(motor, LLMHandler(), parametros, config, save_dir=None)
    if not r.success:
        raise RuntimeError(r.error)
    audio = r.audios[0]
    sf.write(salida, audio["tensor"].float().cpu().numpy().T, audio["sample_rate"], subtype="PCM_16")


if __name__ == "__main__":
    inicio = time.time()
    with open(sys.argv[1], encoding="utf-8") as f:
        generar(json.load(f), sys.argv[2])
    print(f"Canción lista en {time.time() - inicio:.0f} s", flush=True)
