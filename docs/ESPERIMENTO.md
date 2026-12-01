# Eseguire l’esperimento MiniPLE COBOL

Eseguite i comandi dalla radice della repo. Il pilot usa lo sviluppo. Dopo la selezione del checkpoint, il confronto finale misura quanto cambia la qualità su 50 esercizi nuovi e sui quattro benchmark del corso. La [proposta](../Proposta%20MiniPLE%20COBOL.md) fissa la domanda di ricerca e i criteri di successo.

## 1. Collaudare su CPU

Su Linux x86-64 servono Python 3.12, PyTorch, `tokenizers`, GnuCOBOL 3.2, Bubblewrap con namespace disponibili e `prlimit` (util-linux). In un ambiente Python per CPU installate le dipendenze del corso. Per il test rapido del gruppo le dipendenze Python sono PyTorch e `tokenizers`.

```bash
git submodule update --init --recursive
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r miniple-challenge/requirements.txt
python3 scripts/verifica_progetto.py
python -m unittest discover -s tests -v
(cd miniple-challenge && python -m unittest discover -s tests -v)
```

I test del gruppo confrontano loss e gradienti del trainer con un batch di riferimento con padding, verificano i confini dei messaggi e ricaricano il checkpoint dopo un aggiornamento. Il test COBOL include una soluzione corretta, un risultato errato che compila, una firma errata e un falso `GOBACK` in un letterale. Il verificatore rapido controlla anche l’impronta delle fixture di sviluppo.

Nel collaudo locale con Python 3.12, PyTorch 2.12.1 e GnuCOBOL 3.2.0, un aggiornamento FP32 del checkpoint reale su `HA-BASE-04` ha consumato 309 posizioni di input e 51 target assistant. La CE sull’esempio di sviluppo `NTH-EVEN` è risultata identica prima e dopo la ricarica dei pesi aggiornati. Il valutatore ha accettato i 260 riferimenti di sviluppo v2.1 su 920 casi e i 50 riferimenti finali su 529 casi e 200 vincoli. Queste prove misurano il funzionamento del codice. Il Pass@1 dei modelli resta da misurare.

## 2. Eseguire il pilot sulla RTX 3090

Sulla macchina assegnata, controllate l’allocazione e la memoria libera. L’installatore del corso prepara Python 3.12, PyTorch 2.8 e FlashAttention. Mantenete lo stesso ambiente per tutti i bracci. [Setup del corso](../miniple-challenge/docs/SETUP.md)

```bash
nvidia-smi
bash miniple-challenge/scripts/install.sh
source miniple-challenge/.venv/bin/activate
(cd miniple-challenge && python scripts/download_checkpoints.py --checkpoint 50b)
python scripts/verifica_progetto.py --checkpoint
mkdir -p runs
python -m pip freeze > runs/ambiente.txt
python scripts/train_sft.py --device cuda --arm famiglie --pilot-steps 20 --out runs/pilot
```

Ogni run richiede una directory nuova. Controllate che CE e gradienti siano finiti. Da `metrics.jsonl` ricavate posizioni al secondo tra due aggiornamenti e picco di memoria allocata. Da `result.json` ricavate la durata comprensiva delle validazioni e dei salvataggi del ciclo di training. Per il costo totale annotate anche il tempo di occupazione della macchina. Confrontate le misure con l’allocazione prima dei due run.

Comandi per provare l’intera catena su un esempio di sviluppo.

```bash
python scripts/genera_cobol.py --device cuda --checkpoint runs/pilot --split dev --limit 1 --out runs/pilot/dev.jsonl
python scripts/valuta_cobol.py --split dev --generazioni runs/pilot/dev.jsonl --out runs/pilot/dev.json
```

Il report indica quante risposte ha ricevuto. Tiene il denominatore dello split completo anche in un collaudo parziale. Per analizzare un singolo esempio leggete la voce corrispondente in `exercises`. Potete trasferire le generazioni sul computer Linux di valutazione ed eseguire lì tutti i confronti con la stessa versione di GnuCOBOL.

## 3. Addestrare e selezionare sullo sviluppo

```bash
python scripts/train_sft.py --device cuda --arm famiglie --out runs/famiglie
python scripts/train_sft.py --device cuda --arm righe --out runs/righe
```

Ogni run parte dai pesi ufficiali e inizializza AdamW con weight decay 0,01, clipping della norma a 1 e seed 1337. Il formato è `BOS user_start consegna user_end assistant_start suffisso assistant_end`. Il primo target supervisionato è il primo token del suffisso e l’ultimo è `assistant_end`. Il trainer elabora una sequenza alla volta alla sua lunghezza effettiva. Accumula fino a 16 sequenze e pesa ogni loss per il numero dei rispettivi target. In questo modo nessun padding entra nei contatori o nella loss.

