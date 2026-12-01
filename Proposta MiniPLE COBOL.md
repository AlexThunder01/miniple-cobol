# Proposta di esperimento MiniPLE COBOL

**Traccia E · Fundamentals of Data Science · Bozza del 1 dicembre 2026**

Il gruppo verifica se il fine-tuning supervisionato del checkpoint MiniPLE 50B aumenta il numero di sottoprogrammi GnuCOBOL completati correttamente su esercizi nuovi. La proposta fissa l’ipotesi, le condizioni di confronto e il criterio di selezione. Il pilot sulla RTX 3090 serve a confermare memoria, tempi e configurazione operativa.

## Gruppo e ipotesi

- **Autori.** Alessandro Catania. Aggiungere i nominativi degli altri tre componenti prima della versione definitiva.
- **Domanda di ricerca.** Quanti esercizi GnuCOBOL mai usati nell’adattamento MiniPLE risolve al primo tentativo dopo il SFT?
- **Ipotesi.** Il SFT su coppie consegna–suffisso verificate aumenta il Pass@1 grazie a una maggiore aderenza al formato COBOL richiesto e a esempi accoppiati con soluzioni eseguibili. Campionare uniformemente le famiglie dovrebbe aiutare a generalizzare oltre quelle più rappresentate.
- **Metrica primaria e successo.** Il Pass@1 è la quota dei 50 esercizi finali che compilano e superano tutti i rispettivi casi nascosti nella prima generazione. L’ipotesi primaria riceve sostegno se l’SFT principale risolve più esercizi del controllo, ossia se la differenza appaiata è positiva. Riportare conteggi, differenza in punti percentuali ed esercizi guadagnati o persi. Un esercizio vale 2 punti percentuali.

## Controllo e intervento

| Condizione | Configurazione |
|---|---|
| Controllo | MiniPLE 50B con i pesi forniti dal corso, valutato al passo zero. |
| SFT principale | Aggiornamento di tutti i pesi. Campionamento uniforme delle famiglie, poi uniforme fra gli esempi della famiglia estratta. |
| Ablazione | Stesso aggiornamento, con campionamento uniforme delle righe. |

Per i due SFT tenere fissi checkpoint, split, formato, inizializzazione dell’ottimizzatore, schedule e budget di input reali. Confrontare anche il numero di target assistant e le famiglie osservate perché il campionamento cambia la lunghezza media e la frequenza delle esposizioni. Per la valutazione usare gli stessi prompt, tokenizer, criteri di arresto e impostazioni di generazione.

Nel SFT sono previsti **146.496.016 parametri totali, addestrabili e distribuiti**, con zero parametri ausiliari. Il controllo usa lo stesso inventario e zero parametri aggiornati. Con proiezione sul vocabolario intero, tutti i pesi densi partecipano alla predizione e il lookup PLE legge una sola riga per posizione. Con questa convenzione la stima è di **108.748.432 parametri attivi per token**. I pesi degli embedding di input e output sono condivisi. Il picco di VRAM sarà misurato nel pilot, con un obiettivo operativo iniziale di 22 GiB su 24 GiB.

## Checkpoint e dati

- **Checkpoint iniziale.** `baselines/50b/final_l3_mix.pt`, SHA-256 `957249a427b31e4237063cdc70d789551da6971c3da106a27a8c623d043a7898`. Budget ereditato **50 miliardi di token di pretraining**, registrato separatamente dal nuovo SFT. Caricare i pesi e inizializzare un nuovo AdamW e un nuovo schedule.
- **Tokenizer congelato.** 32.768 voci e contesto massimo 2.048. SHA-256 `78025606dd6a505cd74f4b187866bf5540ee83239131aa2f1ddefdfd2e104272`. Serializzare BOS, apertura utente, consegna, chiusura utente, apertura assistant, suffisso e chiusura assistant. Dopo lo shift di un token, calcolare la loss sul suffisso e sulla chiusura assistant, escludendo gli altri target e il padding.
- **Dati.** Export COBOL v2 da specifiche e generatori del progetto Qwen-COBOL. Training con **1.567 esempi e 594 famiglie**, pari a **824.876 posizioni in input e 350.416 target assistant** se ogni riga è letta una volta. Sviluppo v2.1 con **260 esempi e 105 famiglie**, pari a **138.944 posizioni e 58.890 target assistant**. Sono disponibili 920 casi funzionali di sviluppo. Gli split sono disgiunti per famiglia e il mix SFT è interamente COBOL. Il campionamento può ripetere esempi. Registrare le esposizioni effettive e le ripetizioni per ciascun braccio. [Impronte del training](dati/preparazione/v2/SHA256SUMS) · [Impronte dello sviluppo attivo](dati/preparazione/sviluppo-v2.1/SHA256SUMS)
- **Test finale.** Versione v2 con 50 esercizi e 529 casi nascosti. I test confrontano l’esecuzione con risultati attesi prodotti da oracoli separati. [Rubrica](dati/test-finale/v2/rubrica.json) · [Manifest del test](dati/test-finale/v2/manifest-v2.json)

## Budget e arresto

