# UK infrastructure legislation

Laws governing grid, land, energy and data centre planning and execution in England and Wales, with coverage of Scotland and Northern Ireland.

[Open the legal evidence reader](https://ventusltd.github.io/legislation/legal-evidence/) · [Pipeline News project register](https://globalgrid2050.com/uk_renewables_pipeline/202611232245/) · [GridAtlas](https://ventusltd.github.io/gridatlas/)

For a solar, battery or wind project, use the project’s existing REPD reference to find candidate statutes, guidance and policy. Check the relevant provision, date, territory and evidence of the actor’s right before drawing a project conclusion. The MW figure and planning status describe the project. Each legal record identifies its publisher and the representation examined.

## Use the evidence

| Question | Starting point |
| --- | --- |
| Which publications cover a subject? | [Searchable catalogue and authority register](data/README.md) |
| What did this provision say in a particular edition? | [Selective statutory retrieval](engine/README.md) and [dated edition comparison](editions/README.md) |
| How do proposed changes affect a wayleave enquiry? | [IA6 baseline, Bill clauses and verified PDF](case/README.md) |
| Which Bill 176 provisions affect renewable, storage and network projects? | [Bill 176 section index](case/bill-176/README.md) |
| What evidence is missing for a fictional project? | [Eight research contracts and synthetic screening](contracts/README.md) |
| Which official listings have changed? | [Daily monitor](tracking/README.md) and [historical journal](https://github.com/Ventusltd/legislation/tree/tracking-history) |
| How do we catch unsupported conclusions? | [Legal screening tests](protections/README.md) |

## Existing REPD pipelines

DESNZ publishes the quarterly extract. Pipeline News presents the project register. GridAtlas supplies the map and Vicinity. The legal reader uses a project reference supplied by the originating app and joins it to legal research at reading time. This repository stores legislation, regulatory evidence and source pointers. Its daily collector reads official legislative and regulatory listings. The two app adapters are maintained in [apps](apps/).

[Official REPD publication](https://www.gov.uk/government/publications/renewable-energy-planning-database-quarterly-extract) · [App integration and acceptance thread](https://github.com/Ventusltd/neural-link-between-agents/issues/105)

## Reproduce

Run from this repository with Python 3.11+ and Node.js 20+.

```sh
python tools/verify.py
python data/verify_catalogue.py
python engine/legal.py search wayleaves
python editions/compare.py
python case/verify_ia6.py --online
```

The first catalogue contains 47 instruments and six separate policy or regulatory references. All 47 original introduction XML responses are available offline. One complete Act as enacted supports offline provision retrieval. The tracker has separate coverage limits for rolling publication windows. Source availability, amendment verification and applicability are recorded independently.

The project’s own material and the official publications have separate rights. Each source record identifies the applicable attribution or terms. [Research and development diary](diary/2026-11-28.md) · [Neural Link coordination](https://github.com/Ventusltd/neural-link-between-agents/issues/104)

The [IA6 selective retrieval experiment](case/replay/README.md) compares one dated provision and one fictional evidence question. Pipeline News REPD 12588 and its source edition are external references only. Both readers recovered the same paragraph and the same missing evidence.
