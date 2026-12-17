"""Diagnostic matériel et choix d'exécution, sans téléchargement implicite."""
import os
import platform
import shutil
import subprocess
import sys
from functools import lru_cache

MODES = ["Automatique local", "GPU local", "CPU local", "Serveur GPU distant"]
ENCODERS = ("h264_nvenc", "h264_qsv", "h264_amf", "h264_videotoolbox", "libx264")


def command(args, timeout=8):
    try:
        p = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout)
        return p.stdout if p.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def ram_gib():
    try:
        if sys.platform == "win32":
            n = command(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                         "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"])
        elif sys.platform == "darwin":
            n = command(["sysctl", "-n", "hw.memsize"])
        else:
            n = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        return round(int(n)/2**30, 1)
    except (ValueError, AttributeError, OSError):
        return None


def devices():
    result = []
    try:
        import torch
        if torch.cuda.is_available():
            for i in range(torch.cuda.device_count()):
                prop = torch.cuda.get_device_properties(i)
                result.append(dict(device=f"cuda:{i}", name=prop.name,
                                   vram_gib=round(prop.total_memory/2**30, 1),
                                   backend="ROCm" if getattr(torch.version, "hip", None) else "CUDA"))
        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            result.append(dict(device="mps", name="Apple Metal", vram_gib=None, backend="MPS"))
    except (ImportError, RuntimeError, OSError, AttributeError):
        pass
    return result


def choose_device(mode, found=None):
    if mode == "CPU local":
        return "cpu"
    if mode not in ("Automatique local", "GPU local"):
        raise ValueError("Choisissez un moteur local.")
    found = devices() if found is None else found
    if found:
        # CUDA/ROCm with the largest reported memory, then Apple unified memory.
        return max(found, key=lambda x: x.get("vram_gib") or 0)["device"]
    if mode == "GPU local":
        raise ValueError("Aucun GPU compatible avec PyTorch détecté.")
    return "cpu"


def encoder_available(name):
    if name not in ENCODERS:
        return False
    return bool(command(["ffmpeg", "-hide_banner", "-v", "error", "-f", "lavfi",
                         "-i", "color=size=128x128:rate=25", "-frames:v", "1",
                         "-c:v", name, "-f", "null", "-"], timeout=10) is not None
                and _encoder_test(name))


@lru_cache(maxsize=8)
def _encoder_test(name):
    try:
        p = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-f", "lavfi",
                            "-i", "color=size=128x128:rate=25", "-frames:v", "1",
                            "-c:v", name, "-f", "null", "-"], capture_output=True, timeout=10)
        return p.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def encoding(mode="CPU"):
    if mode == "CPU":
        return "libx264", ["-preset", "veryfast", "-crf", "18"]
    if mode != "Automatique GPU":
        raise ValueError("Mode d'encodage invalide.")
    for name in ENCODERS[:-1]:
        if _encoder_test(name):
            # Paramètres génériques compatibles avec ces encodeurs ; débit cible, non CRF.
            return name, ["-b:v", "8M"]
    return encoding("CPU")


def report():
    _encoder_test.cache_clear()
    nvidia = command(["nvidia-smi", "--query-gpu=name,memory.total,driver_version",
                      "--format=csv,noheader,nounits"])
    return dict(systeme=platform.platform(), cpu=platform.processor() or platform.machine(),
                coeurs_logiques=os.cpu_count(), ram_gib=ram_gib(),
                gpu_pytorch=devices(), nvidia_smi=nvidia.strip().splitlines(),
                ffmpeg=bool(shutil.which("ffmpeg")), ffprobe=bool(shutil.which("ffprobe")),
                encodeurs_testes={name:_encoder_test(name) for name in ENCODERS},
                serveur_configure=bool(os.environ.get("EBOULE_WORKER_URL") and
                                       os.environ.get("EBOULE_WORKER_TOKEN")),
                note="Diagnostic local ; aucun média envoyé. VRAM MPS partagée avec la RAM.")


if __name__ == "__main__":
    import json
    print(json.dumps(report(), ensure_ascii=False, indent=2))
