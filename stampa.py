#!/usr/bin/env python3
"""
stampa.py — Genera locandine PDF per gli annunci di Idea Immobiliare.

Utilizzo:
    python3 stampa.py

Lo script scansiona la cartella annunci/, mostra la lista degli annunci
disponibili e chiede quali generare. I PDF vengono salvati in _stampa/.
"""

import os
import sys
import subprocess
import textwrap
import importlib
import unicodedata
import re

# ---------------------------------------------------------------------------
# Installa dipendenze mancanti
# ---------------------------------------------------------------------------
def _ensure(pkg, import_name=None):
    import_name = import_name or pkg
    try:
        importlib.import_module(import_name)
    except ImportError:
        print(f"  Installo {pkg}...", flush=True)
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--quiet", pkg]
        )
        importlib.invalidate_caches()
        import site
        for sp in site.getsitepackages():
            if sp not in sys.path:
                sys.path.insert(0, sp)
        importlib.import_module(import_name)

_ensure("qrcode", "qrcode")
_ensure("Pillow", "PIL")
_ensure("reportlab", "reportlab")
_ensure("requests", "requests")

# ---------------------------------------------------------------------------
# Import librerie
# ---------------------------------------------------------------------------
import qrcode
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white, black
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
import io

# ---------------------------------------------------------------------------
# Palette identica al sito
# ---------------------------------------------------------------------------
C_BG          = HexColor("#FAF7F2")
C_BG_ELEV     = HexColor("#F2EFE8")
C_TEXT_PRI    = HexColor("#1A1C22")
C_TEXT_SEC    = HexColor("#6B6E75")
C_TEXT_TER    = HexColor("#9A968E")
C_DIVIDER     = HexColor("#E6E4DF")
C_ACCENT      = HexColor("#1E4E8C")
C_ACCENT_SOFT = HexColor("#EAF0F9")
C_ACCENT_LIGHT= HexColor("#A8C8E8")

# ---------------------------------------------------------------------------
# Percorsi base
# ---------------------------------------------------------------------------
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
ANNUNCI_DIR  = os.path.join(SCRIPT_DIR, "annunci")
STAMPA_DIR   = os.path.join(SCRIPT_DIR, "_stampa")
LOGO_PATH    = os.path.join(SCRIPT_DIR, "logo.png")
FONTS_DIR    = os.path.join(SCRIPT_DIR, "_fonts")

# Contatti agenzia
AGENZIA_NOME      = "Idea Immobiliare"
AGENZIA_TEL       = "0545 27367"
AGENZIA_MOBILE    = "335 812 7996"
AGENZIA_EMAIL     = "ideaimmobiliare2@gmail.com"
AGENZIA_WEB       = "ideaimmobiliare.github.io/idea-immobiliare"
AGENZIA_INDIRIZZO = "Via Alberto Acquacalda 6/6, 48022 Lugo (RA)"
AGENZIA_ORARI     = "Lun-Ven 9:00-13:00 / 15:00-19:00  ·  Sab 9:00-13:00"

# URL base del sito (senza slash finale)
SITE_BASE_URL = "https://ideaimmobiliare.github.io/idea-immobiliare"

# ---------------------------------------------------------------------------
# Font — Inter con fallback Helvetica
# ---------------------------------------------------------------------------
FONT_REGULAR = "Helvetica"
FONT_BOLD    = "Helvetica-Bold"
FONT_LOADED  = False

INTER_URLS = {
    "Inter-Regular": "https://github.com/rsms/inter/releases/download/v4.0/Inter-Regular.ttf",
    "Inter-Bold":    "https://github.com/rsms/inter/releases/download/v4.0/Inter-Bold.ttf",
    "Inter-Medium":  "https://github.com/rsms/inter/releases/download/v4.0/Inter-Medium.ttf",
}

