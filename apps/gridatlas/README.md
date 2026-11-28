# GridAtlas Vicinity to legal evidence

The PipelineNews MAP and A4 links enter GridAtlas at /gridatlas/atlas/. The inspected GridAtlas pointer declares generation 202611222343. The Vicinity launcher checks a unique REPD reference and coordinates before it opens a project card. Its first card represents the selected origin. Swiping changes the card to a neighbouring asset. The V9.197 control restores the Layers curtain under fullscreen; it does not establish grid capacity. [Composition](https://github.com/Ventusltd/gridatlas/blob/eac665a52e79f8dd426dd30f2d0880a47e45e4a2/atlas/current.json) · [Vicinity launcher](https://github.com/Ventusltd/gridatlas/blob/eac665a52e79f8dd426dd30f2d0880a47e45e4a2/atlas/modules/202611222000-vicinity-entry.js) · [Origin and neighbour cards](https://github.com/Ventusltd/gridatlas/blob/eac665a52e79f8dd426dd30f2d0880a47e45e4a2/atlas/modules/202611222130-vicinity-focus.js)

The candidate adapter adds **Legal evidence** only on the origin card whose REPD reference matches the arrival. It sends the existing reference, project, technology, reported MW and status where supplied. The receiving reader presents jurisdiction as unknown. Coordinates, nearby assets and other query parameters stay in GridAtlas. The link requires no duplicate REPD data, lookup service or network request before selection.

## Exercise

```sh
# Use an existing GridAtlas checkout at the commit in adapter-pin.json, or fetch only the pinned file.
curl -fsSL https://raw.githubusercontent.com/Ventusltd/gridatlas/38661e7d74961bed01303347ec72446c27fcba1e/atlas/modules/202611280016-vicinity-legal-evidence.js -o /tmp/gridatlas-legal.js
GRIDATLAS_LEGAL_ADAPTER=/tmp/gridatlas-legal.js node --test apps/gridatlas/test.cjs
```

[Training Meadow](exercise.json) gives a fictional 48 MW solar and battery project with a submitted application. Its numeric reference exists for offline testing. The 48 MW value describes the fixture's register entry. The project's export limit, battery energy in MWh, land rights and separate asset capacities remain unknown. The shared reader suggests solar and storage evidence subjects. A researcher can follow the Electricity Act 1989, planning records and the storage order from the catalogue, then check dated provisions and project-specific records. Proximity supplies zero evidence of an agreement with a network operator. The example has five open evidence requests.

## Release status

The [GridAtlas candidate](https://github.com/Ventusltd/gridatlas/pull/112) owns the executable adapter. This repository retains the test fixture and SHA-256 pin. The replay checks the digest before evaluating the file. GridAtlas cuts immutable preview generations, hashes each cartridge and checks its composition. Owner acceptance occurs on GitHub after the preview cut and precedes production promotion. [Acceptance procedure](https://github.com/Ventusltd/gridatlas/blob/eac665a52e79f8dd426dd30f2d0880a47e45e4a2/tools/release/acceptance.mjs)

The optional browser rehearsal needs Playwright, Chromium and the pinned focus cartridge below. It loads the actual focus and link modules against a synthetic mobile-sized card, follows its link into this checkout's reader, checks the reference and both technology filters, and swipes to a neighbour. The harness intercepts HTTP locally.

```sh
curl -fsSL https://raw.githubusercontent.com/Ventusltd/gridatlas/38661e7d74961bed01303347ec72446c27fcba1e/atlas/modules/202611222130-vicinity-focus.js -o /tmp/gridatlas-focus.js
GRIDATLAS_LEGAL_ADAPTER=/tmp/gridatlas-legal.js GRIDATLAS_VICINITY_FOCUS=/tmp/gridatlas-focus.js node apps/gridatlas/browser.cjs
```

Set CHROMIUM_EXECUTABLE_PATH if using a system Chromium binary.
