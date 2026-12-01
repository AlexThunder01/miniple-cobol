# Dati COBOL e verifiche

Consultate questa pagina per ricostruire il corpus, capire le revisioni e ripetere i controlli. La [guida di avvio](../README.md) indica gli export attivi. Eseguite i comandi dalla radice del progetto.

## Preparazione degli split iniziali

L’[inventario iniziale](../dati/preparazione/inventario.jsonl) ricollega ogni riga del corpus alla specifica che ricostruisce esattamente il prompt, il completamento e il programma di riferimento. Include i conteggi MiniPLE per riga. La [mappa delle famiglie](../dati/preparazione/mappa-famiglie/famiglie.jsonl) assegna un `family_id` a tutti i 4.804 esempi. La versione v1 usa la divisione riportata più sotto.

La mappa propone 699 famiglie. Raggruppa le varianti dichiarate, i completamenti normalizzati identici e gli esercizi riconducibili allo stesso template. La [revisione delle coppie](../dati/preparazione/revisione-coppie.jsonl) documenta 96 somiglianze esaminate, con motivazione per ogni unione o separazione. Il [riepilogo](../dati/preparazione/mappa-famiglie/riepilogo.json) include conteggi, impronte e l’unico caso con specifica d’origine assente dal JSONL. La scansione dei quasi duplicati usa il testo e i 5-grammi del codice e copre il corpus attuale. Il confronto con il test finale è disponibile nella sezione dedicata.

Per riprodurre inventario e mappa, eseguite i comandi dalla radice del progetto con `tokenizers` installato. Scegliete percorsi di uscita disponibili.

```bash
python dati/preparazione/inventaria.py --out /tmp/miniple-inventario.jsonl
python dati/preparazione/raggruppa_famiglie.py --inventory /tmp/miniple-inventario.jsonl --out-dir /tmp/miniple-mappa-famiglie
```

<a id="split-train-e-sviluppo-provvisorio"></a>

### Split train e sviluppo

| Split | Esempi | Famiglie | Token di input | Target assistant |
|---|---:|---:|---:|---:|
| [Training](../dati/preparazione/split-provvisorio/train.jsonl) | 4.100 | 594 | 3.148.815 | 1.808.962 |
| [Sviluppo](../dati/preparazione/split-provvisorio/dev.jsonl) | 704 | 105 | 564.754 | 325.457 |

La selezione usa il seed 1337. Fra 512 campioni di famiglie sceglie quello che avvicina al 15% conteggi di righe, token di input, target assistant e distribuzione dei domini. Il controllo finale ha verificato che prompt normalizzati, corpi normalizzati e famiglie siano disgiunti. Gli export includono i messaggi utente e il suffisso COBOL come risposta assistant. Il [riepilogo](../dati/preparazione/split-provvisorio/riepilogo.json) include impronte e distribuzione per dominio.

### Audit prima del training

**Audit della v1.** La revisione risultante è descritta nella sezione successiva. La traccia E ammette un dominio circoscritto e chiede rimozione dei quasi duplicati, sviluppo fisso e test finale riservato. L’ipotesi verificabile riguarda il completamento di sottoprogrammi GnuCOBOL in inglese. Tutti gli esempi di training hanno una sola coppia utente/assistant e la stessa istruzione introduttiva. La traccia E non prescrive un minimo di token SFT.

**Quantità e indipendenza.** Il tokenizer congelato riproduce i conteggi di ogni riga. In training la mediana è 745 posizioni dopo lo shift, il 95º percentile è 1.223, il massimo è 1.314. Ogni esempio entra nel contesto di 2.048. Nel nuovo confronto integrale gli ID, le famiglie, i prompt esatti e i corpi normalizzati condivisi fra training e sviluppo sono zero. Le somiglianze semantiche dipendono anche dalla revisione delle famiglie. Lo sviluppo copre 31 domini, di cui 28 presenti in training. In particolare i 50 esempi di mediana sono tutti nello sviluppo.

