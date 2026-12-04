#!/bin/sh
# resumable: 50-seed chunks, skips chunks already written
cd /home/user/conformal-print-color
for d in "F51 F52" "F52 F51" "PC10 PC11" "PC11 PC10" "CR5 CR6" "CR6 CR5"; do
  for s in 3000 3050 3100 3150 3200 3250 3300 3350 3400 3450; do echo $d $s; done
done | while read a b s; do [ -f results/g4_final$s\_$a\_$b.csv.gz ] || echo $a $b $s; done | \
  OMP_NUM_THREADS=1 xargs -P 4 -L 1 sh -c 'python3 -I scripts/run_g4.py $0 $1 $2 50 final$2' >> results/g4_final.log 2>&1
