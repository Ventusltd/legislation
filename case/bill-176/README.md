# Bill 176 section index

The House of Commons ordered the Energy Independence Bill to be printed on 4 November 2026 as Bill 176 (59/2). [bill-176.json](bill-176.json) indexes 33 provisions in the introduced text that relate to renewable and storage projects, electricity network infrastructure and energy data. Each record gives the section, title, Part and Chapter, its PDF and printed pages, a paraphrase of no more than 60 words, the Acts it amends and its commencement route under section 185. The Bill is a proposal. It supplies no authority for works, payments or rights unless and until it is enacted and the provision is commenced.

| Subject | Sections |
| --- | --- |
| Renewables obligation, certificate purchase obligation, feed-in tariffs | 1, Schedule 1, 2, 3, 103 |
| Guarantee of origin certificates | 4 to 7 |
| Community benefits and community energy (Part 5) | 117 to 120 |
| Overhead line consents, wayleaves, street works, entry and tree work (Part 7 Chapter 1) | 136 to 141 |
| Transmission licence exemptions, commissioning period, offshore fees (Part 7 Chapter 2) | 142 to 144 |
| Storage, flexibility and asset visibility (Part 8) | 145 to 147, 149, 150 |
| Dedicated network services licence | 127 |
| Information, disclosure and publication | 13, 14, 96 to 98 |

Pages refer to the 342-page PDF. A printed page number is the PDF page minus 14. [ia6.json](../ia6.json) separately compares clauses 136 to 140 with the existing Electricity Act provisions.

## Reproduce

From the repository root run:

```sh
python case/bill-176/verify_bill176.py
python case/bill-176/verify_bill176.py --pdf path/to/260176.pdf --online
```

The first command checks the index offline. The second compares a local PDF and the Parliament-hosted PDF with the recorded size, SHA-256 and Git blob identity. The recorded digest comes from a user-supplied copy dated 4 December 2026, which has not yet been compared with Parliament's copy. If the bytes differ, the script returns an error. It never updates the recorded digest.

[Introduced Bill](https://publications.parliament.uk/pa/bills/cbill/59-02/0176/260176.html) · [Parliamentary publications](https://bills.parliament.uk/bills/4319/publications) · Parliamentary copyright House of Commons 2026, reproduced under the [Open Parliament Licence](https://www.parliament.uk/site-information/copyright)
