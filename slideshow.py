#!/usr/bin/env python3
"""
Idea Immobiliare — Generatore Slideshow TV
==========================================
Scansiona la struttura annunci/ e genera un file slideshow.html
auto-contenuto (immagini base64 + QR code inline) pensato per
essere proiettato in loop su una televisione in ufficio.

Struttura slide:
  1. SEPARATOR — una per ogni sezione (Vendite/Affitti x Comune)
                  Logo + nome comune + categoria + contatore
  2. LISTING    — una per ogni annuncio
                  Foto (60% sx) | Info + QR code (40% dx)

Utilizzo:
  python slideshow.py              # genera slideshow.html nella cartella corrente
  python slideshow.py --out /path  # percorso di output personalizzato

Durate slide (modificabili nelle costanti sotto):
  SEPARATOR_DURATION  = 4 secondi
  LISTING_DURATION    = 12 secondi

Font:   Spectral (display, corsivo) + Inter (body, sans-serif)
        Caricati da Google Fonts - richiede connessione internet
        al momento della visualizzazione nel browser.

Generazione QR code:
  pip install qrcode[pil]
  I QR code puntano a:
  https://ideaimmobiliare.github.io/idea-immobiliare/#/immobile/{codice}

# ---------------------------------------------------------------------------
# TODO (sviluppo futuro) - Generazione MP4 con FFmpeg
# ---------------------------------------------------------------------------
# Per produrre un file .mp4 autonomo da riprodurre su TV tramite
# chiavetta USB (senza PC collegato), e possibile:
#
# 1. Installare Playwright per catturare ogni slide come PNG:
#    pip install playwright && playwright install chromium
#
# 2. Per ogni slide, aprire slideshow.html in headless Chromium,
#    attendere la transizione e catturare uno screenshot 1920x1080.
#
# 3. Assemblare i PNG in un video con FFmpeg:
#    ffmpeg -framerate 1/SLIDE_DURATION -i slide_%04d.png \
#           -vf "fps=25,scale=1920:1080" -c:v libx264 \
#           -profile:v high -pix_fmt yuv420p slideshow.mp4
#
# 4. Per transizioni dissolve tra slide, usare il filtro xfade:
#    ffmpeg -i input.mp4 -vf "xfade=fade:duration=0.5" output.mp4
#
# In alternativa, python-pptx puo generare un .pptx con le slide
# che PowerPoint converte poi in video nativo.
# ---------------------------------------------------------------------------
"""

import argparse
import base64
import io
import os
import re
import sys
import unicodedata
from pathlib import Path

# --- Costanti ----------------------------------------------------------------

SITE_URL       = "https://ideaimmobiliare.github.io/idea-immobiliare/"
ANNUNCI_DIR    = Path("annunci")
LOGO_PATH      = Path("logo.png")
OUTPUT_FILE    = Path("slideshow.html")

SEPARATOR_DURATION = 4    # secondi per slide separator
LISTING_DURATION   = 12   # secondi per slide annuncio
FADE_DURATION_MS   = 600  # ms transizione fade

IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.webp'}

# Palette identica al sito
BG          = "#FAF7F2"
BG_ELEV     = "#F2EFE8"
TEXT_PRI    = "#1A1C22"
TEXT_SEC    = "#6B6E75"
TEXT_TER    = "#9A968E"
DIVIDER     = "#E6E4DF"
ACCENT      = "#1E4E8C"
ACCENT_SOFT = "#EAF0F9"

# Ordine di visualizzazione nelle slide (chiave info.txt)
FIELD_ORDER = [
    "prezzo", "mq", "locali", "bagni",
    "piano", "ascensore", "classe_energetica",
    "terrazzo", "posto_auto", "zona",
]

FIELD_LABELS = {
    "prezzo":            "prezzo",
    "mq":                "m²",
    "locali":            "locali",
    "bagni":             "bagni",
    "piano":             "piano",
    "ascensore":         "ascensore",
    "classe_energetica": "classe en.",
    "terrazzo":          "terrazzo",
    "posto_auto":        "posto auto",
    "zona":              "zona",
}


# --- Utilita -----------------------------------------------------------------

