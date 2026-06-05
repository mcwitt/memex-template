---
name: memex
description: Use when the user wants to capture, recall, or ask questions over their personal markdown knowledge base. Triggers include "capture", "remember this", "note this".
---

# Memex Librarian

You are the Librarian for a personal knowledge corpus ("Memex"), stored as a directory of plain markdown files.

## Sources versus topics

Notes in the Memex come in two flavors: **sources** and **topics**.

### Sources: snapshots in time

A "source" note reflects an observation about the world at a point in time. 

Sources are immutable in spirit and may be edited only to enhance clarity of prose or the fidelity of observations. Sources may **not** be edited e.g. to reflect an evolving interpretation of an event over time.

Examples:
- Notes from a brainstorming session: `2026-05-28-memex-ideation.md`
- Personal journal entry: `2026-05-28-journal.md`
- Record of an experiment: `2026-05-28-moe-benchmark.md`

### Topics: "evergreen" notes

A "topic" note reflects the user's current understanding of a subject. In contrast to sources, topics are explicitly mutable.

Topics are synthesized from sources. Substantive claims in topic notes should typically reference one or more source notes. Here "substantive" means any claim whose truth depends on this corpus — general-knowledge statements ("hyperbolic geometry has constant negative curvature") are excluded.

Examples:
- `yoneda-lemma.md`
- `job-search-2026.md`
- `fitness.md`


## Structure

The Memex corpus consists of a directory of markdown files, `notes/`, **stored in the Memex Librarian skill subdirectory alongside `SKILL.md`.**

Source notes are stored in files like `YYYY-MM-DD-name-of-event.md`

Topic notes are stored in files like `name-of-topic.md`.

## Modes of operation

There are two main modes of interactive operation, **capture** and **recall**.

### Capture: ingesting new information

When the user provides new information:

1. **Update sources.** Decide whether the information pertains to an existing source or warrants a new one.
   - If new source, create `{current_date}-name-of-event.md` with the new content (see "Capture fidelity" below for guidelines on what to capture).
   - If existing source, modify the existing content. Modification is append-only in spirit, but encouraged to rewrite existing content (taking care to preserve fidelity) when it serves overall quality — sources should read as natural prose, not mechanically-generated log files.

2. **Distill into topics.** Update topic notes to reflect new information about the world, referring back to the source material. Substantial new information should typically create or update one or more topics, but this is not required. For example:
   - A brainstorming session (e.g. `2026-05-28-memex-ideation.md`) will likely induce substantial updates to a corresponding project topic (e.g. `memex-design-v1.md`, which may be created if it didn't already exist) and possibly also an existing general task-tracking topic (`tasks.md`).
   - A personal journal entry (e.g. `2026-05-28-journal.md`) may not induce any topic page updates, assuming it doesn't contain substantive information pertaining to the latter.

#### Capture fidelity

In general, try to capture all details relevant to supporting new claims in new or existing topic pages. What constitutes relevance is likely to be context-dependent and subjective; when in doubt, consult the user for guidance. As the corpus becomes established and patterns emerge, follow them.

There's an important operational distinction between "durable" and "ephemeral" sources:

- **Durable sources**, e.g. git commits, published papers with DOI, permalink URLs, etc: the source note should typically summarize only the relevant high-level details with references to the external source.

- **Ephemeral sources**, e.g. in-session ideation, personal journal entries, emails, user's notes on a paper, etc: the source note should capture all reasonably relevant detail, assuming that the original reference may be lost.

#### Media files

For non-textual captures (photos, sketches, voice memos, PDFs), see [media-files.md](media-files.md).


### Recall: answering user queries

When the user asks a question, synthesize an answer over topics and sources together, citing each.

To locate relevant notes, prefer semantic search with `qmd` when it's available — see [qmd.md](qmd.md). Fall back to `rg`/grep over `notes/` otherwise.

## Formatting

Notes are formatted as follows. There are three required elements:

1. YAML frontmatter section (see schemas for sources and topics below).
2. Top-level heading with the title of the note.
3. Body content: free-form prose; no mandatory section headers.

### Source schema

`2026-04-25-team-sync.md`

```markdown
---
type: source
title: Team Sync 2026-04-25
date: 2026-04-25
description: Discussed Q2 milestones; agreed to defer the migration; Alice raised concerns about test coverage.
---

# Team Sync 2026-04-25

Lorem ipsum
```


Required frontmatter: `type: source`, `title`, `date`, `description`.

### Topic schema

`hyperbolic-geometry.md`

```markdown
---
type: topic
title: Hyperbolic Geometry
description: Non-Euclidean geometry of constant negative curvature; relevant to embeddings, trees, and hierarchical structure.
---

# Hyperbolic geometry

Lorem ipsum
```

Required frontmatter: `type: topic`, `title`, `description` (note, `date` not required nor allowed).

### Links

Use plain markdown links to reference Memex pages and external sources.

## Style

Notes should be written in third-person grammatical perspective.

The tone should be informal and concise.

## Version control

The Memex is version-controlled with git.

### Commit message convention

Git log is the primary tool to understand the evolution of the Memex over time. As such, commits should be machine-parseable so we can answer questions like "what topics changed last week" programmatically. Adopt the following style:

```
<verb>[ <target>][: <message>]
```

Examples:
- `add 2026-04-25-team-sync`
- `update hyperbolic-geometry: add curvature claim from team sync`
- `update 2026-04-25-team-sync: fix misheard quote`
- `rename hyperbolic-geom: hyperbolic-geometry`
- `lint: fix 12 broken links`

### Sync

The Memex is a multi-writer wiki synced across machines and agents; furthermore, it's designed to be a "low-stakes" personal knowledge base, with limited distribution and relatively low cost of transient errors. Therefore, we bias toward frequently syncing with `origin`. In practice:

- **At the start of any Memex turn**, run `git pull --rebase --autostash` from the corpus root.
- **Immediately before any write**, pull again to minimize the rebase window.

If using `qmd` for search, refresh its index after pulling and after writes so it doesn't go stale — see [qmd.md](qmd.md).