def _load_fonts():
    global FONT_REGULAR, FONT_BOLD, FONT_LOADED
    if FONT_LOADED:
        return
    os.makedirs(FONTS_DIR, exist_ok=True)
    try:
        import requests
        all_ok = True
        for name, url in INTER_URLS.items():
            dest = os.path.join(FONTS_DIR, f"{name}.ttf")
            if not os.path.isfile(dest):
                print(f"  Download font {name}...", flush=True)
                r = requests.get(url, timeout=15)
                if r.status_code == 200:
                    with open(dest, "wb") as f:
                        f.write(r.content)
                else:
                    all_ok = False
                    break
        if all_ok:
            for name in INTER_URLS:
                path = os.path.join(FONTS_DIR, f"{name}.ttf")
                if os.path.isfile(path):
                    pdfmetrics.registerFont(TTFont(name, path))
            FONT_REGULAR = "Inter-Regular"
            FONT_BOLD    = "Inter-Bold"
            print("  Font Inter caricato ✓", flush=True)
        else:
            print("  Font Inter non disponibile, uso Helvetica.", flush=True)
    except Exception as e:
        print(f"  Font Inter non disponibile ({e}), uso Helvetica.", flush=True)
    FONT_LOADED = True

# ---------------------------------------------------------------------------
# Slug URL (identico a build.py)
# ---------------------------------------------------------------------------
def _slugify(text):
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text.lower())
    text = re.sub(r"[-\s]+", "-", text).strip("-")
    return text or "annuncio"

def _build_annuncio_url(annuncio, meta):
    """Costruisce URL diretto all'annuncio sul sito."""
    tipo       = annuncio["tipo_listino"]          # "vendite" / "affitti"
    comune_raw = annuncio["comune"]
    comune_slug = _slugify(comune_raw)
    # Il titolo della cartella è il nome della sotto-cartella dell'annuncio
    cartella_name = os.path.basename(annuncio["cartella"])
    ann_slug = _slugify(cartella_name)
    return f"{SITE_BASE_URL}/{tipo}/{comune_slug}/{ann_slug}/index.html"

# ---------------------------------------------------------------------------
# Lettura info.txt
# ---------------------------------------------------------------------------
def _parse_info(path):
    meta = {}
    desc_lines = []
    in_desc = False
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.strip() == "---":
                in_desc = True
                continue
            if in_desc:
                desc_lines.append(line)
            else:
                if ":" in line:
                    k, _, v = line.partition(":")
                    meta[k.strip()] = v.strip()
    return meta, "\n".join(desc_lines).strip()

# ---------------------------------------------------------------------------
# Scansione annunci
# ---------------------------------------------------------------------------
def _scan_annunci():
    annunci = []
    for listino in ("vendite", "affitti"):
        listino_dir = os.path.join(ANNUNCI_DIR, listino)
        if not os.path.isdir(listino_dir):
            continue
        for comune in sorted(os.listdir(listino_dir)):
            comune_dir = os.path.join(listino_dir, comune)
            if not os.path.isdir(comune_dir):
                continue
            for annuncio in sorted(os.listdir(comune_dir)):
                ann_dir = os.path.join(comune_dir, annuncio)
                info_path = os.path.join(ann_dir, "info.txt")
                if not os.path.isfile(info_path):
                    continue
                fotos = sorted(
                    os.path.join(ann_dir, f)
                    for f in os.listdir(ann_dir)
                    if f.lower().endswith((".jpg", ".jpeg", ".png"))
                    and f.lower() not in ("copertina.jpg", "copertina.jpeg", "copertina.png")
                )
                annunci.append({
                    "tipo_listino": listino,
                    "comune": comune,
                    "cartella": ann_dir,
                    "info_path": info_path,
                    "foto": fotos,
                })
    return annunci