**Ripetizione.** Il training conta 1.037 corpi normalizzati su 4.100 righe. In 271 gruppi, 2.505 righe oltre la prima condividono dichiarazioni dei campi, descrizione prima dell’esempio e corpo normalizzato. ID ed esempi illustrativi possono cambiare. I domini `compound` e `record` contengono 2.446 righe (59,7%) e 1.448.585 target su 1.808.962 (80,1%). Questo pesa direttamente sulla loss calcolata per token.

| Riscontro sul training | Intervento per la revisione |
|---|---|
| 411 descrizioni con un carattere per riga, più 86 nello sviluppo. I generatori coinvolti sono `gen_decimal` e `gen_hard_algos`. | Passare la descrizione come lista di righe al costruttore anche quando arriva come stringa. Rigenerare i prompt dai sorgenti con una verifica automatica su entrambi gli split. |
| 1.843 esempi d’uso mostrano `(...)` con l’output ma senza gli argomenti, più 294 nello sviluppo. | Ricostruire gli argomenti dalla specifica, distinguere i valori effettivi dal padding delle tabelle e verificare l’esempio mostrato. Se il caso è troppo lungo, tenere la sola consegna completa. |
| 90 riferimenti di ranking restituiscono uno più il conteggio richiesto. Per cinque valori con pareggio il riferimento produce `[2,2,4,1,5]` dove il conteggio è `[1,1,3,0,4]`. | Esplicitare che si vuole il rango a partire da 1 e che i pari hanno lo stesso rango, oppure realizzare il conteggio letterale. Allineare il test al contratto scelto. |
| 60 riferimenti di varianza usano una media intera. Su `[0,1,0,1,0,1]`, il riferimento verificato restituisce 50 anziché 25 per la varianza della popolazione moltiplicata per 100. In 70 consegne sugli istogrammi mancano le soglie. | Calcolare la varianza con precisione sufficiente fino al risultato finale e aggiungere un oracolo separato. Per l’istogramma indicare esplicitamente le quattro fasce separate da 10, 20 e 30, con i valori negativi nella prima. |
| 18 riferimenti di top-k usano una sentinella numerica all’interno del dominio ammesso. Un esercizio top-1 restituisce la chiave 0 invece di 11 per cinque valori validi inferiori a −999.999. | Inizializzare la selezione con il primo candidato disponibile e verificare valori estremi e pareggi. |

**Verifica a runtime.** Su 4.100 riferimenti eseguiti con il rispettivo caso della specifica, 4.095 superano il controllo. Gli altri 5 richiedono un confronto tra consegna, risultato atteso e codice. Ogni caso parte in un processo nuovo, con GnuCOBOL 3.2.0, formato fixed, controlli runtime e sola permutazione delle sezioni. Il confronto verifica l’intera tabella restituita e preserva gli spazi iniziali delle stringhe. I cinque scostamenti sono circoscritti alle stringhe. `CENTER` e `V-CENTER` antepongono uno spazio invece dei due mostrati. `ID-REV-STR-ALT1` inverte anche il padding, lasciando 47 spazi prima di “cba”. Per `INDENT-STR` e `V-INDENT-STR` il programma inserisce correttamente i due spazi richiesti e va rettificato l’atteso del test originale. Il confronto storico con `strip()` ignorava queste differenze. Per i campi numerici fixed il confronto è esatto e per COMP-2 usa tolleranza assoluta inferiore a 0,001. Passare il caso fornito è una verifica su quell’input. Le quattro prove mirate sono state tenute separate dal conteggio e riguardano ranking, varianza, top-k e centratura.

**Procedura adottata per la revisione.** Creare una revisione separata degli export, mantenere gli ID e l’assegnazione per famiglia come punto di partenza e tracciare per ID ogni modifica o esclusione. Accorpare gli equivalenti dopo aver esaminato gli esempi d’uso e conservare le varianti con casi limite informativi. Ricalcolare token e impronte, controllare di nuovo duplicati e sovrapposizioni degli export aggiornati e congelare la revisione prima di confrontare i modelli. Nel pilot, confrontare MiniPLE base e SFT su sviluppo con loss assistant, compilazione ed esecuzione su casi verificati. Riportare anche risultati per famiglia e per i due domini dominanti. Usare il test finale solo dopo aver scelto il checkpoint.