**Configurazione proposta da confermare nel pilot.** Seed 1337. BF16 con AdamW, learning rate massimo `5e-5`, warmup sul primo 5% degli aggiornamenti e discesa coseno fino a `5e-6`. Batch effettivo iniziale di 16 sequenze, microbatch 1 e accumulo 16. Il batch è dimensionato per ottenere più aggiornamenti sul piccolo corpus SFT e gli input per aggiornamento sono variabili. Lunghezze e ordine si preparano a seed fissato. Le sequenze intere possono formare un ultimo batch parziale.

Il tetto proposto è **1.649.752 posizioni di input senza padding per braccio**, circa due passaggi equivalenti del corpus. Con il seed e il sampler implementati sono previste 1.648.930 posizioni e 730.125 target assistant nel braccio per famiglia, 1.649.593 posizioni e 705.035 target nel braccio per riga. La differenza fra i budget di input è di 663 posizioni (0,0402%). Il trainer salva l’ordine integrale delle esposizioni. Accettare per l’ablazione uno scarto massimo dello 0,1%, da indicare con i conteggi esatti dei due bracci. Usare punti di validazione al passo zero, poi alla prima fine di aggiornamento a o oltre il 25%, 50%, 75% del budget, e al termine. Annotare l’eventuale superamento dei punti intermedi, la CE sui target assistant e le esposizioni effettive.

Salvare un checkpoint per ciascuna validazione SFT. Per ciascun braccio selezionare il checkpoint dopo almeno un aggiornamento con la CE assistant più bassa sui 260 esempi di sviluppo. Conservare il passo zero come controllo. A parità scegliere quello con meno token consumati. Arrestare al budget fissato o se il limite GPU assegnato viene raggiunto. Fermare il run e registrare il guasto in caso di memoria insufficiente o loss non finita. Un confronto di ablazione con budget disallineati va riportato con lo scarto effettivo.

### GPU e pilot

Una RTX 3090 da 24 GB, secondo l’assegnazione del corso. Stime di pianificazione, da ricalcolare con il throughput osservato e il tempo di valutazione e salvataggio.

| Attività | Stima GPU |
|---|---:|
| Pilot e controlli brevi | 0,25 h |
| Run SFT principale | 0,5–1,0 h |
| Ablazione | 0,5–1,0 h |
| Valutazioni finali e benchmark | 0,75–1,5 h |
| Totale stimato | 2,0–3,75 h |

Il pilot CPU verifica confini dei ruoli, shift, maschere, padding, normalizzazione su microbatch diversi, salvataggio e ricarica. Il pilot GPU, proposto per 20 aggiornamenti di prova, verifica che loss e gradienti siano finiti e misura throughput, memoria e durata della validazione. Controllare che il valutatore accetti un riferimento corretto e respinga almeno un suffisso con firma errata e uno con risultato errato. Registrare anche le prove fallite. [Collaudo CPU e comandi di esecuzione](docs/ESPERIMENTO.md)

## Valutazione finale

Dopo la selezione sullo sviluppo, eseguire le valutazioni finali sugli stessi 50 prompt con decoding greedy, arresto su `<|assistant_end|>` e limite proposto di 1.024 nuovi token entro il contesto. Calcolare Pass@1, accuratezza per prompt su 50 e accuratezza per singolo vincolo su 200. I vincoli riguardano il solo suffisso, la firma della procedura, `GOBACK` e la chiusura con l’identificativo corretto. La correzione è automatica. Riportare anche gli esiti di compilazione e di esecuzione per esercizio.

Per le capacità generali misurare la CE sui primi 262.144 target congelati e la suite zero-shot intera. Le metriche ufficiali sono HellaSwag `acc_norm`, PIQA `acc`, ARC-Easy `acc` e ARC-Challenge `acc_norm`. Raccogliere loss di training e sviluppo, metriche grezze, ore GPU, comandi effettivi e hash dei checkpoint.

**Incertezze.** Il dominio GnuCOBOL è circoscritto, un solo seed dà un’evidenza preliminare e il Pass@1 sui 50 esercizi è una misura appaiata e va letto insieme ai conteggi dei successi e dei fallimenti. La differenza fra i campionamenti va letta insieme alle esposizioni effettive dei target assistant. L’assegnazione GPU, il picco di memoria, il budget effettivo e la revisione del trainer si registrano prima dei run definitivi.

**Riferimenti e revisione.** Il punto di partenza del corso è `99aa2da1d91f8873be886a2662cdc4d8d21f2547`. Registrare la revisione del trainer, del valutatore e la configurazione effettiva per ogni run. [Traccia E](miniple-challenge/docs/TRACKS.md#e-instruction-tune-the-50b-base-model) · [Protocollo](miniple-challenge/docs/PROTOCOL.md) · [Template della proposta](miniple-challenge/templates/PROPOSAL.md)

## Registro degli esperimenti

| Run | Condizione | Seed | Posizioni in input e target assistant | Ore GPU | Stato | Decisione |
|---|---|---:|---|---:|---|---|
| Controllo | Checkpoint 50B | 1337 | 0 e 0 per il nuovo SFT | Da misurare | Da valutare | Misurare il punto di partenza |
| Pilot | Verifica del trainer | 1337 | Da registrare | Da misurare | Pianificato | Confermare memoria, throughput e budget |
| Principale | Campionamento per famiglia | 1337 | Da registrare | Da misurare | Pianificato | Selezionare sullo sviluppo |
| Ablazione | Campionamento per riga | 1337 | Da registrare | Da misurare | Pianificato | Confrontare i due criteri a budget comparabile |
