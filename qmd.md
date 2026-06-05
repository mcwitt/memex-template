# Semantic search with qmd

`qmd` ("Quick Markdown Search") gives the Librarian hybrid lexical + semantic search over the corpus. **Prefer it for recall whenever it's installed** (`command -v qmd`); otherwise fall back to `rg`/grep over `notes/`.

It works off a local index (SQLite + vector embeddings) that must be refreshed when notes change — see [Keeping the index fresh](#keeping-the-index-fresh).

## One-time setup

From the corpus root (where `SKILL.md` lives), register `notes/` as a collection and build embeddings:

```sh
qmd collection add notes --name memex   # index notes/**/*.md
qmd embed -c memex                       # build vector embeddings (first run downloads a small local model)
```

Confirm with `qmd collection list` or `qmd status`. Setup is per-machine — the index lives outside the repo (default `~/.cache/qmd/`), so it is never committed and each checkout builds its own.

## Querying (recall)

`qmd query` is the recommended path: BM25 + vectors + automatic query expansion and reranking.

```sh
qmd query "how did the moe benchmark turn out" -c memex   # hybrid semantic search
qmd query "..." -c memex -n 10                            # more results (default 5)
qmd query "..." -c memex --format files                  # paths only, for follow-up reads
```

Variants and retrieval:

```sh
qmd search "exact phrase" -c memex     # BM25 keywords only — no model, fast, works without embeddings
qmd vsearch "fuzzy idea" -c memex      # vector similarity only
qmd get notes/2026-05-28-journal.md    # show a doc (line-numbered); add :START[:COUNT] for a range
qmd multi-get 'notes/2026-05-*.md'     # batch-fetch by glob or comma-separated list
```

To steer retrieval, pass a typed query document instead of a plain string — `lex:` lines do keyword search, `vec:`/`hyde:` do semantic search, and an optional `intent:` line hints the domain:

```sh
qmd query $'lex: moe benchmark\nvec: mixture-of-experts throughput\nintent: experiment results' -c memex
```

Run `qmd --help` for the full grammar and remaining flags. Note: without embeddings, `qmd query` still runs but degrades to lexical search and prints a warning — use `qmd search` directly if the embedding model isn't available.

## Keeping the index fresh

The index does **not** update itself. After any change to `notes/`, re-index and re-embed:

```sh
qmd update            # detect added/changed/removed files (by content hash) and re-index
qmd embed -c memex    # embed the new/changed docs (incremental — only what changed)
```

`qmd update` re-indexes the keyword (FTS) side but does **not** embed; it prints how many docs still need vectors, and `qmd status` shows the pending count. Always follow `update` with `embed` so semantic search reflects the changes.

Fold this into the existing sync discipline (see SKILL.md → Version control → Sync):

- **After capture/edits**, before treating the turn as done: `qmd update && qmd embed -c memex`.
- **After the start-of-turn `git pull`**: same — `qmd update && qmd embed -c memex` — so recall reflects what other writers synced.

Housekeeping: `qmd embed -f` forces a full re-embed (e.g. after changing the embedding model); `qmd cleanup` vacuums the DB and clears caches.

> Optional: `qmd collection update-cmd memex 'git pull --rebase --autostash'` makes `qmd update` run the pull itself before re-indexing. Don't rely on the `qmd update --pull` flag — it is a no-op in current versions; pull explicitly (as the skill already does) or via `update-cmd`.
