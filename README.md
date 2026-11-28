# Idea Immobiliare — Sito Web

Sito statico per l'agenzia Idea Immobiliare di Mordini Fabrizio, Lugo (RA).

## Come funziona

Il sito si genera automaticamente dalla cartella `annunci/`. Ogni volta che aggiungi, modifichi o elimini una cartella e fai **push su GitHub**, il sito si aggiorna da solo in pochi minuti.

---

## Come aggiungere un annuncio

### 1. Crea la cartella dell'annuncio

Vai nella cartella giusta:
- **Vendite**: `annunci/vendite/NOME-COMUNE/`
- **Affitti**: `annunci/affitti/NOME-COMUNE/`

Crea una nuova cartella con il **titolo dell'annuncio** come nome.  
Esempio: `annunci/vendite/lugo/Via Roma 12 - Trilocale/`

> Se il comune non esiste ancora, crea prima la cartella del comune (es. `annunci/vendite/conselice/`).

### 2. Aggiungi le foto

Metti le foto dell'immobile nella cartella dell'annuncio.  
- Formati accettati: `.jpg`, `.jpeg`, `.png`, `.webp`
- Le foto vengono ordinate per nome: `01.jpg`, `02.jpg`, `03.jpg`...
- La **prima foto** (in ordine alfabetico) diventa la copertina dell'annuncio

### 3. Crea il file `info.txt`

Nella cartella dell'annuncio, crea un file chiamato **`info.txt`** con questo formato:

```
codice: IML001
sottotitolo: Trilocale 85 mq, 2 camere, 1 bagno, balcone, garage
prezzo: € 135.000
indirizzo: Via Roma 12, Lugo (RA)
classe_energetica: C
mq: 85
camere: 2
---
Luminoso appartamento al secondo piano in zona residenziale tranquilla.
L'immobile si compone di ingresso, soggiorno con angolo cottura, 
due camere da letto, bagno finestrato e balcone.
```

**Tutti i campi disponibili:**

| Campo | Descrizione | Esempio |
|-------|-------------|---------|
| `codice` | Codice riferimento annuncio (compare sulla card) | `IML001` |
| `sottotitolo` | Breve descrizione (tipo, mq, locali, dotazioni) | `Trilocale 85 mq, 2 camere` |
| `prezzo` | Prezzo di vendita o canone mensile affitto | `€ 135.000` oppure `€ 650/mese` |
| `indirizzo` | Indirizzo (zona, non preciso — viene usato per la mappa) | `Via Roma 12, Lugo (RA)` |
| `classe_energetica` | Lettera della classe energetica | `C` |
| `mq` | Superficie in metri quadri | `85` |
| `camere` | Numero di camere da letto | `2` |

**Regole importanti:**
- Ogni campo va su una **riga separata** con il formato `campo: valore`
- I campi sono tutti **facoltativi** — se ne manca uno, semplicemente non viene mostrato
- I nomi dei campi non sono sensibili a maiuscole/minuscole (`Prezzo`, `PREZZO`, `prezzo` funzionano tutti)
- Il separatore `---` divide i campi dalla descrizione libera
- La descrizione sotto `---` può essere lunga quanto vuoi

**Convenzione codici consigliata:**

| Prefisso | Significa |
|----------|-----------|
| `IML` | Immobile in vendita — Lugo |
| `IMB` | Immobile in vendita — Bagnacavallo |
| `IMC` | Immobile in vendita — Cotignola |
| `IMF` | Immobile in vendita — Fusignano |
| `IMA` | Immobile in vendita — Alfonsine |
| `AFL` | Affitto — Lugo |
| `AFB` | Affitto — Bagnacavallo |

Numera progressivamente: `IML001`, `IML002`, `IML003`...

### 4. Foto copertina del comune (opzionale)

Per aggiungere una foto di copertina per un comune, metti un file `copertina.jpg` nella cartella del comune:

```
annunci/vendite/lugo/copertina.jpg
annunci/affitti/lugo/copertina.jpg
```

---

## Come eliminare un annuncio

Elimina la cartella dell'annuncio con GitHub Desktop (tasto destro → Mostra in Finder/Esplora risorse, poi elimina la cartella), quindi fai commit e push. L'annuncio scompare dal sito.

---

## Struttura delle cartelle

```
annunci/
├── vendite/
│   ├── lugo/
│   │   ├── copertina.jpg              ← foto copertina del comune
│   │   └── Via Roma 12 - Trilocale/   ← cartella annuncio
│   │       ├── 01.jpg                 ← foto (ordine alfabetico)
│   │       ├── 02.jpg
│   │       └── info.txt               ← dati dell'annuncio
│   └── bagnacavallo/
│       ├── copertina.jpg
│       └── ...
└── affitti/
    └── lugo/
        ├── copertina.jpg
        └── ...
```

---

## Configurazione iniziale — Prima volta (con GitHub Desktop)

