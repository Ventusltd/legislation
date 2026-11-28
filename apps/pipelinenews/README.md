# PipelineNews project evidence

The homepage selected PipelineNews V9.76 on 28 November 2026. Its manifest identifies DESNZ Q3 2026, 7,775 in-scope REPD records and 16 project partitions. The register is published in the October 2026 edition. Report edition, row update, planning submission, planning decision and operational dates are separate fields.

The LEGISLATION reader accepts the source edition, REPD reference and the selected row's context. The producer resolves the row from its existing register and supplies recognised country, technology, status and evidenced MW. The receiver can link back to a register search for the same REPD reference. A search can return several matching rows. The adapter uses the numeric REPD identity to check the selected row. Country supplies a discovery hint. Legal applicability still needs independent evidence.

Run `python apps/pipelinenews/replay.py` to fetch and verify the manifest and the single partition identified in `contract.json`. It resolves REPD 9873 by identity and prints the return URL. Only the identity and source receipts are stored here. Runtime project links reuse the project already in the producer's memory.

[Live register](https://globalgrid2050.com/uk_renewables_pipeline/202611232245/) · [Canonical manifest](https://globalgrid2050.com/uk_renewables_pipeline/202611232245/data/v9.1/build_manifest.json) · [Pinned producer renderer](https://github.com/Ventusltd/globalgrid2050/blob/58e003ee77c4e90b6ee9c8a0e7b042218a2dba28/uk_renewables_pipeline/202611232245/scripts/plugins/projects-v9-8.js) · [Producer candidate and acceptance checks](https://github.com/Ventusltd/globalgrid2050/pull/242)