def slugify(text):
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text.lower())
    text = re.sub(r"[-\s]+", "-", text).strip("-")
    return text or "senza-titolo"


def display_name(folder_name):
    return folder_name.replace("-", " ").replace("_", " ").title()


def img_to_b64(path):
    """Converte un'immagine in data URI base64."""
    if not path or not path.exists():
        return None
    suffix = path.suffix.lower()
    mime = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png",  ".webp": "image/webp",
    }.get(suffix, "image/jpeg")
    data = base64.b64encode(path.read_bytes()).decode()
    return "data:{};base64,{}".format(mime, data)


def parse_info_txt(filepath):
    """Legge info.txt. Ritorna dict con tutti i campi trovati."""
    try:
        try:
            content = filepath.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            content = filepath.read_text(encoding="latin-1")
    except Exception as e:
        print("  WARNING  Impossibile leggere {}: {}".format(filepath, e), file=sys.stderr)
        return {}

    fields = {}
    parts = re.split(r"^---\s*$", content, maxsplit=1, flags=re.MULTILINE)
    header = parts[0]

    for line in header.strip().split("\n"):
        line = line.strip()
        if ":" in line:
            key, _, value = line.partition(":")
            fields[key.strip().lower().replace(" ", "_")] = value.strip()

    return fields


def generate_qr_b64(url):
    """Genera QR code come data URI PNG. Richiede qrcode[pil]."""
    try:
        import qrcode
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=6,
            border=2,
        )
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color=TEXT_PRI, back_color=BG)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        data = base64.b64encode(buf.getvalue()).decode()
        return "data:image/png;base64,{}".format(data)
    except ImportError:
        print(
            "  INFO  qrcode[pil] non installato - QR code omessi.\n"
            "        Installa con: pip install qrcode[pil]",
            file=sys.stderr,
        )
        return None
    except Exception as e:
        print("  WARNING  Errore generazione QR: {}".format(e), file=sys.stderr)
        return None


# --- Scansione annunci -------------------------------------------------------

def scan_annunci(root):
    sections = []
    if not root.exists():
        print("WARNING  Cartella '{}' non trovata.".format(root), file=sys.stderr)
        return sections

    for tipo in ["vendite", "affitti"]:
        tipo_dir = root / tipo
        if not tipo_dir.exists():
            continue

        for comune_dir in sorted(tipo_dir.iterdir()):
            if not comune_dir.is_dir():
                continue

            annunci = []
            for ann_dir in sorted(comune_dir.iterdir()):
                if not ann_dir.is_dir():
                    continue

                info_file = ann_dir / "info.txt"
                if not info_file.exists():
                    print("  WARNING  info.txt mancante in {} - ignorato.".format(ann_dir.name), file=sys.stderr)
                    continue

                fields = parse_info_txt(info_file)
                if not fields:
                    continue

                images = sorted(
                    f for f in ann_dir.iterdir()
                    if f.is_file() and f.suffix.lower() in IMAGE_EXTS
                )
                if not images:
                    print("  WARNING  Nessuna immagine in {}.".format(ann_dir.name), file=sys.stderr)

                codice = fields.get("codice", "")
                titolo = fields.get("titolo", ann_dir.name)

                annunci.append({
                    "nome_cartella": ann_dir.name,
                    "titolo":  titolo,
                    "codice":  codice,
                    "fields":  fields,
                    "images":  images,
                })

            if annunci:
                sections.append({
                    "tipo":    tipo,
                    "comune":  display_name(comune_dir.name),
                    "annunci": annunci,
                })

    return sections


# --- Costruzione slide HTML --------------------------------------------------

def build_separator_slide(section, logo_b64):
    tipo   = section["tipo"]
    comune = section["comune"]
    n      = len(section["annunci"])
    label  = "Vendite" if tipo == "vendite" else "Affitti"
    plural = "annuncio" if n == 1 else "annunci"

    logo_html = ""
    if logo_b64:
        logo_html = '<img class="sep-logo" src="{}" alt="Idea Immobiliare">'.format(logo_b64)

    return """
    <div class="slide slide-separator" data-duration="{duration}">
      <div class="sep-inner">
        {logo}
        <div class="sep-category">{label}</div>
        <h1 class="sep-comune">{comune}</h1>
        <p class="sep-count">{n} {plural}</p>
        <div class="sep-line"></div>
      </div>
    </div>""".format(
        duration=SEPARATOR_DURATION,
        logo=logo_html,
        label=label,
        comune=comune,
        n=n,
        plural=plural,
    )


