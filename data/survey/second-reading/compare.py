# Compare the four readers with the survey labels.
# Run from the release root: python -I -B data/survey/second-reading/compare.py data/survey/papers.csv
# Release copy of the lab's compare script. The lab's version also checked each answer against its seal;
# the published answers have the readers' names replaced, so they no longer match those seals
# (SEALS-lab.txt keeps them). SHA256SUMS covers the published copies.
import sys, csv, hashlib, os, re, collections
sys.stdout.reconfigure(encoding='utf-8')
here = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1]
rec = open(os.path.join(here, 'draw-record.txt'), encoding='utf-8').read()
want = re.search(r'sha256 (\w+)', rec).group(1)
assert hashlib.sha256(open(src, 'rb').read()).hexdigest() == want, 'papers.csv changed since the draw'
rows = [int(x) for x in re.search(r'rows ([\d ]+)', rec).group(1).split()]
survey = {int(r['row']): r['label'] for r in csv.DictReader(open(src, encoding='utf-8')) if r['row'].isdigit()}
MAP = {'A': 'all (exact)', 'B': 'all (approximate)', 'C': 'sample', 'D': 'per-step only', 'E': 'by construction', 'F': 'not stated'}
HINTED = {2, 3, 7, 22}
readers = {}
for name in ('reader-1', 'reader-2', 'reader-3', 'reader-4'):
    lab = {}
    for line in open(os.path.join(here, 'answers', name + '.txt'), encoding='utf-8'):
        m = re.match(r'\s*(\d{1,2})\s+([A-F])\b', line)
        if m: lab[int(m.group(1))] = MAP[m.group(2)]
    assert len(lab) == 10, (name, len(lab))
    readers[name] = lab
print('sheet survey-row survey-label | ' + ' | '.join(readers))
for i, row in enumerate(rows, 1):
    print(i, row, survey[row], '|', ' | '.join(readers[n][i] + ('' if readers[n][i] == survey[row] else ' *') for n in readers))
print()
for n, lab in readers.items():
    a = sum(lab[i] == survey[row] for i, row in enumerate(rows, 1))
    c = sum(lab[i] == survey[row] for i, row in enumerate(rows, 1) if row not in HINTED)
    print('%s: %d of 10 agree with the survey; %d of 6 on the rows the draft does not hint at' % (n, a, c))
ns = list(readers)
for i, row in enumerate(rows, 1):
    votes = collections.Counter(readers[n][i] for n in ns)
    top, k = votes.most_common(1)[0]
    print('sheet %d: majority %s (%d of %d)%s' % (i, top, k, len(ns), '' if top == survey[row] else '  <- differs from survey'))
