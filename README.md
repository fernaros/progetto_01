# progetto_01 — informazioni hardware del Mac

Piccola app Flask che legge le caratteristiche hardware di un Mac (modello, chip, CPU, core, memoria, GPU,
versione di macOS, unità di archiviazione) e le mostra in una pagina web, con esportazione in JSON e CSV.
Funziona solo su macOS: usa `system_profiler`.

## Requisiti

- macOS
- Python 3 con Flask (`pip install flask`); per i test, `pytest`

## Avvio

```bash
python3 system_info.py
```

Apri <http://127.0.0.1:5000>.

| Percorso | Risultato |
|---|---|
| `/` | Pagina con il riepilogo hardware |
| `/export/json` | Report in JSON |
| `/export/csv` | Report in CSV (`mac_hardware_report.csv`) |

## Test

```bash
pytest test_system_info.py     # funzioni di normalizzazione
python3 test_export.py         # esportazione JSON/CSV e route Flask
```