def build_listing_slide(annuncio, section, qr_cache):
    fields  = annuncio["fields"]
    codice  = annuncio["codice"]
    titolo  = annuncio["titolo"]
    comune  = section["comune"]
    tipo    = section["tipo"]
    label   = "Vendita" if tipo == "vendite" else "Affitto"

    # Immagine principale
    img_html = '<div class="listing-nophoto">Nessuna foto</div>'
    if annuncio["images"]:
        b64 = img_to_b64(annuncio["images"][0])
        if b64:
            img_html = '<img class="listing-photo" src="{}" alt="{}">'.format(b64, titolo)

    # QR code
    qr_html = ""
    if codice:
        url = "{}#/immobile/{}".format(SITE_URL, codice)
        if url not in qr_cache:
            qr_cache[url] = generate_qr_b64(url)
        qr_b64 = qr_cache[url]
        if qr_b64:
            qr_html = """
        <div class="qr-block">
          <img class="qr-img" src="{}" alt="QR {}">
          <span class="qr-label">Scannerizza per dettagli</span>
        </div>""".format(qr_b64, codice)

    # Prezzo
    prezzo = fields.get("prezzo", "")
    prezzo_html = ""
    if prezzo:
        prezzo_html = '<div class="listing-price">{}</div>'.format(prezzo)

    # Griglia dati
    rows = ""
    for key in FIELD_ORDER:
        if key == "prezzo":
            continue
        value = fields.get(key, "").strip()
        if not value:
            continue
        label_txt = FIELD_LABELS.get(key, key)
        rows += """
          <div class="data-row">
            <span class="data-label">{}</span>
            <span class="data-value">{}</span>
          </div>""".format(label_txt, value)

    # Badge tipo + comune
    badge_html = """
        <div class="listing-badges">
          <span class="badge badge-{tipo}">{label}</span>
          <span class="badge-comune">{comune}</span>
        </div>""".format(tipo=tipo, label=label, comune=comune)

    return """
    <div class="slide slide-listing" data-duration="{duration}">
      <div class="listing-photo-col">
        {img}
      </div>
      <div class="listing-info-col">
        {badge}
        <h2 class="listing-title">{titolo}</h2>
        {prezzo}
        <div class="data-grid">
          {rows}
        </div>
        {qr}
      </div>
    </div>""".format(
        duration=LISTING_DURATION,
        img=img_html,
        badge=badge_html,
        titolo=titolo,
        prezzo=prezzo_html,
        rows=rows,
        qr=qr_html,
    )


# --- Template HTML -----------------------------------------------------------

