# Guida per Fabrizio — GitHub Desktop per Idea Immobiliare

---

## Passo 1 — Scarica e installa GitHub Desktop

1. Vai su: **https://desktop.github.com**
2. Clicca **Download for Windows**
3. Apri il file scaricato e installa il programma

---

## Passo 2 — Accedi con il tuo account GitHub

Quando apri GitHub Desktop per la prima volta:

1. Clicca **Sign in to GitHub.com**
2. Si apre il browser — inserisci le credenziali del tuo account GitHub
   *(se non hai un account, creane uno gratuitamente su github.com)*
3. Autorizza GitHub Desktop quando richiesto

> ✉️ **Nota per Alessandro**: devi prima invitare Fabrizio come collaboratore.
> Su GitHub → Settings → Collaborators → Add people → inserisci il suo username GitHub.
> Fabrizio riceverà un'email con il link per accettare l'invito — deve accettarlo prima di continuare.

---

## Passo 3 — Scarica la cartella del sito sul Desktop

1. Apri **GitHub Desktop**
2. Dal menu in alto: **File → Clone Repository**
3. Clicca sulla scheda **GitHub.com** — dovresti vedere `idea-immobiliare` nell'elenco
4. In basso, cambia il percorso in: `C:\Users\TuoNome\Desktop`
   *(clicca "Choose..." e naviga fino al Desktop)*
5. Clicca **Clone**

La cartella `idea-immobiliare` apparirà sul Desktop. ✅

---

## Come aggiungere un annuncio (ogni volta)

### Prima di tutto — Aggiorna la cartella

Ogni volta che apri GitHub Desktop per lavorare, **per prima cosa** clicca:
**→ Fetch origin** (o **Pull origin** se appare)

Questo scarica le ultime modifiche e ti assicura di lavorare sulla versione più aggiornata.

---

### Poi aggiungi l'annuncio

1. Apri la cartella `idea-immobiliare` sul Desktop
2. Entra in `annunci/` poi in `vendite/` o `affitti/` a seconda del tipo
3. Entra nella cartella del comune (es. `lugo/`) — se il comune non c'è, crea la cartella
4. Crea una nuova cartella con il nome dell'immobile, es.:
   `Via Roma 12 - Trilocale`
5. Copia le foto dentro questa cartella e rinominale: `01.jpg`, `02.jpg`, `03.jpg` ...
6. Crea un file `info.txt` con i dati dell'immobile (vedi esempio qui sotto)

---

### Esempio di file `info.txt`

```
codice: ILV001
titolo: Trilocale ristrutturato con terrazzo
tipo: Trilocale
prezzo: € 185.000
mq: 95
locali: 3
bagni: 2
piano: Primo
classe_energetica: C
terrazzo: sì
zona: Centro storico
---
Luminoso trilocale al primo piano in pieno centro storico di Lugo,
completamente ristrutturato nel 2022. Composto da ingresso, ampio
soggiorno, cucina abitabile, due camere, doppio bagno e terrazzo.
```

> ⚠️ **Attenzione su Windows**: apri Blocco Note, scrivi i dati, poi scegli
> **File → Salva con nome**, imposta il tipo su **"Tutti i file (*.*)"**
> e scrivi `info.txt` come nome. Così eviti che Windows salvi `info.txt.txt`.

---

### Infine — Carica su GitHub (e il sito si aggiorna da solo!)

1. Apri **GitHub Desktop** — vedrai i file aggiunti nella colonna sinistra
2. In basso a sinistra, nel campo **Summary**, scrivi una breve descrizione:
   es. `Nuovo annuncio Via Roma 12 Lugo`
3. Clicca **Commit to main**
4. Clicca **Push origin** (in alto a destra)

Il sito si aggiorna in automatico in **2–3 minuti**. 🎉

---

## Riepilogo rapido

| Cosa fare | Come |
|-----------|------|
| Scaricare aggiornamenti | Apri GitHub Desktop → **Fetch/Pull origin** |
| Caricare un annuncio | Crea cartella + foto + `info.txt` → Commit → **Push origin** |
| Eliminare un annuncio | Cancella la cartella → Commit → **Push origin** |

---

*Per assistenza: Alessandro — 335 127996*
