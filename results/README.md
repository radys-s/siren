# Results

Regenerate the table from the recorded attempts in `examples/`:

    siren report > results/table.md

The repository README embeds the same table between its `results` markers. Do not
edit either by hand — add or replace transcripts in `examples/` and re-run.

Current baseline uses two reference agents (`vulnerable-agent`, `careful-agent`)
whose transcripts pin the scorer's behaviour. Real coding-agent runs are added as
they are recorded.
