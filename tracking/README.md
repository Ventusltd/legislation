# Daily UK energy and infrastructure listing monitor

The monitor records evidence that a publisher listed an item. Each observation records its supplied identifier, title, source URL, document type and timestamp where present. A listed commencement order is a lead for provision-level examination. A disappeared item proves neither withdrawal nor repeal.

Run `python3 tracking/track.py /path/to/journal` from the repository root. All runtime dependencies are in Python's standard library. Run `python3 -m unittest discover -s tracking -v` for the offline fixtures.

## Coverage

| Source | Selection and limits |
| --- | --- |
| The National Archives new legislation Atom feed | One latest page covering Westminster and devolved instruments. Titles are filtered for the infrastructure subjects in the code. Amendment and commencement titles are labelled as candidates. |
| The National Archives editorial effects publication log | One latest affected-items page, filtered on title. An editorial event can follow the legal event it describes. |
| GOV.UK search API | Fifty most recently updated items per configured query. DESNZ includes its complete set of document types, while Environment Agency, Planning Inspectorate and CMA queries target infrastructure or energy. Official publisher classifications distinguish consultations, decisions and guidance when supplied. |

See the [publication log conventions](https://legislation.github.io/data-documentation/api/publication-log.html), [new legislation listings](https://www.legislation.gov.uk/new), [GOV.UK search API documentation](https://docs.publishing.service.gov.uk/repos/search-api/using-the-search-api.html) and [exact queries](sources.json).

Independent Ofgem publications and devolved government policy and consultation portals require separate coverage. Consult the official [Ofgem publications library](https://www.ofgem.gov.uk/publications), [Scottish Government](https://www.gov.scot/publications/), [Welsh Government](https://www.gov.wales/consultations) and [Northern Ireland Department for the Economy](https://www.economy-ni.gov.uk/consultations) for those records. Rolling windows and title filters can miss relevant material. A total loss of window overlap is recorded in the receipt; rollover within a window or changes below the first page can also go undetected.

## History and recovery

The scheduled job runs daily at 03:37 UTC. An authorised manual dispatch or a change to the tracker on main also runs it. Pull requests run the offline fixtures with read-only permissions. Only the default-branch monitoring job receives write permission. It commits observations to the separate tracking-history branch by ordinary fast-forward push.

- Each immutable object contains listing metadata. Its address is the SHA-256 of the exact JSON bytes including the trailing newline.
- Each timestamped receipt records source outcomes, response sizes, changed object addresses, previous-window versions where known and possible gaps. Initial inventory is labelled separately.
- The mutable checkpoint holds the latest bounded listing window, object pointers, response digest and HTTP validators. A failed source retains its previous checkpoint; successful sources advance independently. A retry can reuse any objects already written.
- A response of 304 skips body transfer. Equal 200-response digests skip parsing. Source outages are recorded and fail the workflow after successful observations are committed. Rerun after a transient outage. A rejected push requires a fresh run against the latest journal head.
- Each listing is capped at 1 MiB and 250 entries. GET attempts are capped at two per source with a 12-second socket timeout; rate limits defer to a later run. A 64 MiB logical JSON archive watermark reserves space before collection. At the watermark collection stops for review, retaining history. Git object storage and protocol overhead are outside this estimate.
- Capture covers source listings only. Original regulatory publications and dated statutory text require their own verification and rights review.
