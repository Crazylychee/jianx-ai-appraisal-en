# Catalog data

`data/catalog.json` holds categories, brands, and index data. `data/catalog-parts/` holds series and appraisal points in chunks. `scripts/catalog_query.py` reads and merges them. The catalog comes from the production environment `https://jianx-shechao.turingsenseai.com`.

**Do not open these files directly**; use:

```bash
python scripts/catalog_query.py resolve --kind 包袋 --brand 汤丽 --series Eleanor
```