# ---------------------------------------------------------------------------
# Selezione interattiva
# ---------------------------------------------------------------------------
def _seleziona(annunci):
    print()
    print("=" * 62)
    print("   IDEA IMMOBILIARE — Generatore locandine PDF")
    print("=" * 62)
    print()
    if not annunci:
        print("  Nessun annuncio trovato in annunci/.")
        sys.exit(0)

    print("  Annunci disponibili:\n")
    for i, a in enumerate(annunci, 1):
        meta, _ = _parse_info(a["info_path"])
        codice  = meta.get("codice", "—")
        titolo  = meta.get("titolo", a["cartella"])
        prezzo  = meta.get("prezzo", "")
        listino = "VENDITA" if a["tipo_listino"] == "vendite" else "AFFITTO"
        comune  = a["comune"].title()
        n_foto  = len(a["foto"])
        foto_warn = f"  ⚠ {n_foto} foto" if n_foto < 3 else ""
        print(f"  [{i:>2}]  {codice:<8}  {listino:<8}  {comune:<18}  {titolo}  {prezzo}{foto_warn}")

    print()
    print("  Digita i numeri degli annunci (es: 1,3  oppure  1 3)")
    print("  Premi INVIO senza scrivere nulla per generarli TUTTI.")
    print()
    raw = input("  Selezione: ").strip()

    if not raw:
        return annunci

    tokens = raw.replace(",", " ").split()
    scelti, errori = [], []
    for t in tokens:
        try:
            n = int(t)
            if 1 <= n <= len(annunci):
                scelti.append(annunci[n - 1])
            else:
                errori.append(t)
        except ValueError:
            errori.append(t)
    if errori:
        print(f"\n  Attenzione: valori ignorati → {', '.join(errori)}")
    if not scelti:
        print("  Nessuna selezione valida. Uscita.")
        sys.exit(0)
    return scelti

# ---------------------------------------------------------------------------
# Utilità disegno
# ---------------------------------------------------------------------------
PAGE_W, PAGE_H = A4
MAR = 11 * mm   # margine sicuro per stampante

def _rounded_rect(c, x, y, w, h, r, fill_color, stroke_color=None, lw=0.4):
    c.saveState()
    c.setFillColor(fill_color)
    if stroke_color:
        c.setStrokeColor(stroke_color)
        c.setLineWidth(lw)
        c.roundRect(x, y, w, h, r, fill=1, stroke=1)
    else:
        c.roundRect(x, y, w, h, r, fill=1, stroke=0)
    c.restoreState()

def _badge(c, x, y, text, bg=None, fg=None, fs=7.5):
    bg = bg or C_ACCENT_SOFT
    fg = fg or C_ACCENT
    px, py = 5, 2.5
    c.saveState()
    c.setFont(FONT_REGULAR, fs)
    tw = c.stringWidth(text, FONT_REGULAR, fs)
    bw = tw + px * 2
    bh = fs + py * 2
    _rounded_rect(c, x, y - py, bw, bh, 3, bg)
    c.setFillColor(fg)
    c.drawString(x + px, y + 1, text)
    c.restoreState()
    return bw

def _fit_image_cover(c, img_path, x, y, w, h):
    """Disegna immagine con cover-fit (centra e ritaglia)."""
    try:
        img = Image.open(img_path).convert("RGB")
        iw, ih = img.size
        ratio = max(w / iw, h / ih)
        nw, nh = int(iw * ratio), int(ih * ratio)
        img = img.resize((nw, nh), Image.LANCZOS)
        cx, cy = (nw - int(w)) // 2, (nh - int(h)) // 2
        img = img.crop((cx, cy, cx + int(w), cy + int(h)))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=90)
        buf.seek(0)
        c.drawImage(ImageReader(buf), x, y, width=w, height=h)
    except Exception:
        c.saveState()
        c.setFillColor(C_BG_ELEV)
        c.rect(x, y, w, h, fill=1, stroke=0)
        c.setFillColor(C_TEXT_TER)
        c.setFont(FONT_REGULAR, 8)
        c.drawCentredString(x + w / 2, y + h / 2, "Foto non disponibile")
        c.restoreState()

def _make_qr_buf(url):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=10, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1E4E8C", back_color="white")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    buf.seek(0)
    return buf

def _draw_logo(c, x, y, size):
    """Disegna il logo PNG trasparente centrato in un quadrato size×size."""
    if not os.path.isfile(LOGO_PATH):
        return
    try:
        c.drawImage(LOGO_PATH, x, y, width=size, height=size,
                    preserveAspectRatio=True, mask="auto")
    except Exception:
        pass

def _divider(c, y):
    c.saveState()
    c.setStrokeColor(C_DIVIDER)
    c.setLineWidth(0.5)
    c.line(MAR, y, PAGE_W - MAR, y)
    c.restoreState()

