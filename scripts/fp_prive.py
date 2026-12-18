"""Read-only bridge to the separately supplied, private PED.09 package.
No PDFs, registry, pedagogical content or token is transmitted or published.
"""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CORE_SHA256 = "78736b47053f5faf0dab042111de5618eb659d66c4952772826c5874d2da0195"
PLANS = {"C2L1_A": "C2L1_A.json", "C2L1_CDE": "C2L1_CDE.json"}
DEFAULT = ROOT / ".pedagogie-privee" / "EBOULE_CLASSE_IA_PED09"

def package():
    folder = Path(os.environ.get("EBOULE_PED09_DIR", str(DEFAULT))).resolve()
    engine = folder / "ped08.py"
    if not engine.is_file() or engine.is_symlink():
        raise ValueError("Pack privé PED.09 absent : décompressez-le dans le dossier privé du studio.")
    if hashlib.sha256(engine.read_bytes()).hexdigest() != CORE_SHA256:
        raise ValueError("Version du moteur PED.09 non reconnue ; aucun code exécuté.")
    return folder

def _call(folder, *args):
    try:
        result = subprocess.run([sys.executable, "-I", "-X", "utf8", str(folder / "ped08.py"), *args],
                            cwd=folder, capture_output=True, text=True, encoding="utf-8",
                            env={**os.environ, "PYTHONUTF8": "1"}, timeout=60, check=False)
    except subprocess.TimeoutExpired:
        raise ValueError("Délai de contrôle PED.09 dépassé.") from None
    if result.returncode not in (0, 2):
        raise ValueError("Le contrôle privé PED.09 n'a pas abouti.")
    data = json.loads(result.stdout)
    if not isinstance(data, dict):
        raise ValueError("Rapport PED.09 invalide.")
    return result.returncode, data

def inspect(plan, consent):
    if consent is not True:
        raise ValueError("Autorisez explicitement la lecture locale du dossier privé.")
    if plan not in PLANS:
        raise ValueError("Parcours pilote non reconnu.")
    folder = package()
    audit_code, audit = _call(folder, "audit")
    source_code, sources = _call(folder, "statut-fp")
    plan_code, gate = _call(folder, "verifier-plan", str(folder / "plans" / PLANS[plan]))
    allowed = audit_code == source_code == plan_code == 0 and sources.get("ok") is True and gate.get("autorise") is True
    return {"parcours": plan, "autorise": allowed,
            "statut": "ADMISSIBLE POUR RACCORDEMENT" if allowed else "BLOQUÉ",
            "audit_corpus": audit, "controle_sources": sources, "controle_plan": gate,
            "production_lancee": False,
            "note": "Contrôle local uniquement. Ne valide pas les contenus à la place du directeur."}

def require_approved(plan, consent):
    """For a subsequent FP-specific orchestrator: fail closed before production."""
    report = inspect(plan, consent)
    if not report["autorise"]:
        raise ValueError("Plan FP non validé : production interdite.")
    return report
