# Revline ChatGPT product feed

Converts Revline's Odoo product feed (Google Merchant Center XML) into the ChatGPT product feed format and publishes it on GitHub Pages every day.

- **Source:** the Odoo feed "Parts & Tuning (English)" (`product.feed` id 1), stored as the repository secret `FEED_URL`. Odoo rebuilds it daily at 00:00 UTC.
- **Schedule:** daily at 01:30 UTC, on every push to `main`, and on demand from the Actions tab (Run workflow).
- **Output:** `https://<owner>.github.io/<repo>/products.jsonl.gz`. Paste this into ChatGPT Business Hub → Add products → Use a hosted URL.
- **Fixed values** (top of `convert.py`): brand `Aftermarket`, seller `Revline Motors`, store and target country `CY`, search on, checkout off.
- **Safety:** if the Odoo feed can't be read or has fewer than 100 products, the run fails and the last good file stays published. GitHub emails the repository owner when a run fails.
- **Schedule keep-alive:** GitHub disables scheduled workflows in public repositories after 60 days without activity. Each run re-enables its own workflow, which resets that timer.

Run locally:

```bash
FEED_URL="<odoo feed url>" python3 convert.py
```