# ---------------------------------------------------------------------------
# Generazione PDF
# ---------------------------------------------------------------------------
def _genera_pdf(annuncio, out_dir):
    meta, desc = _parse_info(annuncio["info_path"])

    codice   = meta.get("codice",            "CODICE")
    titolo   = meta.get("titolo",            "Annuncio")
    tipo     = meta.get("tipo",              "")
    prezzo   = meta.get("prezzo",            "")
    mq       = meta.get("mq",               "")
    locali   = meta.get("locali",            meta.get("camere", ""))
    bagni    = meta.get("bagni",             "")
    piano    = meta.get("piano",             "")
    asc      = meta.get("ascensore",         "")
    classe_e = meta.get("classe_energetica", "")
    terrazzo = meta.get("terrazzo",          "")
    posto    = meta.get("posto_auto",        "")
    zona     = meta.get("zona",              "")
    listino  = annuncio["tipo_listino"]
    comune   = annuncio["comune"].title()

    # Avviso foto
    n_foto = len(annuncio["foto"])
    if n_foto < 3:
        print(f"\n  ⚠  Attenzione: solo {n_foto} foto per {codice} — layout adattato.")

    safe = titolo.replace(" ", "_").replace("/", "-")[:40]
    out_path = os.path.join(out_dir, f"{codice}_{safe}.pdf")

    c = rl_canvas.Canvas(out_path, pagesize=A4)
    c.setTitle(f"{titolo} — {AGENZIA_NOME}")
    c.setAuthor(AGENZIA_NOME)

    # --- SFONDO -----------------------------------------------------------
    c.setFillColor(C_BG)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    # --- HEADER (fascia blu sottile) --------------------------------------
    HDR_H  = 13 * mm
    hdr_y  = PAGE_H - HDR_H

    c.setFillColor(C_ACCENT)
    c.rect(0, hdr_y, PAGE_W, HDR_H, fill=1, stroke=0)

    # Logo
    LOGO_SZ = 9 * mm
    logo_y  = hdr_y + (HDR_H - LOGO_SZ) / 2
    _draw_logo(c, MAR, logo_y, LOGO_SZ)

    # Nome agenzia
    ag_x   = MAR + LOGO_SZ + 3 * mm
    ag_mid = hdr_y + HDR_H / 2
    c.setFillColor(white)
    c.setFont(FONT_BOLD, 9.5)
    c.drawString(ag_x, ag_mid + 1.5, AGENZIA_NOME.upper())
    c.setFont(FONT_REGULAR, 6.5)
    c.setFillColor(C_ACCENT_LIGHT)
    c.drawString(ag_x, ag_mid - 7, AGENZIA_WEB)

    # Badge VENDITA/AFFITTO
    btxt = "VENDITA" if listino == "vendite" else "AFFITTO"
    c.setFont(FONT_BOLD, 7)
    btw  = c.stringWidth(btxt, FONT_BOLD, 7) + 10
    bth  = 11
    bx   = PAGE_W - MAR - btw
    by   = hdr_y + (HDR_H - bth) / 2
    _rounded_rect(c, bx, by, btw, bth, 3, white, None)
    c.setFillColor(C_ACCENT)
    c.drawString(bx + 5, by + 2.5, btxt)

    cur_y = hdr_y

    # --- FOTO PRINCIPALE --------------------------------------------------
    FOTO_H = 68 * mm
    foto_y = cur_y - FOTO_H

    if annuncio["foto"]:
        _fit_image_cover(c, annuncio["foto"][0], 0, foto_y, PAGE_W, FOTO_H)
    else:
        c.setFillColor(C_BG_ELEV)
        c.rect(0, foto_y, PAGE_W, FOTO_H, fill=1, stroke=0)
        c.setFillColor(C_TEXT_TER)
        c.setFont(FONT_REGULAR, 9)
        c.drawCentredString(PAGE_W / 2, foto_y + FOTO_H / 2, "Foto non disponibile")

    cur_y = foto_y

    # --- SEZIONE TITOLO ---------------------------------------------------
    cur_y -= 5 * mm

    # Tipo · Zona
    zona_display = zona if zona else comune
    tc = f"{tipo.upper()}  ·  {zona_display.upper()}" if tipo else zona_display.upper()
    c.setFont(FONT_BOLD, 7)
    c.setFillColor(C_ACCENT)
    c.drawString(MAR, cur_y - 8, tc)
    cur_y -= 12

    # Titolo
    c.setFont(FONT_BOLD, 14)
    c.setFillColor(C_TEXT_PRI)
    righe_titolo = textwrap.wrap(titolo, 46)
    for ln in righe_titolo:
        c.drawString(MAR, cur_y - 12, ln)
        cur_y -= 15

    # Prezzo
    cur_y -= 1
    c.setFont(FONT_BOLD, 16)
    c.setFillColor(C_ACCENT)
    c.drawString(MAR, cur_y - 13, prezzo if prezzo else "Prezzo su richiesta")
    cur_y -= 17

    # Divisore
    cur_y -= 3
    _divider(c, cur_y)
    cur_y -= 4

    # --- GRIGLIA DATI -----------------------------------------------------
    GRID_H = 15 * mm
    grid_y = cur_y - GRID_H

    _rounded_rect(c, MAR, grid_y, PAGE_W - 2 * MAR, GRID_H, 4, C_BG_ELEV)

    items = []
    if mq:        items.append(("MQ",         mq))
    if locali:    items.append(("LOCALI",      locali))
    if bagni:     items.append(("BAGNI",       bagni))
    if piano:     items.append(("PIANO",       piano))
    if classe_e:  items.append(("CLASSE EN.",  classe_e))
    if asc:       items.append(("ASCENSORE",   asc.upper()))

    if items:
        cw = (PAGE_W - 2 * MAR) / len(items)
        for i, (lbl, val) in enumerate(items):
            cx = MAR + cw * i + cw / 2
            c.setFont(FONT_BOLD, 10)
            c.setFillColor(C_TEXT_PRI)
            c.drawCentredString(cx, grid_y + GRID_H / 2 + 1.5, val)
            c.setFont(FONT_REGULAR, 6)
            c.setFillColor(C_TEXT_TER)
            c.drawCentredString(cx, grid_y + 3.5, lbl)
            if i < len(items) - 1:
                c.setStrokeColor(C_DIVIDER)
                c.setLineWidth(0.3)
                c.line(MAR + cw * (i + 1), grid_y + 4,
                       MAR + cw * (i + 1), grid_y + GRID_H - 4)

    cur_y = grid_y - 3

    # --- BADGE OPZIONALI --------------------------------------------------
    badges = []
    if terrazzo and terrazzo.lower() in ("sì", "si", "yes"):
        badges.append("Terrazzo")
    if posto and posto.lower() in ("sì", "si", "yes"):
        badges.append("Posto auto")

    if badges:
        cur_y -= 4
        bx_ = MAR
        for b in badges:
            bx_ += _badge(c, bx_, cur_y - 7, b) + 4
        cur_y -= 14

    # Divisore
    cur_y -= 4
    _divider(c, cur_y)
    cur_y -= 5

    # --- DESCRIZIONE ------------------------------------------------------
    # Calcola spazio disponibile: lascia posto a miniature + footer
    MINI_H     = 20 * mm
    FOOTER_H   = 24 * mm
    FOOTER_Y   = MAR * 0.6
    avail_desc = cur_y - FOOTER_Y - FOOTER_H - MINI_H - 8 * mm
    max_lines  = max(2, int(avail_desc / 11))

    if desc:
        wrapped = textwrap.wrap(desc, 70)
        if len(wrapped) > max_lines:
            wrapped = wrapped[:max_lines - 1]
            last = wrapped[-1]
            if len(last) > 68:
                last = last[:67]
            wrapped[-1] = last + "…"
        c.setFont(FONT_REGULAR, 8.5)
        c.setFillColor(C_TEXT_SEC)
        for i, ln in enumerate(wrapped):
            c.drawString(MAR, cur_y - 10 - i * 11, ln)
        cur_y = cur_y - 10 - len(wrapped) * 11 - 4

    # --- MINIATURE (foto 2, 3, 4) ----------------------------------------
    extra = annuncio["foto"][1:4]
    if extra:
        cur_y -= 3
        gap    = 2 * mm
        mini_w = (PAGE_W - 2 * MAR - gap * (len(extra) - 1)) / len(extra)
        mini_y = FOOTER_Y + FOOTER_H + 4 * mm
        for j, fp in enumerate(extra):
            mx = MAR + (mini_w + gap) * j
            _fit_image_cover(c, fp, mx, mini_y, mini_w, MINI_H)
            c.saveState()
            c.setStrokeColor(C_DIVIDER)
            c.setLineWidth(0.3)
            c.rect(mx, mini_y, mini_w, MINI_H, fill=0, stroke=1)
            c.restoreState()

    # --- FOOTER (leggero, testo su sfondo pagina) -------------------------
    # Linea di separazione blu sottile
    footer_top = FOOTER_Y + FOOTER_H
    c.saveState()
    c.setStrokeColor(C_ACCENT)
    c.setLineWidth(0.8)
    c.line(0, footer_top, PAGE_W, footer_top)
    c.restoreState()

    # QR code
    QR_SZ = 18 * mm
    qr_x  = PAGE_W - MAR - QR_SZ
    qr_y  = FOOTER_Y + (FOOTER_H - QR_SZ) / 2
    try:
        qr_url = _build_annuncio_url(annuncio, meta)
        qr_buf = _make_qr_buf(qr_url)
        c.saveState()
        _rounded_rect(c, qr_x - 2, qr_y - 2, QR_SZ + 4, QR_SZ + 4, 2, C_BG_ELEV)
        c.drawImage(ImageReader(qr_buf), qr_x, qr_y, width=QR_SZ, height=QR_SZ)
        c.restoreState()
    except Exception:
        pass

    # Colonna sinistra: logo + nome agenzia
    LOGO_FTR = 10 * mm
    logo_ftr_y = FOOTER_Y + (FOOTER_H - LOGO_FTR) / 2 + 4
    _draw_logo(c, MAR, logo_ftr_y, LOGO_FTR)

    col1_x = MAR + LOGO_FTR + 3 * mm
    top_y  = FOOTER_Y + FOOTER_H - 4 * mm

    c.setFont(FONT_BOLD, 9)
    c.setFillColor(C_TEXT_PRI)
    c.drawString(col1_x, top_y - 9, AGENZIA_NOME.upper())

    c.setFont(FONT_REGULAR, 7)
    c.setFillColor(C_TEXT_SEC)
    c.drawString(col1_x, top_y - 17, f"Tel. {AGENZIA_TEL}  ·  Cell. {AGENZIA_MOBILE}")
    c.drawString(col1_x, top_y - 24.5, AGENZIA_EMAIL)

    # Colonna destra: indirizzo + orari (prima del QR)
    col2_x = PAGE_W / 2 + 2 * mm
    c.setFont(FONT_REGULAR, 7)
    c.setFillColor(C_TEXT_SEC)
    c.drawString(col2_x, top_y - 9,    AGENZIA_INDIRIZZO)
    c.drawString(col2_x, top_y - 17,   AGENZIA_ORARI)

    # Rif. codice in basso a sinistra + URL
    c.setFont(FONT_REGULAR, 6)
    c.setFillColor(C_TEXT_TER)
    c.drawString(MAR, FOOTER_Y + 2.5, f"Rif. {codice}")
    c.drawRightString(PAGE_W - MAR, FOOTER_Y + 2.5, AGENZIA_WEB)

    c.save()
    return out_path

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    os.makedirs(STAMPA_DIR, exist_ok=True)
    print()
    print("  Caricamento font...")
    _load_fonts()
    print()
    print("  Scansione annunci in corso...")
    annunci = _scan_annunci()
    scelti  = _seleziona(annunci)

    print()
    print(f"  Generazione di {len(scelti)} locandina/e...")
    print()

    generati = []
    for ann in scelti:
        meta, _ = _parse_info(ann["info_path"])
        codice  = meta.get("codice", "?")
        titolo  = meta.get("titolo", "Annuncio")
        print(f"  → {codice}  {titolo}...", end="", flush=True)
        try:
            out = _genera_pdf(ann, STAMPA_DIR)
            print(f"  ✓")
            generati.append(out)
        except Exception as e:
            import traceback
            print(f"  ✗  Errore: {e}")
            traceback.print_exc()

    print()
    if generati:
        print(f"  ✅  {len(generati)} PDF pronto/i nella cartella:  _stampa/")
        for g in generati:
            print(f"       {os.path.basename(g)}")
    else:
        print("  Nessun PDF generato.")
    print()

if __name__ == "__main__":
    main()
