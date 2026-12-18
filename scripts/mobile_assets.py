"""Public PWA shell shared by local server and cloud gateway."""
from pathlib import Path
from io import BytesIO

PAGE=Path(__file__).with_name("client_mobile.html")
ASSETS={
    "/": ("client_mobile.html","text/html; charset=utf-8"),
    "/manifest.webmanifest": ("mobile.webmanifest","application/manifest+json"),
    "/mobile-sw.js": ("mobile-sw.js","application/javascript"),
}

def icon(size):
    from PIL import Image, ImageDraw
    im=Image.new("RGB",(size,size),"#123b3b")
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((size*.18,size*.18,size*.82,size*.82),radius=size*.12,fill="#216d5f")
    for i,h in enumerate((.18,.36,.52,.30,.16)):
        x=size*(.3+i*.09)
        d.rounded_rectangle((x,size*(.5-h/2),x+size*.05,size*(.5+h/2)),radius=size*.02,fill="#e7c18b")
    b=BytesIO()
    im.save(b,format="PNG")
    return b.getvalue()

def asset(path):
    if path in ASSETS:
        name, mime=ASSETS[path]
        return PAGE.with_name(name).read_bytes(), mime
    if path in ("/icon-192.png","/icon-512.png"):
        return icon(192 if path=="/icon-192.png" else 512),"image/png"
    return None
