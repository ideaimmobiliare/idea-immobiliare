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

# ---------------------------------------------------------------------------
# Installa dipendenze mancanti (qrcode)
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
        # Aggiunge site-packages al path se necessario
        import site
        for sp in site.getsitepackages():
            if sp not in sys.path:
                sys.path.insert(0, sp)
        importlib.import_module(import_name)

_ensure("qrcode", "qrcode")
_ensure("Pillow", "PIL")
_ensure("reportlab", "reportlab")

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
LOGO_PATH    = os.path.join(SCRIPT_DIR, "xxl.jpg")

# Contatti agenzia — modificali qui
AGENZIA_NOME      = "Idea Immobiliare"
AGENZIA_TEL       = "+39 0545 000000"
AGENZIA_EMAIL     = "ideaimmobiliare2@gmail.com"
AGENZIA_WEB       = "ideaimmobiliare.github.io"
AGENZIA_INDIRIZZO = "Via Roma 1 – 48022 Lugo (RA)"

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
                # Foto ordinate
                fotos = sorted(
                    os.path.join(ann_dir, f)
                    for f in os.listdir(ann_dir)
                    if f.lower().endswith((".jpg", ".jpeg", ".png"))
                    and f.lower() != "copertina.jpg"
                )
                cop = os.path.join(ann_dir, "copertina.jpg")
                if os.path.isfile(cop):
                    fotos = [cop] + [f for f in fotos if os.path.abspath(f) != os.path.abspath(cop)]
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
        print(f"  [{i:>2}]  {codice:<8}  {listino:<8}  {comune:<18}  {titolo}  {prezzo}")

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
MAR = 13 * mm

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
    c.setFont("Helvetica", fs)
    tw = c.stringWidth(text, "Helvetica", fs)
    bw = tw + px * 2
    bh = fs + py * 2
    _rounded_rect(c, x, y - py, bw, bh, 3, bg)
    c.setFillColor(fg)
    c.drawString(x + px, y + 1, text)
    c.restoreState()
    return bw

def _fit_image_cover(c, img_path, x, y, w, h):
    """Disegna immagine con cover-fit (centra e ritaglia)."""
    import io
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
        c.setFont("Helvetica", 8)
        c.drawCentredString(x + w / 2, y + h / 2, "Foto non disponibile")
        c.restoreState()

