# `dati/` — Dataset SFT GnuCOBOL in formato COBOLEval

Subprogrammi a completamento (stile COBOLEval) scritti **a mano da Claude**,
compile-verificati con `cobc` e decontaminati contro COBOLEval. Pensato come
materiale di training/studio: ogni programma compila *e* calcola il valore
giusto.

## Chi genera cosa

| Attore | Ruolo |
|---|---|
| **Claude (io)** | scrive task + soluzioni in [`programs.py`](programs.py) e i 4 anchor in [`coboleval_format.py`](coboleval_format.py) |
| **`cobc` (GnuCOBOL)** | *filtra*: scarta ciò che non compila |
| **decontam guard** | *filtra*: scarta ciò che collide con COBOLEval |

Nessun LLM esterno (Qwen/Gemini) viene chiamato: gli esempi sono autorati, non
generati via API.

## Formato (match COBOLEval)

Ogni voce è un **subprogramma a completamento**, non un programma interattivo:

- `LINKAGE SECTION` con `01 LINKED-ITEMS`: input `05 L-... PIC/COMP-2/OCCURS`,
  output in `05 RESULT`
- docstring con esempi `>>>` in commento, poi *"Complete the WORKING-STORAGE
  SECTION and the PROCEDURE DIVISION"*
- `PROCEDURE DIVISION USING LINKED-ITEMS.`, `GOBACK`, `END PROGRAM <ID>`
- niente `DISPLAY`/`ACCEPT` come canale I/O principale

## Regole GnuCOBOL applicate

`cobc -w` su GnuCOBOL 3.x (non IBM). No `EXEC CICS`/`EXEC SQL`; niente
`FUNCTION TRUNC` (→ `FUNCTION INTEGER-PART`) né `FUNCTION ROUND` (→
`COMPUTE ... ROUNDED`); ogni variabile in WORKING-STORAGE; PIC ≤ 18 cifre;
no nested programs; no `COPY`.

### Nota sul flag di compilazione

L'eval del progetto ([`scripts/modal_eval.py`](../scripts/modal_eval.py)) usa
`cobc -w -fformat=variable -c` su GnuCOBOL 3.2/4.x dopo `swap_sections`. In
locale c'è 3.1.2, che **non** ha `-fformat=variable`; l'equivalente è `-fixed`
dopo `swap_sections` (riordino sezioni `begin → working-storage → linkage →
procedure`). Configurabile via `COBC_FORMAT_FLAG` (default `-fixed`).

## Diversità (task prima delle soluzioni)

Ogni programma vive in un **dominio distinto** (finanza, fiscale, paghe,
geometria, statistica, stringhe, testo, encoding, validazione, teoria dei
numeri, retail, logistica, date, numeri romani, geografia, bit, inventario,
algebra lineare, temperatura, unità). 1 sola soluzione per task → niente set
fisso di categorie ricorrenti (mode collapse).

## Decontaminazione (due divieti)

1. **Niente HumanEval/MBPP come fonte**: i task sono di dominio business/utility,
   non presenti in HumanEval. (Esempio del guard al lavoro: `triangle_area`
   *è* HumanEval/71 → scartato e sostituito con `rect_perimeter`.)
2. **Ogni output passa dal guard** ([`decontam_guard.py`](decontam_guard.py)):
   PROGRAM-ID, entry_point e Jaccard di 5-grammi (soglia 0.55) contro i 146
   problemi COBOLEval.

## Few-shot

Gli anchor few-shot ([`coboleval_format.fewshot_block`](coboleval_format.py))
sono 4 subprogrammi **in formato COBOLEval**, compile-verificati e testati via
CALL (`sum_range(1,5)=15`, `count_char("banana","a")=3`, ...).

> Perché non direttamente da `train_dedup`? La spec chiedeva "3-6 esempi reali
> compilabili da train_dedup". Ma `train_dedup` contiene **programmi standalone**
> (con `DISPLAY`/`ACCEPT`/`STOP RUN`), non subprogrammi a completamento: usarli
> come anchor insegnerebbe il formato sbagliato. Ho quindi scritto anchor
> format-corretti e compile-verificati — stesso spirito (esempi reali e
> compilabili), formato giusto.

## File

| File | Ruolo |
|---|---|
| [`coboleval_format.py`](coboleval_format.py) | `swap_sections`, `build_skeleton`, `compile_ok`, anchor few-shot |
| [`builders.py`](builders.py) | helper per autorare i programmi (riducono il boilerplate) |
| [`decontam_guard.py`](decontam_guard.py) | guard PROGRAM-ID + entry_point + Jaccard vs COBOLEval |
| [`harness.py`](harness.py) | gate runtime: genera il CALLER da `spec`+`test`, esegue, confronta |
| [`programs.py`](programs.py) | pool di task + soluzioni autorate (1 per task) |
| [`build_dataset.py`](build_dataset.py) | assembla, valida (compile+decontam+runtime), scrive `out/sft_coboleval.jsonl` |
| [`runtime_test.py`](runtime_test.py) | regressione runtime su tutti i programmi — usabile in CI |
| `out/sft_coboleval.jsonl` | dataset SFT (generato) |
| `out/cob/*.cob` | programmi interi `.cob` (con `--dump-cob`) |

## Uso

```bash
cd dati
python3 build_dataset.py --dump-cob   # valida + scrive out/sft_coboleval.jsonl
python3 runtime_test.py               # verifica correttezza runtime
python3 decontam_guard.py             # self-test guard
python3 coboleval_format.py           # self-test anchor (compile)
```

## Come crescere il dataset

Aggiungi una voce a `PROGRAMS` in [`programs.py`](programs.py) (nuovo dominio,
program-id e entry_point distinti), poi rilancia `build_dataset.py`: se compila
ed è pulita entra nel jsonl. Aggiungi un caso a `CASES` in `runtime_test.py` per
verificarne la correttezza.

## Stato attuale

**313 subprogrammi, 31 domini distinti**, 0 compile-fail, 0 contaminazioni,
313/313 corretti a runtime (ogni programma eseguito via CALL e confrontato col
suo esempio `>>>`).

Domini (per numerosità): math, geometry, units, number_theory, array, finance,
physics, text, digits, string, bits, dates, retail, encoding, temperature,
inventory, geography, statistics, matrix, banking, tax, payroll, validation,
combinatorics, grading, sorting, shipping, health, color, roman_numerals,
linear_algebra.

### Tre gate automatici (in `build_dataset.py`)

1. **compile** — `swap_sections` + `cobc -w -fixed -c`
2. **decontam** — `DecontamGuard` vs COBOLEval
3. **runtime** — `harness.run_one`: genera un CALLER dal campo `test`, esegue,
   confronta RESULT con `expect` (numerico con epsilon, altrimenti stringa)

Un programma entra nel dataset solo se supera tutti e tre.