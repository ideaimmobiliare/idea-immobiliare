#!/usr/bin/env python3
"""
Idea Immobiliare — Generatore sito statico v2
Legge annunci/, genera docs/index.html (SPA identica al sito live).
"""

import os
import re
import json
import base64
import shutil
import unicodedata
from pathlib import Path
from datetime import datetime

# --- Configurazione ---------------------------------------------------

SITE_TITLE   = "Idea Immobiliare"
SITE_OWNER   = "di Mordini Fabrizio"

CONTACT_ADDRESS = "Via Alberto Acquacalda 6/6, 48022 Lugo (RA)"
CONTACT_EMAIL   = "ideaimmobiliare2@gmail.com"
CONTACT_PHONE   = "0545 27367"
CONTACT_MOBILE  = "335 812 7996"
CONTACT_HOURS   = "Lun-Ven 9:00-13:00 / 15:00-19:00 · Sab 9:00-13:00"

# Coordinate centro ufficio (per mappa Info)
OFFICE_COORDS = [44.4229, 11.9048]

# Coordinate fallback per comune-slug -> [lat, lng]
COMUNI_COORDS = {
    "lugo":          [44.4208, 11.9103],
    "bagnacavallo":  [44.4139, 11.9722],
    "cotignola":     [44.3869, 11.9400],
    "fusignano":     [44.4692, 11.9556],
    "alfonsine":     [44.5033, 12.0394],
    "massa-lombarda":[44.4367, 11.8217],
    "russi":         [44.3833, 12.0333],
    "faenza":        [44.2847, 11.8822],
    "ravenna":       [44.4175, 12.1983],
}

# Nome visualizzato per comune-slug
COMUNI_NOMI = {
    "lugo":          "Lugo",
    "bagnacavallo":  "Bagnacavallo",
    "cotignola":     "Cotignola",
    "fusignano":     "Fusignano",
    "alfonsine":     "Alfonsine",
    "massa-lombarda":"Massa Lombarda",
    "russi":         "Russi",
    "faenza":        "Faenza",
    "ravenna":       "Ravenna",
}

ANNUNCI_DIR  = Path("annunci")
OUTPUT_DIR   = Path("docs")
ASSETS_DIR   = Path("assets")
IMAGE_EXTS   = {'.jpg', '.jpeg', '.png', '.webp'}
RAGGIO_DEFAULT = 300


# --- Utilita' generali ------------------------------------------------

def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text.lower())
    text = re.sub(r"[-\s]+", "-", text).strip("-")
    return text or "senza-titolo"


def title_case_it(text: str) -> str:
    minuscoli = {"di", "del", "della", "dei", "degli", "delle",
                 "da", "in", "con", "su", "per", "tra", "fra",
                 "a", "al", "e"}
    parole = text.replace("-", " ").split()
    out = []
    for i, p in enumerate(parole):
        out.append(p.capitalize() if i == 0 or p not in minuscoli else p)
    return " ".join(out)


def comune_nome(slug: str) -> str:
    return COMUNI_NOMI.get(slug, title_case_it(slug))


def parse_bool(value: str) -> bool:
    if value is None:
        return None
    return value.strip().lower() in {"si", "s\xec", "s", "yes", "true", "1"}


def parse_int(value: str) -> int:
    if not value:
        return None
    nums = re.findall(r"\d+", value)
    return int(nums[0]) if nums else None


def parse_float(value: str) -> float:
    if not value:
        return None
    value = value.replace(",", ".")
    nums = re.findall(r"[\d.]+", value)
    try:
        return float(nums[0]) if nums else None
    except ValueError:
        return None


def parse_prezzo_num(prezzo_str: str) -> int:
    if not prezzo_str:
        return None
    cleaned = re.sub(r"[/\s]", "", prezzo_str)
    cleaned = re.sub(r"mese|month|anno|year", "", cleaned, flags=re.I)
    cleaned = cleaned.replace("€", "").replace(".", "").replace(",", "").strip()
    nums = re.findall(r"\d+", cleaned)
    try:
        return int(nums[0]) if nums else None
    except (ValueError, IndexError):
        return None


def logo_base64(path: Path) -> str:
    if not path.exists():
        return ""
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    ext  = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    return f"data:{mime};base64,{data}"


# --- Parser info.txt --------------------------------------------------