### Passo 1 — Crea il repository su GitHub (da browser)

1. Vai su [github.com/new](https://github.com/new)
2. **Repository name**: `ideaimmobiliare`
3. Visibilità: **Public**
4. Lascia tutto il resto vuoto
5. Clicca **Create repository**

### Passo 2 — Clona il repository con GitHub Desktop

1. Apri **GitHub Desktop**
2. Menu **File → Clone Repository**
3. Cerca `ideaimmobiliare` nella lista (o incolla l'URL del repository)
4. Scegli dove salvarlo sul tuo PC (es. `Documenti/ideaimmobiliare`)
5. Clicca **Clone**

### Passo 3 — Copia i file del sito nella cartella

Apri la cartella del repository (in GitHub Desktop: **Repository → Show in Explorer/Finder**) e copia dentro:
- `index.html` (il file del sito)
- `build.py`
- `README.md`
- `.gitignore`
- La cartella `annunci/` con i tuoi annunci

### Passo 4 — Fai il primo commit e push

1. In GitHub Desktop vedrai tutti i file nuovi nella colonna sinistra
2. In basso a sinistra scrivi nel campo **Summary**: `Primo caricamento sito`
3. Clicca **Commit to main**
4. Clicca **Push origin** (in alto a destra)

### Passo 5 — Attiva GitHub Pages (da browser)

1. Vai su `github.com/TUO-USERNAME/ideaimmobiliare`
2. Clicca **Settings** (in alto)
3. Nel menu laterale clicca **Pages**
4. Sotto **Source** seleziona **Deploy from a branch**
5. Branch: **main** — Cartella: **/ (root)**
6. Clicca **Save**

Il sito sarà online in 2-3 minuti all'indirizzo:  
`https://TUO-USERNAME.github.io/ideaimmobiliare/`

---

## Come aggiungere un annuncio con GitHub Desktop (uso quotidiano)

Questo è il flusso per l'agenzia, ogni volta che si vuole pubblicare un nuovo annuncio:

**1. Apri la cartella del repository**  
In GitHub Desktop: menu **Repository → Show in Explorer** (Windows) o **Show in Finder** (Mac)

**2. Crea la cartella dell'annuncio**  
Dentro la cartella aperta, naviga in `annunci/vendite/lugo/` (o il comune giusto) e crea una nuova cartella con il nome dell'immobile. Es: `Via Mazzini 4 - Bilocale`

**3. Copia le foto**  
Rinomina le foto in ordine: `01.jpg`, `02.jpg`, `03.jpg`... poi copiale nella cartella appena creata.

**4. Crea info.txt**  
Apri Blocco Note (Windows) o TextEdit (Mac), scrivi i dati dell'immobile seguendo il formato qui sopra, e salvalo come `info.txt` dentro la cartella dell'annuncio.  
⚠️ Attenzione: su Windows assicurati di salvare come "Tutti i file" e nome `info.txt` (non `info.txt.txt`)

**5. Torna su GitHub Desktop**  
GitHub Desktop si accorge automaticamente dei file nuovi e li mostra nella colonna sinistra.

**6. Fai commit e push**  
- Campo **Summary** (in basso a sinistra): scrivi es. `Nuovo annuncio Via Mazzini 4`
- Clicca **Commit to main**
- Clicca **Push origin**

Il sito si aggiorna in automatico in 2-3 minuti. 🎉

---

## Collaboratori — Come aggiungere il collega

Per far lavorare anche il collega di Fabrizio:

1. Su GitHub, vai in **Settings → Collaborators → Add people**
2. Inserisci il nome utente GitHub del collega
3. Il collega riceve un invito via email, lo accetta
4. Il collega installa **GitHub Desktop**, fa login con il suo account
5. Dal menu **File → Clone Repository** clona `ideaimmobiliare`

Da quel momento, sia Fabrizio che il collega possono aggiungere annunci in autonomia dal loro PC, seguendo i passi della sezione precedente.

> **Nota**: se due persone fanno push contemporaneamente sullo stesso file, GitHub Desktop avvisa e guida nella risoluzione. Per evitarlo, basta che uno finisca prima che l'altro inizi il push — nella pratica quotidiana non è quasi mai un problema.

---

## Errori

Se qualcosa non va (un info.txt mancante, un campo problematico), dopo la build viene generato un file `_errori.txt` nella root del progetto con l'elenco dei problemi trovati. L'annuncio incompleto viene comunque pubblicato con i dati disponibili.

---

## Contatti e orari

Per modificare indirizzo, email, telefono e orari, modifica le variabili all'inizio del file `build.py`:

```python
CONTACT_ADDRESS = "Via Alberto Acquacalda 6/6, 48022 Lugo (RA)"
CONTACT_EMAIL = "ideaimmobiliare2@gmail.com"
CONTACT_PHONE = ""   # Inserisci il numero
CONTACT_HOURS = ""   # Inserisci gli orari
```
