# MiniPLE COBOL — Traccia E

Progetto di Fundamentals of Data Science. Misuriamo se il fine-tuning supervisionato del checkpoint **MiniPLE 50B** (146,5 milioni di parametri preaddestrati su circa 50 miliardi di token) migliora il completamento di sottoprogrammi **GnuCOBOL** su esercizi nuovi e come cambia il rendimento sui quattro benchmark originali del corso. [Proposta di esperimento](Proposta%20MiniPLE%20COBOL.md)

## Stato del progetto

Sono pronti i dati v2, il trainer, la generazione greedy e il valutatore COBOL. Il collaudo CPU comprende un aggiornamento del checkpoint reale e la verifica dei riferimenti su tutti i casi. Il prossimo esperimento è il **pilot sulla RTX 3090 assegnata al gruppo**. Restano da misurare qualità, memoria, durata e mantenimento delle capacità generali. [Guida a pilot e confronto](docs/ESPERIMENTO.md) · [Divisione del lavoro](CONTRIBUTING.md)

## Avvio da un clone

Nel clone della repo del gruppo, inizializzate il submodule e lanciate la verifica con Python 3.12. Controlla commit, impronte dei dati, artefatti congelati e avvio dello starter su CPU.

~~~bash
git submodule update --init --recursive
python3 scripts/verifica_progetto.py
~~~

Per valutare MiniPLE base o fare il fine-tuning, scaricate il checkpoint 50B dalla release ufficiale e verificate l’impronta.

~~~bash
(cd miniple-challenge && python3 scripts/download_checkpoints.py --checkpoint 50b)
python3 scripts/verifica_progetto.py --checkpoint
~~~

Per eseguire i test di integrazione del gruppo servono anche PyTorch, GnuCOBOL 3.2, Bubblewrap e util-linux su Linux. La [guida operativa](docs/ESPERIMENTO.md) include i comandi CPU e GPU. Per la RTX 3090 seguite l’installazione Linux del corso. Per rigenerare e verificare i dati servono GnuCOBOL 3.2.0 e `tokenizers`. [Setup del corso](miniple-challenge/docs/SETUP.md) · [Comandi di verifica dei dati](docs/DATI.md#ripetere-le-verifiche)

## Dati v2 per il fine-tuning

| File | Esempi | Famiglie | Posizioni in input senza padding | Target assistant |
|---|---:|---:|---:|---:|
| [Training](dati/preparazione/v2/train.jsonl) | 1.567 | 594 | 824.876 | 350.416 |
| [Sviluppo](dati/preparazione/v2/dev.jsonl) | 260 | 105 | 138.889 | 58.870 |

Caricate il training nel trainer e usate lo sviluppo per scegliere il checkpoint. Ogni riga è una coppia consegna–suffisso COBOL. Il massimo serializzato è 1.294 token su 2.048. I controlli confermano zero famiglie, prompt o corpi COBOL normalizzati in comune fra i due split. [Riepilogo dei dati](dati/preparazione/v2/riepilogo.json)

Per il pilot sono disponibili **692 casi funzionali di sviluppo**, collegati ai 260 esercizi per `task_id` e verificati sulle soluzioni v2. Per 227 esercizi resta un solo caso e alcuni input riprendono esempi visibili nel prompt. Usate la loss sulle risposte per selezionare il checkpoint e questi casi per collaudare il valutatore. [Casi di sviluppo](dati/preparazione/casi-sviluppo-v2.jsonl)

<a id="split-train-e-sviluppo-provvisorio"></a>
<a id="split-train-e-sviluppo"></a>
<a id="audit-prima-del-training"></a>

L’[audit dei dati](docs/DATI.md) conserva le correzioni, il confronto con la versione iniziale, la provenienza e i comandi di rigenerazione.

## Test finale COBOL v2

Dopo la scelta del checkpoint, date ai modelli base e adattato gli stessi [50 prompt finali](dati/test-finale/v2/prompt.jsonl). Il valutatore usa **529 casi nascosti** e la rubrica dei **200 vincoli**. Un esercizio vale 2 punti percentuali di Pass@1. Tutti i riferimenti compilano e superano i propri casi. I confronti automatici e la revisione delle segnalazioni hanno trovato zero sovrapposizioni confermate con i dati attivi.

[Rubrica](dati/test-finale/v2/rubrica.json) · [Manifest e impronte](dati/test-finale/v2/manifest-v2.json) · [Esiti delle verifiche](dati/test-finale/v2/verifica-riferimenti.json)

## Documenti del gruppo

- [Piano operativo](Piano%20operativo%20MiniPLE%20COBOL.docx) con procedura, verifiche e organizzazione del lavoro.
- [Materiali del corso](Materiali%20del%20corso.md) con tracce, scadenze e riferimenti.
- [Consegna e valutazione](miniple-challenge/docs/DELIVERABLES.md) con requisiti per proposta, relazione, artefatti e demo.
