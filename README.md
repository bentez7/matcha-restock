# matcha-restock

Checks four Yugen Kyoto matcha tools about every 10 minutes using GitHub Actions and
sends an [ntfy](https://ntfy.sh) push alert when one comes back in stock.

- Products are listed at the top of `check.py`.
- The ntfy topic is stored in the repo secret `NTFY_TOPIC`.
- `state.json` remembers what was in stock last run so each restock alerts once.
- Run a check by hand: **Actions → Check matcha restock → Run workflow**.
- Stop it: **Actions → Check matcha restock → ⋯ → Disable workflow**.
