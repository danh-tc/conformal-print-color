# Research notes

## Fallback B: randomized control wedge (only if the original plan fails G2)

Recorded 03/12/2026. **Not in G2 scope.** Consider only if the original plan does not pass G2.

- Using a fixed control strip directly as the calibration set breaks the guarantee: the strip
  is a fixed patch set, not a random sample, so exchangeability fails. Weighted CP does not
  fix this, because about 70 strip patches do not cover the gamut. Predicting the full gamut
  from a few dozen patches (Shaw 2003, Soler 2007, Liu 2010: refreshing ICC profiles from
  control strips) is established, so prediction alone is not novel.
- Variant: each print run carries a wedge with two parts: a fixed strip used for adaptation,
  plus N patches drawn at random from the chart for calibration. Exchangeability then holds
  by design, so cfBH FDR control is kept, and the full chart need not be reprinted.
- Research question: from the wedge printed with a run, which colour regions of the existing
  profile remain usable and which must be re-characterized?
- Algorithm unchanged; novelty is in the measurement protocol design.
- Can be simulated on FOGRA data; first check whether Fogra MediaWedge patches lie on the
  IT8.7/4 (ISO 12642-2) chart.
- Estimated cost: +3 to 5 days. "Per-run CP" needs real multi-run data; defer until press data exist.
