# Official source catalogue

The 28 November 2026 edition records 47 legislative instruments, 16 publishing authorities and six separately classified regulatory and policy references. Candidate instruments were selected by subject. Each catalogue title and external identity was checked against the publisher's XML. The catalogue also indexes England, Wales, Scotland and Northern Ireland where the XML supplies an extent.

## Retrieve one source

Look up an instrument in `catalogue.json`, then extract its introduction XML from `introductions-20261128.zip` using the row's SHA-256 followed by `.xml`. ZIP central-directory lookup decompresses only the named member. The archive preserves all 5,644,885 XML bytes received from the publisher. Verify the evidence offline with `python data/verify_catalogue.py`. For legislation in a specific year and section, follow the publisher's dated provision and check commencement, amendments, territorial application, exceptions and savings.

## Reading the fields

* `id` follows the publisher's permanent instrument identity. Older Acts may have regnal-year identifiers. `external_id` preserves the publisher's exact URI.
* `subjects` are editorial discovery terms. Instruments returned by a subject search require a provision-specific applicability assessment.
* `jurisdiction` expands the document-level territorial extent code. A Wales-specific enactment may extend to England and Wales and apply to Wales. `applicable_territory` remains null pending that separate check.
* `enactment_date` and `made_date` come from the publisher's named XML elements. Publication, commencement and repeal have separate fields. Null means unverified. `published_commencement_entries` preserves the publisher's document-level entries, with their original attribute names. A commencement order or a transitional provision can determine a different outcome for a specific section.
* `responsible_authority` identifies the legislating body for primary Acts where identified. For delegated legislation, review the maker in the instrument and its preamble.
* `source_representation` and `source_version_start` describe the retrieved editorial version. `observed_versions` lists the publisher's linked version suffixes. These are edition locators, and may omit dates. `unapplied_effect_entries` counts editorial entries in that XML response. A count of zero supplies no assurance of completeness. Follow `changes_url` to investigate subsequent or outstanding changes. The original instrument is separately addressed by `original_version_url`.
* `snapshot_sha256` authenticates the exact introduction XML, including metadata, as received on `retrieval_date`. It binds only the retrieved representation. Previous snapshots should remain addressable when a later edition is added.
* `regulatory-references.json` distinguishes draft policy, consultation, regulator frameworks, parliamentary research and government responses. Each entry points to its official page and records the digest of its observed HTML. HTML presentation can change independently of policy substance.
* `authorities.json` lists official publishers and the document classes to investigate. The availability check used HTTP HEAD. HTTP 403 was retained for HSE and NESO. An authority landing page alone supplies no evidence of a specific legal instrument or obligation.

Contains public sector information licensed under the Open Government Licence v3.0. The National Archives identifies exceptions in its list of contributors. Source links and attribution travel with each record. The archive contains structured introductions and metadata. Original legal analysis, metadata annotations, and retrieval tooling are distinct from Crown copyright material.

[Legislation sources](https://www.legislation.gov.uk/) · [Reuse licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) · [Contributors and exceptions](https://www.legislation.gov.uk/contributors)