CAMPI_INFO = {
    "codice", "titolo", "tipo", "prezzo", "mq", "locali", "camere",
    "bagni", "piano", "ascensore", "classe_energetica", "giardino",
    "terrazzo", "posto_auto", "arredato", "indirizzo", "zona",
    "lat", "lng", "raggio_zona",
}

def parse_info_txt(filepath: Path, errors: list) -> dict:
    try:
        try:
            content = filepath.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            content = filepath.read_text(encoding="latin-1")
    except Exception as e:
        errors.append(f"Impossibile leggere {filepath}: {e}")
        return None

    parts = re.split(r"^---\s*$", content, maxsplit=1, flags=re.MULTILINE)
    header = parts[0]
    body   = parts[1].strip() if len(parts) > 1 else ""

    fields = {k: None for k in CAMPI_INFO}
    fields["descrizione"] = body

    for line in header.strip().splitlines():
        line = line.strip()
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key = key.strip().lower().replace(" ", "_")
        val = val.strip()
        if key in fields:
            fields[key] = val if val else None

    return fields


# --- Scansione cartelle -----------------------------------------------

def folder_mtime(folder: Path) -> float:
    latest = 0.0
    for f in folder.iterdir():
        if f.is_file():
            t = f.stat().st_mtime
            if t > latest:
                latest = t
    return latest


def find_copertina(directory: Path) -> Path:
    for name in ["copertina", "Copertina", "COPERTINA"]:
        for ext in [".jpg", ".jpeg", ".png", ".webp"]:
            c = directory / f"{name}{ext}"
            if c.exists():
                return c
    return None


