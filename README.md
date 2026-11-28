# Idea Immobiliare — Guida al sito

Sito dell'agenzia Idea Immobiliare di Mordini Fabrizio, Lugo (RA).

---

## Come funziona in breve

Il sito si aggiorna **da solo**: ogni volta che aggiungi o modifichi una cartella e fai il push con GitHub Desktop, il sito si rigenera in automatico in 2–3 minuti.

Non serve toccare il codice. Tutto si gestisce creando cartelle e un file di testo.

---

## Aggiungere un nuovo annuncio — Passo dopo passo

### Passo 1 — Crea la cartella nel posto giusto

Apri la cartella del progetto sul PC (in GitHub Desktop: menu **Repository → Show in Explorer**).

Naviga dentro `annunci/` e scegli la sottocartella giusta:

- Immobile in **vendita** → `annunci/vendite/COMUNE/`
- Immobile in **affitto** → `annunci/affitti/COMUNE/`

Crea una nuova cartella con il nome dell'immobile. Esempi:

```
annunci/vendite/lugo/Via Roma 12 - Trilocale/
annunci/affitti/lugo/Via Emaldi 8 - Monolocale/
annunci/vendite/bagnacavallo/Corso Garibaldi 5 - Bilocale/
```

> Se il comune non esiste ancora (es. Fusignano), crea prima la cartella del comune dentro `vendite/` o `affitti/`.

---

### Passo 2 — Aggiungi le foto

Copia le foto dell'immobile nella cartella appena creata.

- Formati accettati: `.jpg`, `.jpeg`, `.png`, `.webp`
- Rinominale in ordine: `01.jpg`, `02.jpg`, `03.jpg` ...
- La prima foto (in ordine alfabetico) diventa la **foto principale** della card
- Non chiamare nessuna foto `copertina.jpg` — quel nome è riservato (vedi sotto)

---

### Passo 3 — Crea il file `info.txt`

Nella stessa cartella dell'annuncio, crea un file di testo chiamato esattamente **`info.txt`**.

> ⚠️ Su Windows: apri Blocco Note, scrivi i dati, poi scegli **File → Salva con nome**, imposta **"Tutti i file (\*.\*)"** come tipo e scrivi `info.txt` come nome. Così eviti che Windows salvi `info.txt.txt`.

---

## Il file `info.txt` — Tutti i campi

Il file ha **due parti** separate da una riga con `---`:

1. **In alto**: i campi con i dati dell'immobile (formato `campo: valore`)
2. **In basso** (dopo `---`): la descrizione libera dell'annuncio

### Esempio completo

```
codice: ILV001
titolo: Trilocale ristrutturato con terrazzo
tipo: Trilocale
prezzo: € 185.000
mq: 95
locali: 3
bagni: 2
piano: Primo
ascensore: sì
classe_energetica: C
terrazzo: sì
posto_auto: sì
zona: Centro storico
lat: 44.4208
lng: 11.9103
---
Luminoso trilocale al primo piano in pieno centro storico di Lugo,
completamente ristrutturato nel 2022. L'immobile è composto da ingresso,
ampio soggiorno, cucina abitabile, due camere da letto, doppio bagno
e terrazzo vivibile. Posto auto incluso nel prezzo.
```

### Tutti i campi disponibili

