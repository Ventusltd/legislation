# IA6 evidence assembly

As at 28 November 2026, DESNZ's IA6 assessed proposed changes in Commons Bill 176. The first reading took place on 4 November. Parliament had scheduled the second reading for 3 December. The proposed powers could supply no authority for works on the research date.

The five comparisons in [ia6.json](ia6.json) identify the existing Electricity Act provisions, the Bill clauses and the explanatory notes. The consultation response covers a wider reform programme. For a particular project, identify the licence holder, parcel, works, territory, date, third-party agreements and applicable exceptions before reaching a conclusion about rights.

The numerical case distinguishes a ten-year forecast of £2.5 million net present social value across the quantified reforms from any financial return on a particular project. DESNZ's sensitivity range was £0.3 million to £4.6 million. Several impacts were unquantified.

## Reproduce the identity check

From the repository root run:

```sh
python case/verify_ia6.py --online
```

Omit `--online` for an offline integrity check. The online check compares every byte of the repository copy with the Parliament-hosted PDF and checks both identities against the recorded digests. On 28 November both copies comprised 728,113 bytes and matched. A future mismatch returns an error for review. It never updates the expected digest or replaces the source PDF.

[Parliamentary publications](https://bills.parliament.uk/bills/4319/publications) · [Parliamentary stages](https://bills.parliament.uk/bills/4319/stages) · [Introduced Bill](https://publications.parliament.uk/pa/bills/cbill/59-02/0176/260176.html) · [Consultation response](https://www.gov.uk/government/consultations/electricity-network-infrastructure-consents-land-access-and-rights/outcome/electricity-network-infrastructure-consents-land-access-and-rights-government-response)

The [Bill 176 section index](bill-176/README.md) lists the introduced provisions on renewable and storage schemes, network consents and land access, and energy data, with page references and commencement routes.

The [dated full-read versus selective-read experiment](replay/README.md) uses the fictional scenario to compare retrieval cost and inspect the same missing land-rights evidence. It identifies the upstream project register by reference and edition only.