| Braccio | Campionamento con reinserimento | Esposizioni previste | Posizioni di input | Target assistant |
|---|---|---:|---:|---:|
| Principale | Famiglia uniforme, poi esempio uniforme nella famiglia | 3.059 | 1.648.930 | 730.125 |
| Ablazione | Esempio uniforme nell’intero training | 3.119 | 1.649.593 | 705.035 |

Il campionamento si ferma prima della prima sequenza che farebbe superare il tetto. Lo scarto fra i bracci è di 663 posizioni, pari allo 0,0402%. Il checkpoint selezionato può essere precedente all’esaurimento del budget. Per ciascun braccio `ordine.txt` conserva la sequenza degli ID, `config.json` registra le condizioni e `metrics.jsonl` conserva la CE per aggiornamento e le verifiche di sviluppo. `result.json` identifica il checkpoint con CE di sviluppo minima dopo almeno un aggiornamento e ne riporta l’impronta. Un’interruzione richiede un nuovo run dai pesi ufficiali. Registrate il lavoro già consumato nel registro degli esperimenti.

## 4. Confrontare i modelli dopo la selezione

Lo script di generazione apre i soli prompt finali. Usa greedy, arresto logico al primo `assistant_end` e limite di 1.024 nuovi token. Sulla GPU il generatore con cache calcola un blocco e scarta i token successivi al primo fine turno. Conservate i JSONL grezzi. Il valutatore compila in formato fixed con controlli runtime ed esegue ogni caso in un processo isolato con limite di tempo.

```bash
mkdir -p runs/finale
(
set -e
for nome in base famiglie righe; do
  pesi="runs/$nome"
  if [ "$nome" = base ]; then pesi=miniple-challenge/baselines/50b/final_l3_mix.pt; fi
  python scripts/genera_cobol.py --device cuda --checkpoint "$pesi" --split finale --out "runs/finale/$nome.jsonl"
  python scripts/valuta_cobol.py --split finale --generazioni "runs/finale/$nome.jsonl" --out "runs/finale/$nome.json"
done
)
python scripts/confronta_esiti.py --dir runs/finale --sft famiglie
python scripts/confronta_esiti.py --dir runs/finale --sft righe
```

Riportate il Pass@1 come `passed / total`, l’accuratezza per prompt come `prompts_all_checks / total` e quella per vincolo come `checks_passed / checks_total`. Leggete gli ID guadagnati e persi nel confronto appaiato. Nel report per esercizio trovate stato di compilazione ed esito per caso. Il controllo automatico del solo suffisso usa colonne fixed, struttura e diagnostica sintattica. Firma, `GOBACK` e chiusura sono controllati sul testo grezzo, ignorando commenti e letterali. Conservate esempi di errori e discutete eventuali casi dubbi nella relazione. [Rubrica congelata](../dati/test-finale/v2/rubrica.json)

## 5. Misurare le capacità generali

Nello stesso ambiente installate le dipendenze di valutazione. Eseguite l’intera suite con lo stesso batch per i tre checkpoint. Il comando per la CE usa il valutatore del corso sui primi 262.144 target e registra i conteggi esatti dei batch SFT di lunghezza variabile. Il campo `training_tokens` del comando originale del corso assume un numero fisso di token per passo.

```bash
python -m pip install -r miniple-challenge/requirements-eval.txt
(
set -e
for nome in base famiglie righe; do
  pesi=miniple-challenge/baselines/50b/final_l3_mix.pt
  if [ "$nome" != base ]; then
    pesi=$(python -c 'import json, pathlib, sys; d=pathlib.Path(sys.argv[1]); print(d/json.loads((d/"result.json").read_text())["best"]["checkpoint"])' "runs/$nome")
  fi
  python scripts/valuta_loss.py --device cuda --checkpoint "$pesi" --out "runs/finale/$nome-ce.json"
  python miniple-challenge/scripts/evaluate.py --checkpoint "$pesi" --data-dir miniple-challenge/baselines/validation --batch-size 8 --out "runs/finale/$nome-benchmark.json"
done
)
```

Riportate HellaSwag e ARC-Challenge con `acc_norm`, PIQA e ARC-Easy con `acc`. Completate il registro con SHA dei pesi, esposizioni effettive, ore GPU e decisione. Archiviate i risultati grezzi, i grafici, i pesi selezionati e un esempio riproducibile di fallimento insieme alla relazione. [Consegna del corso](../miniple-challenge/docs/DELIVERABLES.md)
