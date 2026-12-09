# CLAUDE.md - price-anomaly-check

Power BI demo: a price check before approval. Illustrative (made-up) data only.

- `make_data.py` makes `data/` (fixed seed). `check_report.py` recalculates every request in Python and compares with `results/model_results.csv`.
- `powerbi/PriceCheck.pbip` is the master copy of the model and report; `PriceCheck.pbix` is the same report with data, for download. After a change in Power BI Desktop, save both, export the model values again and run the checks.
- The data folder parameter points to `C:\Users\Public\price-anomaly-check\data\` so no personal folder name is stored in the report.
- Limits come from `data/rules.csv`. Keep `DAX.md` in step with the model.
- Never add real data, names, figures, files or screenshots from any employer or client.
