"""Atelier 43 : raccordement du contrôle PED.09, sans modification des documents."""
import fp_prive as fp

def installer(gr):
    with gr.Tab("Manuel FP — contrôle privé", id="fp-prive"):
        gr.Markdown("## ÉBOULÉ CLASSE IA — Manuel FP\n"
                    "Contrôle des 14 modules ATHÉNÉE, du manuel, du facilitateur et du programme. "
                    "Le pack PED.09 est installé séparément dans le dossier privé du studio ; "
                    "aucun original ni corrigé n'est envoyé au réseau.")
        plan = gr.Radio([("Terminale A1–A2", "C2L1_A"), ("Terminale C–D–E", "C2L1_CDE")],
                        value="C2L1_A", label="Parcours C2L1")
        consent = gr.Checkbox(value=False, label="Autoriser ce contrôle local en lecture seule.")
        report = gr.JSON(label="Rapport de contrôle et empreinte à valider")
        def inspect(p, ok):
            try:
                return fp.inspect(p, ok), False
            except (ValueError, OSError, TimeoutError) as exc:
                raise gr.Error(str(exc)) from None
        gr.Button("Contrôler le dossier et le parcours", variant="primary").click(
            inspect, [plan, consent], [report, consent], api_visibility="private")
        gr.Markdown("Une sélection bloquée ne doit pas être produite. Cet atelier ne lance "
                    "ni capsule, ni génération, ni validation humaine automatique.")