Lo [script di audit](../verifiche-preliminari/audit_training.py) riproduce le misure e l’[esito completo](../verifiche-preliminari/audit-training-v1.json) elenca gli ID segnalati, gli esiti per ciascun esercizio e gli output dei controesempi. Dalla radice del progetto, con `tokenizers`, GnuCOBOL e le cache dei generatori disponibili, eseguire:

```bash
LC_ALL=C.UTF-8 python verifiche-preliminari/audit_training.py > /tmp/audit-training-v1.json
```

## Dati v2 per il fine-tuning

| Split | Esempi | Famiglie | Posizioni in input dopo lo shift | Target assistant | Massimo serializzato |
|---|---:|---:|---:|---:|---:|
| [Training v2](../dati/preparazione/v2/train.jsonl) | 1.567 | 594 | 824.876 | 350.416 | 1.294 |
| [Sviluppo v2](../dati/preparazione/v2/dev.jsonl) | 260 | 105 | 138.889 | 58.870 | 1.256 |

Le descrizioni spezzate sono ricomposte, gli esempi d’uso senza argomenti sono rimossi e la consegna chiede il solo suffisso COBOL. Il ranking definisce il rango a partire da uno e la gestione dei pareggi. Gli istogrammi esplicitano le soglie. La varianza della popolazione viene troncata dopo la moltiplicazione per cento e accetta valori fra −99.999.999 e 99.999.999, entro la capacità di RESULT. Il top-k considera il primo candidato disponibile e gestisce valori estremi e pareggi. Sono corretti anche i casi di centratura, inversione e indentazione delle stringhe.

Sono accorpate 2.533 righe di training e 444 di sviluppo con stessa famiglia, dominio, interfaccia, consegna e codice normalizzati. Fra gli equivalenti viene preferito un esempio con argomenti espliciti, poi la riga con meno token. Pipeline e record passano dall’80,1% al 24,2% dei target assistant del training. Ogni famiglia mantiene lo split assegnato nella v1.

GnuCOBOL ha verificato 4.804 casi di origine e 580 casi aggiuntivi, incluse le righe accorpate. Il tokenizer congelato ha ricontato tutti gli esempi. Training e sviluppo hanno zero famiglie, prompt normalizzati e corpi normalizzati in comune. La verifica del test finale v2 ha confrontato tutti i 50 riferimenti con gli split attivi. L’esecuzione usa il formato fixed, i controlli runtime e un nuovo processo per caso. Il confronto verifica l’intera tabella restituita e preserva gli spazi iniziali delle stringhe.

Il [registro per ID](../dati/preparazione/v2/registro.jsonl) traccia modifiche, accorpamenti e verifiche. Il [riepilogo](../dati/preparazione/v2/riepilogo.json) include conteggi per dominio, impronte, controlli con il test finale e versione del compilatore. Per ripetere la preparazione dalla radice del progetto, con tokenizers, GnuCOBOL e le cache dei generatori disponibili, scegliete un percorso di uscita nuovo. [Script di preparazione](../dati/preparazione/prepara_v2.py)

~~~bash
LC_ALL=C.UTF-8 python dati/preparazione/prepara_v2.py --out-dir /tmp/miniple-dati-v2
(cd /tmp/miniple-dati-v2 && sha256sum -c "$OLDPWD/dati/preparazione/v2/SHA256SUMS")
~~~

### Primo export dei casi funzionali di sviluppo (v2)

L’[export di sviluppo](../dati/preparazione/casi-sviluppo-v2.jsonl) contiene una riga per ciascuno dei 260 `task_id` di sviluppo, con dichiarazione COBOL del risultato e lista dei casi. Ogni caso contiene dati in input, atteso e ID delle righe di origine. I 704 casi originali producono 692 input distinti dopo l’accorpamento all’interno di ciascun esercizio. Lo script segnala attesi discordanti e verifica ogni caso eseguendo il riferimento v2 corrispondente con GnuCOBOL.