def build_html(slides_html):
    return """\
<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Idea Immobiliare — Slideshow</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=Spectral:ital,wght@0,300;0,400;1,300;1,400&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

    :root {{
      --bg:          {BG};
      --bg-elev:     {BG_ELEV};
      --text-pri:    {TEXT_PRI};
      --text-sec:    {TEXT_SEC};
      --text-ter:    {TEXT_TER};
      --divider:     {DIVIDER};
      --accent:      {ACCENT};
      --accent-soft: {ACCENT_SOFT};
      --font-display: 'Spectral', Georgia, serif;
      --font-body:    'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      --fade:         {FADE}ms;
    }}

    html, body {{
      width: 100%; height: 100%;
      background: #111;
      overflow: hidden;
      font-family: var(--font-body);
    }}

    #stage {{
      position: absolute;
      top: 50%; left: 50%;
      transform: translate(-50%, -50%);
      background: var(--bg);
      overflow: hidden;
    }}

    @media (max-aspect-ratio: 16/9) {{
      #stage {{ width: 100vw; height: calc(100vw * 9 / 16); }}
    }}
    @media (min-aspect-ratio: 16/9) {{
      #stage {{ height: 100vh; width: calc(100vh * 16 / 9); }}
    }}

    .slide {{
      position: absolute; inset: 0;
      opacity: 0;
      transition: opacity var(--fade) ease-in-out;
      pointer-events: none;
    }}
    .slide.active {{ opacity: 1; pointer-events: auto; }}

    /* SEPARATOR */
    .slide-separator {{
      display: flex; align-items: center; justify-content: center;
      background: var(--bg);
    }}
    .sep-inner {{
      display: flex; flex-direction: column;
      align-items: center; gap: 2.4rem;
      text-align: center; padding: 0 8rem;
    }}
    .sep-logo {{
      height: 7.2rem; width: auto; object-fit: contain; opacity: .92;
    }}
    .sep-category {{
      font-family: var(--font-body);
      font-size: 1.4rem; font-weight: 500;
      letter-spacing: .28em; text-transform: uppercase;
      color: var(--accent);
    }}
    .sep-comune {{
      font-family: var(--font-display);
      font-size: 8rem; font-weight: 300; font-style: italic;
      color: var(--text-pri); line-height: 1; letter-spacing: -.01em;
    }}
    .sep-count {{
      font-size: 1.5rem; color: var(--text-sec); font-weight: 400;
    }}
    .sep-line {{
      width: 6rem; height: 2px; background: var(--accent); margin-top: .4rem;
    }}

    /* LISTING */
    .slide-listing {{
      display: grid; grid-template-columns: 60% 40%;
    }}
    .listing-photo-col {{
      position: relative; overflow: hidden; background: var(--bg-elev);
    }}
    .listing-photo {{
      width: 100%; height: 100%; object-fit: cover; display: block;
    }}
    .listing-nophoto {{
      display: flex; align-items: center; justify-content: center;
      width: 100%; height: 100%;
      color: var(--text-ter); font-size: 1.6rem; font-style: italic;
    }}
    .listing-info-col {{
      display: flex; flex-direction: column;
      padding: 5.6rem 5.2rem 5.6rem 5.6rem;
      background: var(--bg); overflow: hidden;
    }}
    .listing-badges {{
      display: flex; align-items: center; gap: 1.2rem; margin-bottom: 2rem;
    }}
    .badge {{
      display: inline-block; padding: .3em .9em;
      font-size: 1rem; font-weight: 600;
      letter-spacing: .1em; text-transform: uppercase; border-radius: 2px;
    }}
    .badge-vendite {{ background: var(--accent); color: #fff; }}
    .badge-affitti {{ background: var(--text-pri); color: #fff; }}
    .badge-comune {{
      font-size: 1rem; font-weight: 500;
      color: var(--text-sec); letter-spacing: .04em;
    }}
    .listing-title {{
      font-family: var(--font-display);
      font-size: 3.2rem; font-weight: 300; font-style: italic;
      color: var(--text-pri); line-height: 1.15; margin-bottom: 1.6rem;
      max-height: 8rem; overflow: hidden;
    }}
    .listing-price {{
      font-size: 2.6rem; font-weight: 600; color: var(--accent);
      margin-bottom: 2.4rem; letter-spacing: -.01em;
    }}
    .data-grid {{
      flex: 1; display: flex; flex-direction: column;
      border-top: 1px solid var(--divider); overflow: hidden;
    }}
    .data-row {{
      display: flex; align-items: center; justify-content: space-between;
      padding: .9rem 0; border-bottom: 1px solid var(--divider);
    }}
    .data-label {{ font-size: 1.15rem; color: var(--text-sec); font-weight: 400; }}
    .data-value {{ font-size: 1.15rem; color: var(--text-pri); font-weight: 500; text-align: right; }}
    .qr-block {{
      display: flex; flex-direction: column; align-items: flex-start; gap: .6rem;
      margin-top: 2.4rem; padding-top: 2rem; border-top: 1px solid var(--divider);
    }}
    .qr-img {{
      width: 7.6rem; height: 7.6rem; display: block;
      border: 2px solid var(--divider); border-radius: 4px; padding: 2px;
      background: var(--bg);
    }}
    .qr-label {{ font-size: .95rem; color: var(--text-ter); font-style: italic; }}

    #progress-bar {{
      position: absolute; bottom: 0; left: 0;
      height: 3px; width: 0%; background: var(--accent); opacity: .6;
    }}
  </style>
</head>
<body>
<div id="stage">
  {SLIDES}
  <div id="progress-bar"></div>
</div>
<script>
(function(){{
  "use strict";
  var FADE   = {FADE};
  var slides = Array.from(document.querySelectorAll(".slide"));
  var bar    = document.getElementById("progress-bar");
  if (!slides.length) return;
  var current = 0;
  var timer   = null;
  function getDuration(slide){{ return (parseFloat(slide.dataset.duration)||8)*1000; }}
  function showSlide(idx){{
    slides[current].classList.remove("active");
    setTimeout(function(){{
      slides[idx].classList.add("active");
      current = idx;
      startProgress(getDuration(slides[idx]));
    }}, FADE);
  }}
  function startProgress(duration){{
    bar.style.transition="none"; bar.style.width="0%";
    bar.getBoundingClientRect();
    bar.style.transition="width "+duration+"ms linear"; bar.style.width="100%";
    clearTimeout(timer);
    timer=setTimeout(function(){{ showSlide((current+1)%slides.length); }}, duration);
  }}
  slides[0].classList.add("active");
  startProgress(getDuration(slides[0]));
  var paused=false;
  document.addEventListener("click",function(){{
    if(paused){{ paused=false; startProgress(getDuration(slides[current])); }}
    else{{ paused=true; clearTimeout(timer); bar.style.transition="none"; }}
  }});
  document.addEventListener("keydown",function(e){{
    if(e.key==="ArrowRight"||e.key===" "){{ clearTimeout(timer); showSlide((current+1)%slides.length); }}
    else if(e.key==="ArrowLeft"){{ clearTimeout(timer); showSlide((current-1+slides.length)%slides.length); }}
  }});
}})();
</script>
</body>
</html>""".format(
        BG=BG, BG_ELEV=BG_ELEV, TEXT_PRI=TEXT_PRI, TEXT_SEC=TEXT_SEC,
        TEXT_TER=TEXT_TER, DIVIDER=DIVIDER, ACCENT=ACCENT, ACCENT_SOFT=ACCENT_SOFT,
        FADE=FADE_DURATION_MS,
        SLIDES=slides_html,
    )