def scan_annunci() -> tuple:
    """
    Ritorna (immobili, comuni_info, errors).
    comuni_info: dict slug -> {nome, copertina_path, scopi_presenti}
    """
    errors   = []
    immobili = []
    # slug -> {nome, copertina_vendite, copertina_affitti, copertine}
    comuni_info: dict = {}

    # Set per verificare codici duplicati
    codici_visti: set = set()

    if not ANNUNCI_DIR.exists():
        errors.append(f"Cartella '{ANNUNCI_DIR}' non trovata.")
        return immobili, {}, errors

    # contatori per ID auto (per scopo + comune)
    contatori: dict = {"vendita": {}, "affitto": {}}

    for scopo_dir_name in ["vendite", "affitti"]:
        scopo = "vendita" if scopo_dir_name == "vendite" else "affitto"
        tipo_dir = ANNUNCI_DIR / scopo_dir_name
        if not tipo_dir.exists():
            continue

        for comune_dir in sorted(tipo_dir.iterdir()):
            if not comune_dir.is_dir():
                continue

            comune_slug = slugify(comune_dir.name)

            # Inizializza info comune
            if comune_slug not in comuni_info:
                comuni_info[comune_slug] = {
                    "nome": comune_nome(comune_slug),
                    "copertina_vendite": None,
                    "copertina_affitti": None,
                }

            # Copertina del comune per questo scopo
            cop = find_copertina(comune_dir)
            if cop:
                key = f"copertina_{scopo_dir_name}"
                comuni_info[comune_slug][key] = cop

            for ann_dir in sorted(comune_dir.iterdir()):
                if not ann_dir.is_dir():
                    continue

                ann_name = ann_dir.name
                info_file = ann_dir / "info.txt"

                if not info_file.exists():
                    errors.append(
                        f"'{ann_name}' ({scopo_dir_name}/{comune_dir.name})"
                        f" - info.txt mancante, annuncio ignorato."
                    )
                    continue

                f = parse_info_txt(info_file, errors)
                if f is None:
                    continue

                # Validazione campi obbligatori
                if not f.get("prezzo"):
                    errors.append(
                        f"'{ann_name}' ({scopo_dir_name}/{comune_dir.name})"
                        f" - campo 'prezzo' mancante."
                    )
                if not f.get("mq"):
                    errors.append(
                        f"'{ann_name}' ({scopo_dir_name}/{comune_dir.name})"
                        f" - campo 'mq' mancante."
                    )

                # Immagini (escluse copertina.*)
                images = sorted(
                    p for p in ann_dir.iterdir()
                    if p.is_file()
                    and p.suffix.lower() in IMAGE_EXTS
                    and not p.stem.lower().startswith("copertina")
                )
                if not images:
                    errors.append(
                        f"'{ann_name}' ({scopo_dir_name}/{comune_dir.name})"
                        f" - nessuna immagine trovata."
                    )

                # Codice / ID
                codice = (f.get("codice") or "").strip()
                if not codice:
                    # genera automatico: ILV001
                    prefisso_scopo = "V" if scopo == "vendita" else "A"
                    prefisso = f"I{comune_slug[0].upper()}{prefisso_scopo}"
                    n = contatori[scopo].get(comune_slug, 0) + 1
                    contatori[scopo][comune_slug] = n
                    codice = f"{prefisso}{n:03d}"
                    errors.append(
                        f"'{ann_name}' ({scopo_dir_name}/{comune_dir.name})"
                        f" - 'codice' mancante, assegnato automaticamente: {codice}"
                    )

                # FIX 1: controlla duplicati
                if codice in codici_visti:
                    # disambigua aggiungendo suffisso scopo
                    codice_orig = codice
                    suffix = "V" if scopo == "vendita" else "A"
                    codice = f"{codice}-{suffix}"
                    errors.append(
                        f"'{ann_name}' ({scopo_dir_name}/{comune_dir.name})"
                        f" - codice '{codice_orig}' duplicato! Rinominato in '{codice}'."
                        f" Assegna codici univoci negli info.txt."
                    )
                codici_visti.add(codice)

                ann_id = codice

                # Titolo e zona
                titolo = f.get("titolo") or ann_name
                zona   = f.get("zona") or ann_name

                # Coordinate
                lat = parse_float(f.get("lat") or "")
                lng = parse_float(f.get("lng") or "")
                coords = [lat, lng] if (lat and lng) else None

                # Path immagini relativi a docs/
                ann_slug   = slugify(ann_name)
                img_prefix = f"img/{scopo_dir_name}/{comune_slug}/{ann_slug}"
                foto_paths = [f"{img_prefix}/{img.name}" for img in images]

                # Oggetto JS
                imm = {
                    "id":         ann_id,
                    "codice":     codice,
                    "scopo":      scopo,
                    "comune":     comune_slug,
                    "zona":       zona,
                    "titolo":     titolo,
                    "tipo":       f.get("tipo") or "Immobile",
                    "prezzo":     parse_prezzo_num(f.get("prezzo") or ""),
                    "prezzoTxt":  (f.get("prezzo") or "").strip(),
                    "superficie": parse_int(f.get("mq") or ""),
                    "locali":     parse_int(f.get("locali") or "") or parse_int(f.get("camere") or ""),
                    "camere":     parse_int(f.get("camere") or "") or parse_int(f.get("locali") or ""),
                    "bagni":      parse_int(f.get("bagni") or ""),
                    "piano":      f.get("piano"),
                    "classe":     f.get("classe_energetica"),
                    "descrizione":f.get("descrizione") or "",
                    "foto":       foto_paths,
                    "mtime":      folder_mtime(ann_dir),
                }

                if coords:
                    imm["coords"] = coords

                raggio = parse_int(f.get("raggio_zona") or "")
                if raggio:
                    imm["raggioZona"] = raggio

                for campo_py, campo_js in [
                    ("ascensore",  "ascensore"),
                    ("giardino",   "giardino"),
                    ("terrazzo",   "terrazzo"),
                    ("posto_auto", "postoAuto"),
                    ("arredato",   "arredato"),
                ]:
                    raw = f.get(campo_py)
                    if raw is not None:
                        imm[campo_js] = parse_bool(raw)

                imm["_source"]   = str(ann_dir)
                imm["_images"]   = images
                imm["_ann_slug"] = ann_slug
                imm["_tipo_dir"] = scopo_dir_name

                immobili.append(imm)

    # Ordine stabile: piu' recenti prima
    immobili.sort(key=lambda x: x["mtime"], reverse=True)

    return immobili, comuni_info, errors


# --- Costruzione dati JS ----------------------------------------------

def build_comuni_js(comuni_info: dict) -> str:
    """Genera const COMUNI = [...] con i comuni trovati.
    Aggiunge imgVendite e imgAffitti per le copertine dei comuni.
    """
    items = []
    for slug, info in comuni_info.items():
        nome = info["nome"]
        # Path copertine relativi a docs/
        img_v = None
        img_a = None
        cop_v = info.get("copertina_vendite")
        cop_a = info.get("copertina_affitti")
        if cop_v:
            img_v = f"img/copertine/{slug}-vendite{cop_v.suffix.lower()}"
        if cop_a:
            img_a = f"img/copertine/{slug}-affitti{cop_a.suffix.lower()}"
        obj = {
            "slug": slug,
            "nome": nome,
            "sub": "",
            "imgVendite": img_v,
            "imgAffitti": img_a,
        }
        items.append("  " + json.dumps(obj, ensure_ascii=False))
    return "const COMUNI = [\n" + ",\n".join(items) + "\n];"