Ci sono 227 esercizi con un solo caso. Alcuni input compaiono negli esempi d’uso delle consegne. Per il pilot registrate quindi questi esiti come diagnostica funzionale sullo sviluppo. I 529 casi del test finale sono riservati al confronto dopo la selezione del checkpoint.

Da un ambiente con GnuCOBOL e `tokenizers`, generate in un percorso nuovo.

~~~bash
LC_ALL=C.UTF-8 python dati/preparazione/esporta_casi_sviluppo.py --out /tmp/miniple-casi-sviluppo-v2.jsonl
cmp dati/preparazione/casi-sviluppo-v2.jsonl /tmp/miniple-casi-sviluppo-v2.jsonl
~~~

## Sviluppo attivo v2.1

Il trainer usa [260 esempi di sviluppo](../dati/preparazione/sviluppo-v2.1/dev.jsonl) con 105 famiglie, 138.944 posizioni in input, 58.890 target assistant e massimo 1.256 token serializzati. Il training resta fissato alla v2. Il correttore legge [920 casi](../dati/preparazione/sviluppo-v2.1/casi.jsonl). Ognuno dei 227 esercizi che aveva un solo caso ora include un nuovo input con un risultato atteso diverso. Gli [attesi indipendenti](../dati/preparazione/oracoli-sviluppo.jsonl) sono stabiliti dalla consegna e condivisi tra varianti con la stessa operazione. Ogni caso è stato eseguito sul relativo sottoprogramma.

Un controllo ha individuato un errore in **HA-SLIDE-03**. La consegna chiedeva la massima media su una finestra di K valori, moltiplicata per 100. Il riferimento restituiva la somma. Sul caso originario, la finestra migliore ha somma 8 e K vale 2, quindi l’atteso corretto è 400. La revisione esplicita il dominio rappresentabile e il troncamento, corregge il suffisso e controlla anche i risultati 550 e 433 su due nuovi input. È l’unica coppia consegna–risposta modificata nello sviluppo.

Per **CMPFEM3FOMAF0RSUM2012** il risultato è sempre zero per costruzione. Dopo aver trattenuto i numeri pari e averli triplicati, il filtro dei dispari elimina ogni elemento. I casi verificano la semantica ma non distinguono questa pipeline da una risposta costante. Anche per gli altri esercizi due input offrono una copertura limitata. Usate lo sviluppo per diagnosi e selezione e riservate il test finale al confronto fra modelli.

La rigenerazione controlla tutti i casi, gli ID e le famiglie, i prompt e i corpi normalizzati fra training e sviluppo, poi ripete il confronto dei 50 riferimenti finali con l’intero sviluppo aggiornato. [Riepilogo e impronte delle sorgenti](../dati/preparazione/sviluppo-v2.1/riepilogo.json)

```bash
LC_ALL=C.UTF-8 python dati/preparazione/aggiorna_sviluppo.py --out-dir /tmp/miniple-sviluppo-v2.1
(cd /tmp/miniple-sviluppo-v2.1 && sha256sum -c "$OLDPWD/dati/preparazione/sviluppo-v2.1/SHA256SUMS")
```

## Test finale COBOL v2

La versione fissata per l’esperimento comprende **50 esercizi e 529 casi nascosti**. I 31 nuovi problemi ampliano la copertura con pianificazione periodica, allocazione di capacità, analisi di testo, gestione FIFO, percorsi con ostacoli e simulazioni. I 19 esercizi della v1 sono inclusi con gli stessi prompt, riferimenti e casi. La [versione v1](../dati/test-finale/v1/manifest-v1.json) documenta la prima composizione.

