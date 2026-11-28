# Compare three published editions of the necessary wayleave provision

Run `python editions/compare.py` to reproduce the changes in Schedule 4 paragraph 6 of the Electricity Act 1989. The index holds a hash of each whitespace-normalised CLML Text block, in publisher order. Original and January 2020 have identical block sequences. Two blocks changed and one was inserted between the January 2020 and January 2024 editions. A difference in editorial markup, numbering or legal effect can require separate review.

To independently verify the projections, download each manifest source_url as its edition name followed by .xml in a temporary directory and run `python editions/compare.py --source-directory DIRECTORY`. The verifier checks the original byte digests, publisher identities and each block. Version-specific official references and hashes preserve the evidence without republishing editorial identifiers which triggered a repository scanning rule.
