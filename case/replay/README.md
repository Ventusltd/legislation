# Dated IA6 land-rights replay

Both readers independently retrieve the same Electricity Act 1989 Schedule 4 paragraph 6 as published for 1 January 2024. A full XML scan locates one dated DocumentURI. The existing SQLite reader resolves an exact locator within the digest-addressed manifestation. Each reader opens the original fictional fixture and unresolved question and extracts the missing evidence from the stated facts. Neither reads the fixture’s expected conclusion. This experiment covers the land-rights question only. The fictional case and proposed IA6 reforms date from 2026. Historical retrieval alone cannot establish applicability to that scenario.

The Pipeline News release 202611232245 and REPD 12588 form an external documentary pointer. The experiment loads no project record and uses no fact about that project.

## Replay

From the repository root, retrieve the specimen once, then run offline.

```sh
curl -fLsS --max-time 90 -o act-2024-01-01.xml https://www.legislation.gov.uk/ukpga/1989/29/2024-01-01/data.xml
python case/replay/replay.py act-2024-01-01.xml
python -m unittest discover -s case/replay -p 'test_*.py' -v
```

The program pins the full XML, returned passage, original case file and question by SHA-256. A publisher reissue with different bytes requires a new specimen and receipt. Use a retained matching copy for exact historical replay. The measurement records a one-time SQLite build and seven alternating warm comparisons. Query byte counts measure the XML and JSON payload read by the program. SQLite metadata reads, physical disk traffic, HTTP transport overhead, host energy, and human or AI development costs are unmeasured. The official XML download happens before timing. Each full scan verifies the complete file, while each indexed read verifies the selected passage against its independent expected digest.

[Canonical IA6 fixture](https://github.com/Ventusltd/legislation/blob/eb8ff8ccf804cd38f3dc673a8edb5f1b62452829/case/ia6.json) · [Screening question](https://github.com/Ventusltd/legislation/blob/eb8ff8ccf804cd38f3dc673a8edb5f1b62452829/.cvaa/contracts/legal-evidence.json) · [Digest-addressed retrieval](../../engine/legal.py) · [Measured receipt](receipt.json) · [Parliamentary provision](https://www.legislation.gov.uk/ukpga/1989/29/schedule/4/paragraph/6/2024-01-01)
