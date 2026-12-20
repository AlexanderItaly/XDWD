# XDWD trend backtest

Notebook Colab per analisi trend long/flat sull'ETF **Xtrackers MSCI World UCITS ETF (XDWD)**.

## Uso in Colab

1. Apri `XDWD_trend_backtest.ipynb` in Google Colab.
2. Aggiungi i segreti Colab `TWELVE_DATA_API_KEY` e `ALPHA_VANTAGE_API_KEY` se disponi delle chiavi free.
3. Esegui le celle: il loader prova **Twelve Data → Alpha Vantage → Yahoo Finance**.

Le chiavi non vengono stampate. Verifica che la fonte scelta copra realmente XDWD e calibra `COST_BPS` su spread, commissioni e slippage reali.

## Validazione statica

```bash
python validate_notebook.py
```

Lo script controlla il JSON del notebook e la sintassi di tutte le celle di codice.

> Ricerca didattica, non consulenza finanziaria.
