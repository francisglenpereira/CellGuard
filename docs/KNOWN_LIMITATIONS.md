# Known limitations

## Method

- Two-way count tables with every total published. Nothing else is supported.
- "No disclosure detected" assumes the reader has only these figures and the stated assumptions.
  Other releases or outside knowledge can reveal more. This is not differential privacy.
- A wide interval does not mean every value in it is equally likely.
- Repair is a heuristic. It may hide more than necessary, and for an already published table it
  cannot take back figures that are out.

## Software

- No authentication or rate limiting. The demo is for synthetic data.
- Tables up to 50×50 (20×20 on the demo configuration). Audits stop at the time budget and the
  remaining cells stay unverified.
- Not tested with screen readers, Firefox or Safari. The grid has no arrow-key navigation.
- On narrow phones result cells show the status symbol without its words; the detail panel has both.
- The hosted demo is configured but not deployed.
- The Docker image is built and smoke-tested in CI; it has not been run on the author's machine.