def build_coords_js(comuni_info: dict) -> str:
    """Genera const COORDS = {...}."""
    pairs = []
    for slug in comuni_info:
        coords = COMUNI_COORDS.get(slug, [44.42, 11.91])
        pairs.append(f"  {json.dumps(slug)}: {json.dumps(coords)}")
    return "const COORDS = {\n" + ",\n".join(pairs) + "\n};"


def build_immobili_js(immobili: list) -> str:
    """Genera const IMMOBILI = [...]."""
    items = []
    for imm in immobili:
        pub = {k: v for k, v in imm.items() if not k.startswith("_")}
        pub.pop("mtime", None)
        items.append("  " + json.dumps(pub, ensure_ascii=False))
    return "const IMMOBILI = [\n" + ",\n".join(items) + "\n];"


def build_office_js() -> str:
    return (
        f"const OFFICE = {{\n"
        f"  indirizzo: {json.dumps(CONTACT_ADDRESS)},\n"
        f"  coords: {json.dumps(OFFICE_COORDS)}\n"
        f"}};"
    )


# --- Template HTML ----------------------------------------------------

TEMPLATE_FILE = Path("template.html")

def load_template() -> str:
    if not TEMPLATE_FILE.exists():
        raise FileNotFoundError(
            f"'{TEMPLATE_FILE}' non trovato. "
            f"Esegui: python build.py --make-template"
        )
    return TEMPLATE_FILE.read_text(encoding="utf-8")


def inject(template: str, logo_b64: str, immobili: list, comuni_info: dict) -> str:
    build_time = datetime.now().strftime("%d/%m/%Y %H:%M")

    replacements = {
        "<!--BUILD:LOGO_B64-->":         logo_b64,
        "<!--BUILD:COMUNI-->":           build_comuni_js(comuni_info),
        "<!--BUILD:COORDS-->":           build_coords_js(comuni_info),
        "<!--BUILD:OFFICE-->":           build_office_js(),
        "<!--BUILD:IMMOBILI-->":         build_immobili_js(immobili),
        "<!--BUILD:CONTACT_EMAIL-->":    CONTACT_EMAIL,
        "<!--BUILD:CONTACT_PHONE-->":    CONTACT_PHONE,
        "<!--BUILD:CONTACT_MOBILE-->":   CONTACT_MOBILE,
        "<!--BUILD:CONTACT_ADDRESS-->":  CONTACT_ADDRESS,
        "<!--BUILD:CONTACT_HOURS-->":    CONTACT_HOURS,
        "<!--BUILD:BUILD_TIME-->":       build_time,
    }

    result = template
    for placeholder, value in replacements.items():
        result = result.replace(placeholder, value)
    return result


# --- Creazione template da index.html live ----------------------------

def make_template(source: Path = OUTPUT_DIR / "index.html") -> None:
    """
    Legge il docs/index.html live e lo converte in template.html.
    Da eseguire una sola volta: python build.py --make-template
    """
    if not source.exists():
        print(f"[ERR] '{source}' non trovato.")
        return

    html = source.read_text(encoding="utf-8")

    # Logo
    html = re.sub(
        r'(const LOGO_B64 = )"data:[^"]*"',
        r'\1"<!--BUILD:LOGO_B64-->"',
        html
    )

    # Blocchi const
    html = re.sub(r"const COMUNI = \[[\s\S]*?\];", "<!--BUILD:COMUNI-->", html)
    html = re.sub(r"const COORDS = \{[\s\S]*?\};", "<!--BUILD:COORDS-->", html)
    html = re.sub(r"const OFFICE = \{[\s\S]*?\};", "<!--BUILD:OFFICE-->", html)
    html = re.sub(r"const IMMOBILI = \[[\s\S]*?\n\];", "<!--BUILD:IMMOBILI-->", html)

    # Contatti inline
    html = html.replace("ideaimmobiliare2@gmail.com", "<!--BUILD:CONTACT_EMAIL-->")
    html = html.replace("+390545273670", "<!--BUILD:CONTACT_PHONE_RAW-->")
    html = html.replace("0545 27367",    "<!--BUILD:CONTACT_PHONE-->")
    html = html.replace("+393358127996", "<!--BUILD:CONTACT_MOBILE_RAW-->")
    html = html.replace("335 812 7996",  "<!--BUILD:CONTACT_MOBILE-->")
    html = html.replace(
        "Via Alberto Acquacalda 6/6, 48022 Lugo (RA)",
        "<!--BUILD:CONTACT_ADDRESS-->"
    )
    html = html.replace(
        "Via A. Acquacalda 6/6, 48022 Lugo (RA)",
        "<!--BUILD:CONTACT_ADDRESS-->"
    )

    # Timestamp
    html = html.replace(
        "</body>",
        "<!-- generato il <!--BUILD:BUILD_TIME--> -->\n</body>"
    )

    TEMPLATE_FILE.write_text(html, encoding="utf-8")
    print(f"[OK] Template creato: '{TEMPLATE_FILE}'")


