# Shot list

| Scene | Timecode | Track | Specification | Transition | SFX |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 01 | 00:00–00:08 | Motion graphics | Nine Northstar cards: orders, payments, settlement line, invalid `12O.50`. Board `#19281f`, paper values `#f0d477`. Cards rise with ease-out. Camera stays locked. | Crossfade 0.25s | Kick on card entries; title hit at 0:04 |
| 02 | 00:08–00:20 | Motion graphics | Nodes: Source systems, Ingestion, Canonicalization, Matching engine, Evidence, Financial analysis, Exceptions, PostgreSQL, Application API, Web UI. Lines drawn behind labels. Success path to Evidence; danger path to Financial analysis. Slow zoom. | Whoosh into CLI | Architecture impact at 0:08 |
| 03a | 00:20–00:25 | Real CLI capture | `mizan ingest` output: 18 valid, 1 invalid, 1 technical issue. Terminal uses Noto Sans Mono. Callout chips after 0:22. | Cut | Confirmation blip near 0:24.6 |
| 03b | 00:25–00:30 | Real CLI capture | `mizan canonicalize`: COMPLETED, 18/18. | Cut | Confirmation blip near 0:29.6 |
| 03c | 00:30–00:38 | Real CLI capture | Execute leaves the run Open. Open inspection, finalize to `PARTIALLY_COMPLETED`, show 6 confirmed / 1 ambiguous / 3 unmatched / 10 engine-evaluated. | Cut | Impact at 0:30; blip near 0:37.4 |
| 03d | 00:38–00:44 | Real CLI capture | Evidence list of 10 packets, then packet inspection. Provenance `engine_evaluated`. | Cut | Blip near 0:43.4 |
| 03e | 00:44–00:52 | Real CLI capture | Analyze output includes `amount_difference=50.00 EGP`. Chips: 400.00 / 350.00 / 50.00. | Whoosh | Blip near 0:51.2 |
| 04 | 00:52–01:04 | Motion graphics | Same architecture. Accent marker follows Source → Ingestion → Canonicalization → Matching → Evidence → Financial analysis → Web UI. | Crossfade | Impact at 0:52 |
| 05 | 01:04–01:18 | Real UI footage | Ken Burns on Overview, Results, evidence packet for NS-REF-1004, Exceptions, Analytics. Same persisted run. | Match cuts | Impact at 1:04 |
| 06 | 01:18–01:25 | Real UI + titles | Fast cuts across ingestion, results, exceptions, analytics, overview. Lower bar keeps labels readable. | Whoosh | Rising groove |
| 07 | 01:25–01:30 | Motion graphics | Logo scale-in, MIZAN, Financial Reconciliation Engine, closing line. | Final hit | Climax at 1:25 |

CLI commands and values are taken from `demo/capture/cli/`. UI frames are taken from `demo/capture/ui/`. No AI-generated terminal or interface is used.
