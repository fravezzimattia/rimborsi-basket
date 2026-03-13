# Rimborsi Basket (generatore PDF)

Script Python per compilare automaticamente il PDF di rimborso partendo da:
- un template (`templates/rimborso.pdf`)
- i dati fissi in `config.json`
- i dati variabili inseriti da terminale

Il file finale viene salvato nella cartella `output/`.

---

## 1) Requisiti

- **Python 3.12+**
- Dipendenze Python:
  - `pypdf`
  - `reportlab`

---

## 2) Installazione

### Opzione A (consigliata) con `uv`

```bash
uv sync
```

### Opzione B con `pip`

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pypdf reportlab
```

---

## 3) Configurazione (`config.json`)

1. Copia `config.example.json` in `config.json`.
2. Compila i campi anagrafici e bancari.

Esempio campi principali:

- `designato_quale_mb`: valore usato se scegli **MINIBASKET**
- `designato_quale_rapp`: valore usato se scegli **RAPPRESENTATIVA**
- `costo_km`: costo al km (es. `0.26`)
- `targa`: targa auto propria
- `path_firma`: percorso immagine firma (es. `Firma.png`)
- `IBAN`

> Nota: `nato_il` deve essere nel formato **gg-mm-aaaa** (es. `21-10-1989`).

---

## 4) Avvio script

Esegui:

```bash
python3 main.py
```

Lo script ti chiede:

1. Tipo rimborso:
   - `1` MINIBASKET
   - `2` RAPPRESENTATIVA
2. Tipologia collaborazione:
   - `1` CO.CO.CO.
   - `2` Occasionale ordinario
3. Dati evento e importi variabili (manifestazione, km, autostrada, ecc.)

---

## 5) Output

Al termine viene creato un PDF in `output/` con nome simile a:

```text
Fravezzi_Mattia_Nome_Evento.pdf
```

Lo script mostra anche il percorso completo del file generato.

---

## 6) Come vengono usati alcuni campi

- **Auto propria TARGA**: preso da `config.json` (`targa`)
- **Km x euro**: il valore `costo_km` viene stampato dopo `x euro`
- **Designato quale**:
  - minibasket → `designato_quale_mb`
  - rappresentativa → `designato_quale_rapp`

---

## 7) Errori comuni (e soluzione rapida)

### Errore su data di nascita (`nato_il`)
Se vedi errori di parsing data, controlla formato:
- corretto: `gg-mm-aaaa`
- esempio: `1-1-1989`

### Template non trovato
Verifica che esista:
- `templates/rimborso.pdf`

### Firma non visibile
Controlla che `path_firma` punti a un file immagine esistente.
Se il percorso è relativo, è relativo alla cartella del progetto.

---

## 8) Struttura progetto (breve)

- `main.py` → logica principale (input, calcoli, compilazione PDF)
- `config.json` → configurazione personale
- `config.example.json` → esempio configurazione
- `templates/rimborso.pdf` → template base
- `output/` → PDF generati

