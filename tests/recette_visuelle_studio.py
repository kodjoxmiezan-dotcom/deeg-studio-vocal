"""Recette visuelle réelle, aucun EXE ni moteur IA téléchargé."""
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"clients/installateur"))
import pack_payload, setup_studio

def main():
    import tempfile
    out=ROOT/"captures-ergonomie";out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp);archive=folder/"payload.zip"
        pack_payload.build(archive,legacy=False)
        dest=setup_studio.install(archive,folder/"studio")
        env={**os.environ,"GRADIO_ANALYTICS_ENABLED":"False","PYTHONUTF8":"1"}
        with (out/"journal-interface.log").open("w",encoding="utf8") as log:
            p=subprocess.Popen([sys.executable,str(dest/"scripts"/"interface_studio.py")],cwd=dest,env=env,stdout=log,stderr=subprocess.STDOUT)
            try:
                for _ in range(120):
                    if p.poll() is not None:raise RuntimeError("Interface interrompue")
                    try:
                        with urlopen("http://127.0.0.1:7860/config",timeout=2):break
                    except OSError:time.sleep(1)
                else:raise RuntimeError("Interface non accessible")
                with sync_playwright() as w:
                    browser=w.chromium.launch(headless=True)
                    page=browser.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1)
                    page.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
                    page.locator("#studio-go-creative").wait_for(timeout=30000)
                    page.screenshot(path=str(out/"01-accueil.png"),full_page=True)
                    page.locator("#studio-go-creative").click()
                    page.get_by_text("1 · Imaginer votre clip",exact=True).wait_for()
                    page.screenshot(path=str(out/"02-mission.png"),full_page=True)
                    page.locator("#studio-nav-setup").click()
                    page.get_by_text("1 · Vérifier votre ordinateur",exact=True).wait_for()
                    page.get_by_role("button",name="Analyser cet ordinateur",exact=True).click()
                    page.get_by_text("moteurs avec prérequis détectés",exact=False).wait_for(timeout=90000)
                    page.screenshot(path=str(out/"03-mise-en-service.png"),full_page=True)
                    page.get_by_role("checkbox",name="J'autorise l'essai local choisi",exact=False).check()
                    page.get_by_role("button",name="Produire un échantillon réel",exact=True).click()
                    page.get_by_text("Échantillon produit — à examiner.",exact=True).wait_for(timeout=90000)
                    page.screenshot(path=str(out/"04-qualification-ffmpeg.png"),full_page=True)
                    page.locator("#studio-nav-home").click()
                    page.locator("#studio-go-creative").wait_for()
                    page.set_viewport_size({"width":390,"height":844})
                    page.wait_for_timeout(400)
                    page.screenshot(path=str(out/"05-accueil-mobile.png"),full_page=True)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"),"Débordement horizontal"
                    browser.close()
            finally:
                p.terminate();p.wait(timeout=30)
if __name__=="__main__":main()