| Campo | Cos'è | Esempio |
|-------|--------|---------|
| `codice` | **Obbligatorio.** Codice univoco dell'annuncio — viene usato come riferimento nel sito. Vedi convenzione sotto. | `ILV001` |
| `titolo` | Titolo dell'annuncio | `Trilocale con terrazzo` |
| `tipo` | Tipo di immobile | `Trilocale`, `Bilocale`, `Villa` |
| `prezzo` | Prezzo di vendita o canone mensile | `€ 185.000` oppure `€ 650/mese` |
| `mq` | Superficie in metri quadri | `95` |
| `locali` | Numero di locali | `3` |
| `bagni` | Numero di bagni | `2` |
| `piano` | Piano dell'immobile | `Primo`, `Terra`, `Secondo piano` |
| `ascensore` | Presenza ascensore | `sì` oppure `no` |
| `classe_energetica` | Classe energetica | `A`, `B`, `C`, `D`, `E`, `F`, `G` |
| `terrazzo` | Presenza terrazzo/balcone | `sì` oppure `no` |
| `giardino` | Presenza giardino | `sì` oppure `no` |
| `posto_auto` | Posto auto incluso | `sì` oppure `no` |
| `arredato` | Immobile arredato | `sì` oppure `no` |
| `zona` | Nome del quartiere o zona (appare sulla mappa) | `Centro storico`, `Quartiere Stuoie` |
| `lat` | **Latitudine** del punto esatto sulla mappa | `44.4208` |
| `lng` | **Longitudine** del punto esatto sulla mappa | `11.9103` |

> **Tutti i campi sono facoltativi tranne `codice`**. Se un campo manca, non viene mostrato sul sito.

---

### Come trovare latitudine e longitudine