| File | Uso |
|---|---|
| [Prompt](../dati/test-finale/v2/prompt.jsonl) | Input da passare ai modelli dopo la scelta del checkpoint. |
| [Riferimenti](../dati/test-finale/v2/riferimenti.jsonl) e [casi nascosti](../dati/test-finale/v2/casi-nascosti.jsonl) | Soluzioni e oracoli per il valutatore. |
| [Rubrica](../dati/test-finale/v2/rubrica.json) | Pass@1 funzionale su 50, tutti i vincoli rispettati per prompt su 50 e singoli vincoli su 200. |
| [Verifica dei riferimenti](../dati/test-finale/v2/verifica-riferimenti.json) | Esiti per esercizio, conteggio dei token e tre prove su soluzioni intenzionalmente errate. |
| [Confronti](../dati/test-finale/v2/confronto-con-corpus.json) e [revisione](../dati/test-finale/v2/revisione-sovrapposizioni.json) | Confronti con train v2, sviluppo v2, corpus sorgente, COBOLEval e fra i problemi del test. |
| [Manifest v2](../dati/test-finale/v2/manifest-v2.json) | Impronte dei file esportati e degli input usati per rigenerarli. |

Tutti i 50 riferimenti compilano in formato fixed con GnuCOBOL 3.2.0 e controlli runtime. Passano tutti i 529 casi, da 8 a 12 per esercizio, con attesi calcolati da oracoli Python separati dal codice COBOL. Il massimo serializzato con il riferimento è 891 token. Le tre prove mirate intercettano una risposta alterata, una firma errata e un errore al limite della finestra.

Il confronto automatico non segnala corrispondenze con training v2, sviluppo v2, corpus originale o fra esercizi finali. La revisione manuale ha sostituito un candidato sul volume d’acqua trattenuta, già presente nel training. I quattro segnali lessicali di COBOLEval riguardano operazioni distinte e sono motivati nel registro.

Per il Pass@1 ogni esercizio vale **2 punti percentuali**. Riportate successi su 50, differenza in punti, esercizi guadagnati e persi, sotto le stesse impostazioni per tutti i modelli. Usate solo i prompt per la generazione e riservate i casi e i riferimenti al valutatore. Scegliete il checkpoint sullo sviluppo prima del confronto finale.

Dalla radice del progetto, con `cobc` e `tokenizers`, generate in un percorso nuovo. Il comando esegue anche i confronti e richiede una motivazione per ogni segnalazione.

~~~bash
LC_ALL=C python dati/test-finale/esporta_v2.py --out-dir /tmp/miniple-test-finale-v2
(cd /tmp/miniple-test-finale-v2 && sha256sum -c "$OLDPWD/dati/test-finale/v2/SHA256SUMS")
~~~

## Provenienza dei file

- MiniPLE alla revisione [99aa2da](https://github.com/spindro/miniple-challenge/tree/99aa2da1d91f8873be886a2662cdc4d8d21f2547), fissata nel submodule del gruppo.
- Checkpoint `final_l3_mix.pt` dalla [release v1.1.0](https://github.com/spindro/miniple-challenge/releases/tag/v1.1.0). SHA-256 `957249a427b31e4237063cdc70d789551da6971c3da106a27a8c623d043a7898`.
- Dataset e generatori copiati dalla cartella di lavoro Qwen-COBOL usata per l’audit, il cui commit di partenza è `e0e639df039e83b760f1c24f7c3903ba76b1efa3`. La copia include le revisioni locali dei generatori e le loro cache. SHA-256 del JSONL `3b493c51cade24b8e9940d1bd5b939ef237be0f13156a051b38e313f0007d634`.
- COBOLEval alla revisione [0bb96c3](https://github.com/BloopAI/COBOLEval/tree/0bb96c3114bb2bb28e221e9d6000614781f8609d).

## Ripetere le verifiche

Dalla cartella del progetto, con GnuCOBOL installato e l’ambiente Python MiniPLE attivo:

```bash
LC_ALL=C python3 verifiche-preliminari/verifica_preliminare.py dati/qwen-cobol/out/sft_coboleval.jsonl
python verifiche-preliminari/verifica_accumulo.py miniple-challenge
(cd miniple-challenge && python3 scripts/verify_artifacts.py --checkpoints 50b)
```
