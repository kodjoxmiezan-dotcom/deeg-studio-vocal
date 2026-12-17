"""Exports de travail lisibles. Le PDF est un rendu standard, pas une copie du canevas."""
from pathlib import Path
from xml.sax.saxutils import escape
import creation as c
import scenarisation_pedagogique as s

def documents(key,consent):
    if consent is not True:raise ValueError("Confirmez l'export de la fiche validée.")
    r=s.approved(key)
    from docx import Document
    from docx.shared import Pt,Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_JUSTIFY
    from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    import reportlab
    fontdir=Path(reportlab.__file__).parent/"fonts"
    font=fontdir/"Vera.ttf";bold=fontdir/"VeraBd.ttf"
    pdfmetrics.registerFont(TTFont("EbouleVera",str(font)))
    pdfmetrics.registerFont(TTFont("EbouleVeraBold",str(bold)))
    style=ParagraphStyle("Texte",fontName="EbouleVera",fontSize=11,leading=14,spaceAfter=8,alignment=TA_JUSTIFY)
    heading=ParagraphStyle("Rubrique",parent=style,fontName="EbouleVeraBold",fontSize=13,leading=17,spaceBefore=12,keepWithNext=True,textColor=colors.HexColor("#123b3b"))
    title=ParagraphStyle("Titre",parent=heading,fontSize=19,leading=24)
    sections=[("Fiche pédagogique",r["title"]),("Discipline et niveau",r["discipline"]+" — "+r["level"])]
    sections.extend((v["rubrique"],v["contenu"]) for v in r["approved"]["rubriques"])
    labels={"question_enseignant":"Question de l’enseignant","reponse_attendue":"Réponse attendue","erreur_possible":"Erreur possible","relance_enseignant":"Relance","action_eleves":"Activité des élèves","trace_ecrite":"Trace écrite","exercice":"Exercice","corrige":"Corrigé"}
    sections.append(("Déroulement de la séance",""))
    for i,phase in enumerate(r["approved"]["phases"],1):
        sections.append((f"Phase {i} — {phase['titre']}","\n".join(f"{label} : {phase[k]}" for k,label in labels.items())))
    # Refuse unsupported characters rather than substitute a missing glyph.
    for a,b in sections:
        for ch in a+b:
            if not ch.isspace() and not pdfmetrics.getFont("EbouleVera").face.charToGlyph.get(ord(ch)):
                raise ValueError("Caractère non pris en charge par la police PDF standard : "+ch)
    doc=Document()
    normal=doc.styles["Normal"];normal.font.name="Arial";normal.font.size=Pt(11)
    normal.paragraph_format.line_spacing=1.15;normal.paragraph_format.space_after=Pt(6)
    normal.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    for sec in doc.sections:
        sec.page_height=Cm(29.7);sec.page_width=Cm(21);sec.left_margin=sec.right_margin=Cm(2.2);sec.top_margin=sec.bottom_margin=Cm(2)
    flow=[]
    for i,(head,body) in enumerate(sections):
        doc.add_heading(head,0 if i==0 else 1)
        flow.append(Paragraph(escape(head),title if i==0 else heading))
        for line in body.splitlines():
            if line.strip():
                doc.add_paragraph(line)
                flow.append(Paragraph(escape(line),style))
    word=c.destination("fiche-pedagogique-standard","docx");pdf=c.destination("fiche-pedagogique-standard","pdf")
    def page(canvas,doc):
        canvas.setFont("EbouleVera",9);canvas.setFillColor(colors.HexColor("#53645e"));canvas.drawRightString(A4[0]-40,28,str(doc.page))
    try:
        doc.save(word)
        SimpleDocTemplate(str(pdf),pagesize=A4,leftMargin=62,rightMargin=62,topMargin=57,bottomMargin=57,title=r["title"]).build(flow,onFirstPage=page,onLaterPages=page)
        return str(word),str(pdf)
    except BaseException:
        word.unlink(missing_ok=True);pdf.unlink(missing_ok=True);raise
