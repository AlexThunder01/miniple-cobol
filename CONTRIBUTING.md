# Lavorare insieme su MiniPLE COBOL

Partite da `main` e aprite una pull request per ogni modifica che il gruppo deve rivedere. Nei comandi della [guida di avvio](README.md#avvio-da-un-clone) trovate la verifica da eseguire su un clone.

| Filone | Primo risultato da integrare | Ramo suggerito |
|---|---|---|
| Dati e test | Controllare le impronte di train, sviluppo e test v2, gestire le revisioni dei dati e documentare eventuali cambiamenti. | `dati/verifica-v2` |
| Trainer SFT | Caricare il checkpoint 50B e i due JSONL, implementare serializzazione, loss assistant, contatori e salvataggio, poi riprodurre un test su CPU. | `sft/trainer` |
| Valutatore COBOL | Valutare il suffisso grezzo, compilare ed eseguire su sviluppo, produrre un esito per esercizio con errori distinguibili. | `eval/cobol` |
| Benchmark e integrazione | Preparare i comandi dei quattro benchmark ufficiali, la misura della loss generale e la tabella per il confronto base/SFT. | `eval/benchmark-corso` |

Chi lavora sul trainer e sul valutatore concorda per primo i marcatori di ruolo, lo stop e il formato delle generazioni. Per il collaudo iniziale usate lo sviluppo con i relativi casi funzionali, collegati per `task_id`, oppure riferimenti di prova come NET-PAY. Per il confronto finale passate esclusivamente i 50 prompt congelati ai modelli dopo aver scelto il checkpoint sullo sviluppo. I casi nascosti e le soluzioni servono al valutatore. [Casi di sviluppo](dati/preparazione/casi-sviluppo-v2.jsonl) · [Proposta e registro delle condizioni](Proposta%20MiniPLE%20COBOL.md)

Mettete il codice nuovo del gruppo al livello della repo di progetto. Il checkout `miniple-challenge/` è il codice del corso fissato a un commit. Se serve correggere un file del corso, condividete la patch nella repo del gruppo e marcate nella relazione la revisione da cui parte. Per il codice del corso valgono anche le istruzioni nel checkout. [Indicazioni MiniPLE](miniple-challenge/AGENTS.md)

Nella pull request indicate il risultato atteso, il comando eseguito e la prova ottenuta. Registrate per ogni run revisione del codice, configurazione, seed, impronte, token reali, target assistant, GPU e ore, esito e decisione. Tenete le uscite grezze voluminose in `runs/` e i checkpoint nella destinazione concordata dal gruppo o dal corso, registrando URL e SHA-256 nel registro. [Elaborati del corso](miniple-challenge/docs/DELIVERABLES.md)
