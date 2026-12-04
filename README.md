# adaptive-print-color-transfer

**Sample-Efficient CMYK-to-CMYK Colour Conversion Across Printing Conditions Using Machine Learning**

Research question: with only N measured patches of a target printing condition, when does
reusing the source characterization help CMYK-to-CMYK conversion (ΔE00), when does it hurt,
and can a label-free rule decide this per condition and colour region?

This branch (`adaptive-print-color-transfer`) is an orphan branch of `conformal-print-color`;
it shares no history with the conformal paper and can be moved to its own repository.

- Literature and novelty positioning: [G1_LITERATURE.md](G1_LITERATURE.md)
- G1 exploratory prototype: [G1_PROTOTYPE_REPORT.md](G1_PROTOTYPE_REPORT.md)
- G2 protocol (draft, awaiting approval): [G2_PREREG.md](G2_PREREG.md)
- Data: same ICC registry / ISO 15339 files and SHA-256 as conformal-print-color; place them in
  `data/raw/` (see `aptc/data.py`). Not redistributed.
- Hardware: CPU. `pip install -r requirements.txt`.

Run the G1 prototype:
```
for d in "F51 F52" "F52 F51" "PC10 PC11" "PC11 PC10" "CR5 CR6" "CR6 CR5"; do
  python -I scripts/run_floor.py $d; python -I scripts/run_proto.py $d 30; done
python -I scripts/summarize_proto.py
```
