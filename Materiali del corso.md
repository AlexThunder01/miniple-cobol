# Progetto finale MiniPLE

Il progetto presentato da Spinelli il **16 novembre 2026** chiede di verificare con un esperimento controllato un miglioramento a un modello linguistico da circa **146,5 milioni di parametri**, su **una RTX 3090 da 24 GB**. Il materiale include codice, tokenizer e validazione fissi, risultati di riferimento e modelli addestrati su 3 e 50 miliardi di token. I due checkpoint hanno la stessa architettura. [Post Project su Classroom](https://classroom.google.com/c/MjUzNzI0NDc4MjNa/m/MjU1NzQ3MDkzMzha/details), [slide MiniPLE nel repo del corso](miniple-challenge/presentation/MiniPLE_Challenge.pdf), [repository ufficiale](https://github.com/spindro/miniple-challenge).

## Gruppo, traccia e scadenze

Il **26 novembre** Siria Sannino ha pubblicato il modulo per comunicare gruppo e traccia. Per i primi due componenti il modulo richiede nome, cognome, matricola e indirizzo istituzionale. I campi del terzo e quarto sono facoltativi. Il nome del gruppo è facoltativo e, se scelto, va riportato nella relazione. Il modulo richiede una scelta fra le sei tracce e lascia facoltativo uno spazio per le note. Nell’annuncio del 26 novembre e nel modulo non è indicato un termine per la compilazione. [Modulo Teams & Track choice](https://forms.gle/wosPgqXseHpdaHsA9), [Stream Classroom](https://classroom.google.com/c/MjUzNzI0NDc4MjNa).

Le **discussioni** si tengono il **14, 17, 18 e 23 dicembre 2026**. L’esposizione e la capacità di spiegare il lavoro fanno parte della valutazione. La **relazione finale e il codice** vanno consegnati **entro il 29 dicembre 2026**. [Avviso di Spinelli del 16 novembre e date degli appelli](https://classroom.google.com/c/MjUzNzI0NDc4MjNa).

## Le sei tracce

| Traccia | Obiettivo e punto di partenza |
|---|---|
| A — Quality at equal tokens | Da inizializzazione casuale, ridurre la cross-entropy di validazione a parità di 2.999.910.400 token. |
| B — Token efficiency | Da inizializzazione casuale, raggiungere la soglia di validazione con meno token. |
| C — Training speed | Da inizializzazione casuale, raggiungere la stessa soglia in meno tempo su una RTX 3090. La misura include validazione e salvataggio del checkpoint utile. |
| D — Data mixtures | Da inizializzazione casuale, isolare l’effetto di una modifica a miscela, selezione o ordine dei dati. Il brief corrente chiede di dichiarare A, B o C come obiettivo primario e riportare anche i benchmark. |
| E — Instruction tuning | Partire dal checkpoint 50B, implementare il supervised fine-tuning e misurare la capacità di seguire istruzioni su dati separati e la conservazione delle capacità di base. |
| F — Italian model production | Adattare il checkpoint 50B a testi italiani oppure documentare un esperimento separato da zero. Misurare la qualità in italiano e la conservazione delle capacità in inglese. |

[Brief ufficiali delle tracce](https://github.com/spindro/miniple-challenge/blob/main/docs/TRACKS.md).

Per B e C il protocollo corrente fissa la soglia a **CE ≤ 3.0082439556717873** sul set di validazione congelato, con cross-entropy next-token sull’intero vocabolario. Per trovare il primo checkpoint valido si usano le validazioni programmate. Le slide introduttive riportano il valore storico **3.008161**. La fascia di dimensione del protocollo è **131.846.415–161.145.617 parametri totali** e il limite di B e C coincide con il budget esatto di A. [Protocollo corrente](https://github.com/spindro/miniple-challenge/blob/main/docs/PROTOCOL.md), [slide introduttive, pp. 4, 7–8](https://classroom.google.com/c/MjUzNzI0NDc4MjNa/m/MjU1NzQ3MDkzMzha/details).

Il repository rende disponibile il corpus 3B già preparato. Per A e B si può riusare il controllo fornito se coincidono le quattro impronte SHA-256 dei flussi di training e sono rispettate le altre condizioni di confronto del protocollo. Per C servono condizioni di misurazione comparabili, incluso il criterio di arresto. Il brief D e la slide sui dati descrivono enfasi diverse sulle metriche. Il protocollo del repository chiede un obiettivo A, B o C e il brief chiede di riportare i benchmark. [Repository e dati](https://github.com/spindro/miniple-challenge), [protocollo](https://github.com/spindro/miniple-challenge/blob/main/docs/PROTOCOL.md), [slide introduttive, p. 10](https://classroom.google.com/c/MjUzNzI0NDc4MjNa/m/MjU1NzQ3MDkzMzha/details).

## Elaborati e risorse

La proposta definisce ipotesi, controllo, variabile modificata, metrica, verifica di correttezza e criterio di arresto. Le istruzioni del repository chiedono codice e comandi riproducibili, relazione con ablation e limiti, log e grafici, checkpoint con hash e dimostrazione breve. Un risultato negativo è valido se il confronto permette di interpretarlo. [Modello di proposta](https://github.com/spindro/miniple-challenge/blob/main/templates/PROPOSAL.md), [modello di relazione](https://github.com/spindro/miniple-challenge/blob/main/templates/REPORT.md), [elaborati richiesti](https://github.com/spindro/miniple-challenge/blob/main/docs/DELIVERABLES.md).

Il 23 novembre Spinelli ha chiesto di eseguire la run finale su una RTX 3090 e ha indicato Modal come risorsa da esplorare. La guida di Bastiani copre noleggio su Vast.ai, configurazione SSH, VS Code, tmux, costi dello storage anche a istanza ferma e salvataggio dei risultati. [Guida Vast.ai nel materiale Classroom](https://classroom.google.com/c/MjUzNzI0NDc4MjNa/m/MjU1NzQ3MDkzMzha/details), [Stream Classroom](https://classroom.google.com/c/MjUzNzI0NDc4MjNa).