# --- Copia immagini ---------------------------------------------------

def copy_images(immobili: list, comuni_info: dict) -> None:
    """
    Copia le immagini degli annunci in docs/img/scopo/comune/slug/
    FIX 2: copia anche le copertine dei comuni in docs/img/copertine/
    Sovrascrive i file esistenti; non cancella quelli rimossi (evita rmtree).
    """
    # Immagini degli annunci
    for imm in immobili:
        images   = imm.get("_images", [])
        tipo_dir = imm.get("_tipo_dir", "")
        ann_slug = imm.get("_ann_slug", "")
        dest_dir = OUTPUT_DIR / "img" / tipo_dir / imm["comune"] / ann_slug
        dest_dir.mkdir(parents=True, exist_ok=True)
        for img in images:
            shutil.copy2(img, dest_dir / img.name)

    # FIX 2: copertine dei comuni
    cov_dir = OUTPUT_DIR / "img" / "copertine"
    cov_dir.mkdir(parents=True, exist_ok=True)
    for slug, info in comuni_info.items():
        for key in ("copertina_vendite", "copertina_affitti"):
            cop_path = info.get(key)
            if cop_path:
                scopo_label = key.replace("copertina_", "")
                dest_name = f"{slug}-{scopo_label}{cop_path.suffix.lower()}"
                shutil.copy2(cop_path, cov_dir / dest_name)


# --- Build principale -------------------------------------------------

def build() -> None:
    print("Idea Immobiliare - Generazione sito v2\n")

    try:
        template = load_template()
    except FileNotFoundError as e:
        print(f"[ERR] {e}")
        return

    # Logo base64
    logo_path = ASSETS_DIR / "logo.jpg"
    logo_b64  = logo_base64(logo_path)
    if not logo_b64:
        print(f"[AVV] Logo non trovato in '{logo_path}' - sara' assente nel sito.")

    # Scansione annunci
    immobili, comuni_info, errors = scan_annunci()
    total = len(immobili)
    print(f"Trovati: {total} annunci in {len(comuni_info)} comuni\n")

    # Prepara output dir
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    # (img pulita in copy_images, index.html sovrascritta)

    # Genera index.html
    html = inject(template, logo_b64, immobili, comuni_info)
    (OUTPUT_DIR / "index.html").write_text(html, encoding="utf-8")
    size_kb = len(html.encode("utf-8")) / 1024
    print(f"  [OK] docs/index.html generato ({size_kb:.0f} KB)")

    # Copia immagini
    copy_images(immobili, comuni_info)
    print(f"  [OK] Immagini copiate in docs/img/")

    # Report errori
    err_file = Path("_errori.txt")
    if errors:
        err_txt = (
            f"Errori/avvisi - {datetime.now().strftime('%d/%m/%Y %H:%M')}\n"
            + "=" * 50 + "\n\n"
            + "\n".join(f"[AVV] {e}" for e in errors)
        )
        err_file.write_text(err_txt, encoding="utf-8")
        print(f"\n[AVV] {len(errors)} avvisi (vedi _errori.txt):")
        for e in errors:
            print(f"   - {e}")
    else:
        try:
            if err_file.exists():
                err_file.unlink()
        except PermissionError:
            pass  # file system in sola lettura parziale, non critico

    print(f"\nSito generato - {total} annunci!")


# --- CLI --------------------------------------------------------------

if __name__ == "__main__":
    import sys
    if "--make-template" in sys.argv:
        src_arg = next(
            (sys.argv[i + 1] for i, a in enumerate(sys.argv)
             if a == "--source" and i + 1 < len(sys.argv)),
            None
        )
        make_template(Path(src_arg) if src_arg else OUTPUT_DIR / "index.html")
    else:
        build()
