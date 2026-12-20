# Ricerca strategie XDWD

## Metodologia

- Dati Yahoo Finance `XDWD.DE`, giornalieri, 2015-01-02 → 2026-12-17 (3038 righe).
- Costi ipotizzati: 5 bps per cambio posizione; allocazione 100%; liquidità con rendimento 0% nel walk-forward base.
- Griglia predefined: SMA 150/200/250/300, crossover 20/200, 50/200, 50/250, 50/300, 20/250, Donchian 20/60/120/252 e momentum 126/252.
- Walk-forward annuale 2018-2026 con training expanding; selezione per Calmar con almeno 10 operazioni di training; valutazione out-of-sample sul year successivo.
- Test aggiuntivi: varianti long/short e liquidità con rendimento ipotizzato del 2% e 3%.

## Risultati

### Periodo completo

Miglior strategia della griglia: **Cross50_300**, CAGR **6,23%**, MaxDD **-33,55%**, Sharpe **0,53**, 12 operazioni.

Buy & Hold: CAGR **11,47%**, MaxDD **-33,55%**, Sharpe **0,77**.

### Walk-forward out-of-sample

OOS chained: CAGR **4,50%**, MaxDD **-30,48%**, Sharpe **0,40**.

Buy & Hold OOS: CAGR **12,04%**, MaxDD **-33,55%**, Sharpe **0,80**.

### Test aggiuntivi

- Miglior long/short: **Cross50_250_LS**, CAGR **1,23%**, MaxDD **-44,93%**.
- Con liquidità al 3%: miglior **Cross50_300**, CAGR **7,85%**, ancora sotto il buy & hold.

## Conclusione

Nessuna strategia della griglia testata batte robustamente il buy & hold. Non ho selezionato un “vincitore” artificialmente per overfitting. Possibili successivi passi: paper trading, costi reali, yield di cassa realistico e confronto su più asset.

> Ricerca didattica, non consulenza finanziaria.
