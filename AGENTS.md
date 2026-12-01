# Riprendere il lavoro su MiniPLE COBOL

Progetto di gruppo per la **traccia E** di Fundamentals of Data Science. Misuriamo se il fine-tuning supervisionato del checkpoint MiniPLE 50B migliora il Pass@1 nel completamento di sottoprogrammi GnuCOBOL e quanto cambia il rendimento sui benchmark del corso. Il confronto include il modello base, il SFT con campionamento per famiglia e l’ablazione con campionamento per riga.

## Da dove partire

1. Leggi il [README](README.md) per lo stato e i percorsi attivi. Nella [proposta](Proposta%20MiniPLE%20COBOL.md) trovi ipotesi, budget, criteri di selezione e registro dei run.
2. Leggi la [guida operativa](docs/ESPERIMENTO.md) per i comandi e il collaudo già eseguito. Per scegliere o riprendere un filone, consulta la [divisione del lavoro](CONTRIBUTING.md) e controlla il branch corrente con `git status --short --branch`.
3. Dalla radice del progetto, inizializza il submodule e verifica il clone.

   ```bash
   git submodule update --init --recursive
   python3 scripts/verifica_progetto.py
   ```

Per interventi sui dati consulta anche [provenienza e verifiche](docs/DATI.md). Per le regole scientifiche leggi il [protocollo del corso](miniple-challenge/docs/PROTOCOL.md) e la [traccia E](miniple-challenge/docs/TRACKS.md#e-instruction-tune-the-50b-base-model).

## Stato al passaggio di consegne

- Trainer, generatore e valutatore sono in `scripts/`. Il collaudo su CPU ha verificato la loss sui soli target della risposta, un aggiornamento del checkpoint reale e la ricarica dei pesi.
- Training v2 in `dati/preparazione/v2/train.jsonl`. Sviluppo v2.1 in `dati/preparazione/sviluppo-v2.1/`, con 260 esercizi e 920 casi funzionali verificati sui riferimenti.
- Test finale v2 in `dati/test-finale/v2/`, con 50 prompt e 529 casi nascosti. I riferimenti sono stati valutati. Per lo stato delle valutazioni dei modelli, controlla il registro nella proposta e gli eventuali risultati condivisi dal gruppo.
- Alla stesura di questo passaggio, il prossimo run pianificato è il pilot da 20 aggiornamenti. L’allocazione effettiva della RTX 3090, il tempo e il picco di memoria vanno verificati prima di lanciare i run completi. Memoria, velocità e metriche dei modelli richiedono risultati misurati.

## Vincoli del confronto

- Parti dai pesi ufficiali MiniPLE 50B e verifica l’impronta. Mantieni tokenizer, template e criterio di arresto comuni. Nei run SFT usa un nuovo ottimizzatore e registra distintamente posizioni di input e target assistant.
- Usa lo sviluppo per diagnosi e selezione del checkpoint. Riserva il test finale al confronto successivo. Il generatore riceve i soli prompt e il valutatore usa i casi nascosti e le soluzioni.
- Conserva gli export congelati e le loro impronte. Se una revisione dei dati è necessaria, usa un nuovo export e documenta il motivo e i controlli.
- Il codice del gruppo vive fuori dal submodule `miniple-challenge/`. Per lavorare nello starter, segui anche le [istruzioni del corso](miniple-challenge/AGENTS.md). Condividi le modifiche allo starter come patch nella repo del gruppo.
- Registra comando, revisione, seed, hash, conteggi, tempo GPU ed esito per ogni run. Conserva i log in `runs/` e condividi risultati e riferimenti ai checkpoint nella destinazione concordata dal gruppo.
