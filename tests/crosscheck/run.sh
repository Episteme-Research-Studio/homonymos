#!/bin/sh
# Compare the Python and R ports on the gold set and on a synthetic table. Exit 1 on any difference.
set -e
cd "$(dirname "$0")"
python3 make_synthetic.py 2000 > /tmp/hm_synth.csv
for f in ../data/attestations.csv /tmp/hm_synth.csv; do
  PYTHONPATH=../../src python3 -c "
import csv,sys; from homonymos import read_records, candidates, Settings
rows = candidates(read_records('$f'), Settings(), minimum=-100)
w = csv.DictWriter(open('/tmp/hm_py.csv','w',newline='',encoding='utf-8'), ['a','b','score','band','reasons']); w.writeheader(); w.writerows(rows)"
  LANG=C.UTF-8 Rscript -e "library(homonymos); r <- hm_candidates(hm_read('$f'), minimum=-100); write.csv(r, '/tmp/hm_r.csv', row.names=FALSE, fileEncoding='UTF-8')" >/dev/null
  python3 -c "
import csv
p=[tuple(r.values()) for r in csv.DictReader(open('/tmp/hm_py.csv',encoding='utf-8'))]
r=[tuple(r.values()) for r in csv.DictReader(open('/tmp/hm_r.csv',encoding='utf-8'))]
diff=[(a,b) for a,b in zip(p,r) if a!=b]
print('$f', len(p), 'pairs in Python,', len(r), 'in R,', len(diff), 'differences')
if diff: print(diff[:3])
raise SystemExit(0 if len(p)==len(r) and not diff else 1)"
done
# persons and conflicts from random decisions on the synthetic candidates
python3 -c "
import csv,random; random.seed(3)
rows=list(csv.DictReader(open('/tmp/hm_py.csv',encoding='utf-8')))
w=csv.writer(open('/tmp/hm_dec.csv','w',newline='')); w.writerow(['a','b','decision','note','by','when'])
for r in random.sample(rows, 3000): w.writerow([r['a'], r['b'], random.choice(['same','same','different','unsure']), '', 't', ''])"
PYTHONPATH=../../src python3 -c "
import csv; from homonymos import read_records, read_decisions, resolve
a,c = resolve(read_records('/tmp/hm_synth.csv'), read_decisions('/tmp/hm_dec.csv'))
csv.writer(open('/tmp/hm_py_p.csv','w',newline=''), lineterminator='\n').writerows([(x['id'],x['person']) for x in a])
csv.writer(open('/tmp/hm_py_c.csv','w',newline=''), lineterminator='\n').writerows([(x['a'],x['b'],x['person']) for x in c])"
LANG=C.UTF-8 Rscript -e "library(homonymos); r <- hm_resolve(hm_read('/tmp/hm_synth.csv'), read.csv('/tmp/hm_dec.csv', colClasses='character')); write.table(r\$persons, '/tmp/hm_r_p.csv', sep=',', row.names=FALSE, col.names=FALSE, quote=FALSE); write.table(r\$conflicts, '/tmp/hm_r_c.csv', sep=',', row.names=FALSE, col.names=FALSE, quote=FALSE)" >/dev/null
cmp -s /tmp/hm_py_p.csv /tmp/hm_r_p.csv && cmp -s /tmp/hm_py_c.csv /tmp/hm_r_c.csv && echo "persons and conflicts: identical ($(wc -l < /tmp/hm_py_c.csv) conflicts)" || { echo "persons or conflicts differ"; exit 1; }