def _make_qr_buf(text):
    import io
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=10, border=2)
    qr.add_data(text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1E4E8C", back_color="white")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    buf.seek(0)
    return buf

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
    locali   = meta.get("locali",           "")
    bagni    = meta.get("bagni",            "")
    piano    = meta.get("piano",            "")
    asc      = meta.get("ascensore",        "")
    classe_e = meta.get("classe_energetica","")
    terrazzo = meta.get("terrazzo",         "")
    posto    = meta.get("posto_auto",       "")
    listino  = annuncio["tipo_listino"]
    comune   = annuncio["comune"].title()

    safe = titolo.replace(" ", "_").replace("/", "-")[:40]
    out_path = os.path.join(out_dir, f"{codice}_{safe}.pdf")

    c = rl_canvas.Canvas(out_path, pagesize=A4)
    c.setTitle(f"{titolo} — {AGENZIA_NOME}")
    c.setAuthor(AGENZIA_NOME)

    # --- SFONDO -------------------------------------------------------
    c.setFillColor(C_BG)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    # --- HEADER -------------------------------------------------------
    HDR_H = 21 * mm
    c.setFillColor(C_ACCENT)
    c.rect(0, PAGE_H - HDR_H, PAGE_W, HDR_H, fill=1, stroke=0)

    LOGO_SZ = 13 * mm
    logo_y = PAGE_H - HDR_H + (HDR_H - LOGO_SZ) / 2
    if os.path.isfile(LOGO_PATH):
        c.saveState()
        c.setFillColor(white)
        c.roundRect(MAR - 1, logo_y - 1, LOGO_SZ + 2, LOGO_SZ + 2, 2, fill=1, stroke=0)
        c.drawImage(LOGO_PATH, MAR, logo_y, width=LOGO_SZ, height=LOGO_SZ,
                    preserveAspectRatio=True, mask="auto")
        c.restoreState()
    ag_x = MAR + LOGO_SZ + 4 * mm
    ag_mid = PAGE_H - HDR_H + HDR_H / 2
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(ag_x, ag_mid + 1.5, AGENZIA_NOME.upper())
    c.setFont("Helvetica", 7)
    c.setFillColor(C_ACCENT_LIGHT)
    c.drawString(ag_x, ag_mid - 8, AGENZIA_WEB)

    # Badge VENDITA/AFFITTO
    btxt = "VENDITA" if listino == "vendite" else "AFFITTO"
    c.setFont("Helvetica-Bold", 7.5)
    btw = c.stringWidth(btxt, "Helvetica-Bold", 7.5) + 10
    bth = 12
    bx  = PAGE_W - MAR - btw
    by  = PAGE_H - HDR_H + (HDR_H - bth) / 2
    _rounded_rect(c, bx, by, btw, bth, 3, white, C_ACCENT_LIGHT, 0.6)
    c.setFillColor(C_ACCENT)
    c.drawString(bx + 5, by + 2.5, btxt)

    cur_y = PAGE_H - HDR_H

    # --- FOTO PRINCIPALE ----------------------------------------------
    FOTO_H = 70 * mm
    foto_y = cur_y - FOTO_H

    if annuncio["foto"]:
        _fit_image_cover(c, annuncio["foto"][0], 0, foto_y, PAGE_W, FOTO_H)
    else:
        c.setFillColor(C_BG_ELEV)
        c.rect(0, foto_y, PAGE_W, FOTO_H, fill=1, stroke=0)

    # Overlay sfumato in basso
    c.saveState()
    c.setFillColor(HexColor("#0D1117"))
    c.setFillAlpha(0.5)
    c.rect(0, foto_y, PAGE_W, 22 * mm, fill=1, stroke=0)
    c.restoreState()

    # Codice annuncio sull'overlay
    c.saveState()
    c.setFillColor(white)
    c.setFillAlpha(0.65)
    c.setFont("Helvetica", 7.5)
    c.drawString(MAR, foto_y + 5.5 * mm, codice)
    c.restoreState()

    cur_y = foto_y

    # --- TITOLO -------------------------------------------------------
    P = 4.5 * mm
    cur_y -= P

    # Tipo · Comune
    c.setFont("Helvetica", 7.5)
    c.setFillColor(C_ACCENT)
    tc = f"{tipo.upper()}  ·  {comune.upper()}" if tipo else comune.upper()
    c.drawString(MAR, cur_y - 9, tc)
    cur_y -= 12

    # Titolo
    c.setFont("Helvetica-Bold", 15)
    c.setFillColor(C_TEXT_PRI)
    for ln in textwrap.wrap(titolo, 44):
        c.drawString(MAR, cur_y - 13, ln)
        cur_y -= 16

    # Prezzo
    cur_y -= 1
    c.setFont("Helvetica-Bold", 17)
    c.setFillColor(C_ACCENT)
    c.drawString(MAR, cur_y - 14, prezzo if prezzo else "Prezzo su richiesta")
    cur_y -= 18

    # Linea
    cur_y -= 2
    c.setStrokeColor(C_DIVIDER)
    c.setLineWidth(0.5)
    c.line(MAR, cur_y, PAGE_W - MAR, cur_y)
    cur_y -= 3

    # --- GRIGLIA DATI -------------------------------------------------
    GRID_H = 15 * mm
    grid_y = cur_y - GRID_H

    c.setFillColor(C_BG_ELEV)
    c.rect(MAR, grid_y, PAGE_W - 2 * MAR, GRID_H, fill=1, stroke=0)

    items = [("MQ", mq), ("LOCALI", locali), ("BAGNI", bagni),
             ("PIANO", piano), ("CLASSE E.", classe_e), ("ASCENS.", asc.upper() if asc else "")]
    items = [(l, v) for l, v in items if v]

    if items:
        cw = (PAGE_W - 2 * MAR) / len(items)
        for i, (lbl, val) in enumerate(items):
            cx = MAR + cw * i + cw / 2
            c.setFont("Helvetica-Bold", 10)
            c.setFillColor(C_TEXT_PRI)
            c.drawCentredString(cx, grid_y + GRID_H / 2 + 1.5, val)
            c.setFont("Helvetica", 6)
            c.setFillColor(C_TEXT_TER)
            c.drawCentredString(cx, grid_y + 3, lbl)
            if i < len(items) - 1:
                c.setStrokeColor(C_DIVIDER)
                c.setLineWidth(0.3)
                c.line(MAR + cw * (i + 1), grid_y + 3,
                       MAR + cw * (i + 1), grid_y + GRID_H - 3)

    cur_y = grid_y - 2

    # Badges facoltativi
    badges = []
    if terrazzo and terrazzo.lower() in ("sì", "si"):
        badges.append("Terrazzo")
    if posto and posto.lower() in ("sì", "si"):
        badges.append("Posto auto")
    if badges:
        cur_y -= 4
        bx_ = MAR
        for b in badges:
            bx_ += _badge(c, bx_, cur_y - 7, b) + 4
        cur_y -= 13

    # Linea
    cur_y -= 4
    c.setStrokeColor(C_DIVIDER)
    c.setLineWidth(0.5)
    c.line(MAR, cur_y, PAGE_W - MAR, cur_y)
    cur_y -= 4

    # --- DESCRIZIONE --------------------------------------------------
    FOOTER_RSV = 31 * mm
    if desc:
        avail_h = cur_y - FOOTER_RSV - 6 * mm
        max_lines = max(2, int(avail_h / 11.5))
        wrapped = textwrap.wrap(desc, 68)
        if len(wrapped) > max_lines:
            wrapped = wrapped[:max_lines - 1]
            last = wrapped[-1]
            if len(last) > 65:
                last = last[:64]
            wrapped[-1] = last + "…"
        c.setFont("Helvetica", 8.5)
        c.setFillColor(C_TEXT_SEC)
        for i, ln in enumerate(wrapped):
            c.drawString(MAR, cur_y - 10 - i * 11.5, ln)
        cur_y = cur_y - 10 - len(wrapped) * 11.5 - 3

    # --- MINIATURE EXTRA (max 3) --------------------------------------
    MINI_H = 17 * mm
    extra = annuncio["foto"][1:4]
    if extra and cur_y - FOOTER_RSV > MINI_H + 4:
        cur_y -= 3
        gap  = 2 * mm
        mini_w = (PAGE_W - 2 * MAR - gap * (len(extra) - 1)) / len(extra)
        for j, fp in enumerate(extra):
            mx = MAR + (mini_w + gap) * j
            my = cur_y - MINI_H
            _fit_image_cover(c, fp, mx, my, mini_w, MINI_H)
            c.saveState()
            c.setStrokeColor(C_DIVIDER)
            c.setLineWidth(0.3)
            c.rect(mx, my, mini_w, MINI_H, fill=0, stroke=1)
            c.restoreState()
        cur_y = cur_y - MINI_H - 3

    # --- FOOTER -------------------------------------------------------
    FTR_H = 27 * mm
    ftr_y = MAR * 0.7

    c.setFillColor(C_ACCENT)
    c.rect(0, ftr_y, PAGE_W, FTR_H, fill=1, stroke=0)

    # QR code
    QR_SZ = 19 * mm
    qr_x = PAGE_W - MAR - QR_SZ
    qr_y = ftr_y + (FTR_H - QR_SZ) / 2
    try:
        qr_buf = _make_qr_buf(f"Rif. {codice} — {AGENZIA_WEB}")
        c.saveState()
        c.setFillColor(white)
        c.roundRect(qr_x - 2, qr_y - 2, QR_SZ + 4, QR_SZ + 4, 2, fill=1, stroke=0)
        c.drawImage(ImageReader(qr_buf), qr_x, qr_y, width=QR_SZ, height=QR_SZ)
        c.restoreState()
    except Exception:
        pass

    # Contatti
    fc_x = MAR
    fc_top = ftr_y + FTR_H - 2 * mm
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(fc_x, fc_top - 10, AGENZIA_NOME.upper())
    c.setFont("Helvetica", 7.5)
    c.setFillColor(C_ACCENT_LIGHT)
    c.drawString(fc_x, fc_top - 17, AGENZIA_TEL)
    c.drawString(fc_x, fc_top - 23.5, AGENZIA_EMAIL)
    c.drawString(fc_x, fc_top - 30, AGENZIA_INDIRIZZO)

    # Rif. codice in basso a sinistra
    c.setFillColor(HexColor("#7A9CC4"))
    c.setFont("Helvetica", 6.5)
    c.drawString(fc_x, ftr_y + 2, f"Rif. {codice}")

    c.save()
    return out_path

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    os.makedirs(STAMPA_DIR, exist_ok=True)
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
            print(f"  ✗  Errore: {e}")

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