1. Vai su [Google Maps](https://maps.google.com)
2. Cerca l'indirizzo dell'immobile
3. Clicca con il tasto destro sul punto esatto sulla mappa
4. Il primo elemento nel menu è `44.4208, 11.9103` — cliccaci sopra per copiarlo
5. Il primo numero è la **latitudine** (`lat:`), il secondo è la **longitudine** (`lng:`)

Se non inserisci lat e lng, la mappa mostrerà la zona generica del comune.

---

### Convenzione codici annunci

Il codice deve essere **unico** per ogni annuncio. La convenzione consigliata è:

| Formato | Significato |
|---------|-------------|
| `ILV001` | **I**dea · **L**ugo · **V**endita · numero 001 |
| `ILA001` | **I**dea · **L**ugo · **A**ffitto · numero 001 |
| `IBV001` | **I**dea · **B**agnacavallo · **V**endita · numero 001 |
| `IBA001` | **I**dea · **B**agnacavallo · **A**ffitto · numero 001 |
| `IFV001` | **I**dea · **F**usignano · **V**endita · numero 001 |
| `ICV001` | **I**dea · **C**otignola · **V**endita · numero 001 |

Numera in sequenza: `ILV001`, `ILV002`, `ILV003` ...

> Se due annunci hanno lo stesso codice, il sito lo segnala nel file `_errori.txt` e rinomina automaticamente uno dei due. Meglio assegnare codici diversi fin dall'inizio.

---

## Aggiungere la foto copertina del comune (opzionale)

Nella cartella del comune (non dentro l'annuncio, ma un livello sopra) puoi mettere un file chiamato `copertina.jpg`. Questa foto appare come sfondo della card del comune nella pagina Vendite o Affitti.

```
annunci/
└── vendite/
    └── lugo/
        ├── copertina.jpg              ← foto sfondo card "Lugo - Vendite"
        └── Via Roma 12 - Trilocale/
            ├── 01.jpg
            ├── 02.jpg
            └── info.txt
```

Puoi avere copertine diverse per vendite e affitti dello stesso comune.

---

## Struttura completa delle cartelle

```
annunci/
├── vendite/
│   ├── lugo/
│   │   ├── copertina.jpg              ← sfondo card comune (facoltativo)
│   │   ├── Via Roma 12 - Trilocale/
│   │   │   ├── 01.jpg
│   │   │   ├── 02.jpg
│   │   │   ├── 03.jpg
│   │   │   └── info.txt
│   │   └── Altro Annuncio/
│   │       └── ...
│   └── bagnacavallo/
│       ├── copertina.jpg
│       └── ...
└── affitti/
    └── lugo/
        ├── copertina.jpg
        └── Via Emaldi 8 - Monolocale/
            ├── 01.jpg
            └── info.txt
```

---

## Pubblicare le modifiche con GitHub Desktop

Questo è il flusso da seguire ogni volta che si aggiunge o modifica qualcosa:

**0.** Prima di tutto, apri **GitHub Desktop** e clicca **Fetch origin** oppure **Pull origin** in alto — questo scarica le ultime modifiche fatte dagli altri e aggiorna la tua cartella locale. In questo modo sei sicuro di partire dalla versione più recente e non rischii conflitti se qualcun altro ha aggiunto un annuncio nel frattempo.

**1.** Aggiungi/modifica le cartelle come spiegato sopra

**2.** Apri **GitHub Desktop** — vedrai i file modificati nella colonna sinistra

**3.** In basso a sinistra, nel campo **Summary**, scrivi una breve descrizione:
   - Es.: `Nuovo annuncio Via Mazzini 4`
   - Es.: `Aggiornato prezzo trilocale Lugo`

**4.** Clicca **Commit to main**

**5.** Clicca **Push origin** (in alto a destra)

Il sito si aggiorna in automatico in **2–3 minuti**. Puoi verificare l'avanzamento su GitHub → scheda **Actions**.

---

## Eliminare un annuncio

1. Apri la cartella del repository (**Repository → Show in Explorer**)
2. Trova la cartella dell'annuncio e **cancellala**
3. Torna su GitHub Desktop, fai commit e push come al solito

L'annuncio scompare dal sito dopo pochi minuti.

---

## Modificare contatti e orari

Per cambiare indirizzo, email, telefono o orari che compaiono sul sito, apri il file `build.py` con Blocco Note e modifica le righe in cima al file:

```python
CONTACT_ADDRESS = "Via Alberto Acquacalda 6/6, 48022 Lugo (RA)"
CONTACT_EMAIL   = "ideaimmobiliare2@gmail.com"
CONTACT_PHONE   = "0545 27367"
CONTACT_MOBILE  = "335 812 7996"
CONTACT_HOURS   = "Lun-Ven 9:00-13:00 / 15:00-19:00 · Sab 9:00-13:00"
```

Dopo aver salvato, fai commit e push con GitHub Desktop. Il sito si aggiorna in automatico.

---

## Se qualcosa non va — Il file `_errori.txt`

Dopo ogni build, se ci sono problemi viene creato un file `_errori.txt` nella cartella principale. Aprilo con Blocco Note per vedere cosa non ha funzionato.

Errori comuni:
- **`codice mancante`** — il campo `codice:` non è presente nell'`info.txt`. Il sito assegna un codice temporaneo automatico, ma è meglio aggiungerne uno manualmente.
- **`codice duplicato`** — due annunci hanno lo stesso codice. Cambiane uno.
- **`nessuna immagine trovata`** — la cartella dell'annuncio non contiene foto.
- **`info.txt mancante`** — l'annuncio viene ignorato.

Se `_errori.txt` non c'è, significa che tutto è andato bene.

---

## Collaborare con un collega

Per far lavorare anche un secondo collaboratore:

1. Su GitHub, vai in **Settings → Collaborators → Add people**
2. Inserisci il nome utente GitHub del collega
3. Il collega riceve un invito via email — deve accettarlo
4. Il collega installa **GitHub Desktop**, fa login con il suo account GitHub
5. Dal menu **File → Clone Repository** clona il repository `idea-immobiliare`

Da quel momento entrambi possono aggiungere annunci dai rispettivi PC.

> **Regola fondamentale — Pull prima di iniziare**: ogni volta che si apre GitHub Desktop per lavorare, la prima cosa da fare è cliccare **Fetch origin** / **Pull origin**. Questo aggiorna la cartella locale con le ultime modifiche caricate dagli altri. Solo dopo aver fatto Pull si crea la nuova cartella dell'annuncio, si fa Commit e infine Push. Così si evitano conflitti anche se padre e collega lavorano in giorni diversi.