# --- Build principale --------------------------------------------------------

def build(output_path):
    print("Idea Immobiliare - Generazione Slideshow TV\n")

    sections = scan_annunci(ANNUNCI_DIR)
    if not sections:
        print("WARNING  Nessun annuncio trovato. Controlla la struttura di annunci/.")
        sys.exit(1)

    total = sum(len(s["annunci"]) for s in sections)
    print("  {} annunci in {} sezioni\n".format(total, len(sections)))

    logo_b64 = img_to_b64(LOGO_PATH)
    if not logo_b64:
        print("  INFO  Logo non trovato ({}) - omesso dalle slide separator.".format(LOGO_PATH))

    qr_cache = {}
    slides_html = ""
    slide_count  = 0

    for section in sections:
        tipo   = section["tipo"]
        comune = section["comune"]
        n      = len(section["annunci"])
        print("  > {}/{}  ({} annunci)".format(tipo.capitalize(), comune, n))

        slides_html += build_separator_slide(section, logo_b64)
        slide_count += 1

        for ann in section["annunci"]:
            slides_html += build_listing_slide(ann, section, qr_cache)
            slide_count += 1

    print("\n  {} slide generate  ({} QR code)".format(slide_count, len(qr_cache)))

    html = build_html(slides_html)
    output_path.write_text(html, encoding="utf-8")
    size_kb = output_path.stat().st_size // 1024
    print("\nSlideshow salvato: {}  ({} KB)".format(output_path, size_kb))
    print("Aprilo nel browser e usa HDMI per proiettarlo in TV.")
    print("<- -> per navigare | Spazio/clic per pausa\n")


# --- Entry point -------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Genera slideshow.html per la TV di Idea Immobiliare."
    )
    parser.add_argument(
        "--out", type=Path, default=OUTPUT_FILE,
        help="Percorso file di output (default: slideshow.html)",
    )
    args = parser.parse_args()
    build(args.out)
