# Blind human second reading: draw 10 of the 40 main-corpus papers.
# Usage: python -I -B draw.py <papers.csv> <outdir>
import csv, hashlib, random, sys, html, datetime
SEED = 20261207  # declared before the draw (2026-12-07)
src, out = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
rows = [r for r in csv.DictReader(open(src, encoding='utf-8')) if r['stratum'] == 'main']
assert len(rows) == 40
pick = sorted(random.Random(SEED).sample(rows, 10), key=lambda r: int(r['row']))
seal = hashlib.sha256(raw).hexdigest()
# record: rows drawn and the hash of the label file as it stood at the draw (labels not shown here)
with open(out + '/draw-record.txt', 'w', encoding='utf-8') as f:
    f.write('seed %d\nsource papers.csv sha256 %s\nrows %s\ndrawn %s\n' % (
        SEED, seal, ' '.join(r['row'] for r in pick), datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
items = ''.join('<li><b>%s</b><br><a href="%s">%s</a> &middot; %s<br>Label: ______</li>' % (
    html.escape(r['paper']), html.escape(r['url']), html.escape(r['url']), html.escape(r['venue'])) for r in pick)
page = '''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Second reading: 10 papers</title>
<style>body{font:15px/1.5 "Segoe UI",system-ui,sans-serif;color:#191919;max-width:720px;margin:28px auto;padding:0 18px}
h1{font-size:22px;margin:0 0 6px}h2{font-size:16px;margin:22px 0 6px}li{margin:0 0 12px}a{color:#257de0;word-break:break-all}
dt{font-weight:700;margin-top:6px}dd{margin:0 0 0 14px}.box{background:#eef5fd;border-radius:8px;padding:10px 14px}</style></head><body>
<h1>Second reading: 10 papers, blind</h1>
<p>Ten of the 40 survey papers, drawn at random (seed 20261207). Give each paper one label for what <i>its text says</i> about checking its final output circuits. Please do not open the survey table (papers.csv) or the draft paper's appendix until you have sent all ten.</p>
<div class="box"><b>How to read one paper (about 5 to 10 minutes):</b> open the PDF, search for <i>equivalen</i>, <i>verif</i>, <i>QCEC</i>, <i>unitary</i>, <i>fidelity</i>, <i>correct</i>, and read each hit in context, plus the evaluation section's opening. Note the page or section your label rests on.</div>
<h2>Labels (pick one)</h2><dl>
<dt>A. all, exact</dt><dd>every final output is checked against its input by a named exact method</dd>
<dt>B. all, approximate</dt><dd>every final output is checked against a distance or fidelity threshold</dd>
<dt>C. sample</dt><dd>some final outputs, or some input states, are checked, but not all</dd>
<dt>D. per-step only</dt><dd>each rewrite is checked during the search, but no final output is</dd>
<dt>E. by construction</dt><dd>correctness is argued from sound rules, constraints or proofs, and no output check is reported</dd>
<dt>F. not stated</dt><dd>the paper does not address output correctness</dd></dl>
<h2>Papers</h2><ol>%s</ol>
<h2>Reply</h2><p>One line per paper is enough, for example: <code>3 C p.12</code>. If a paper fits two labels, give both and say which you lean to.</p>
</body></html>''' % items
open(out + '/second-reading-10.html', 'w', encoding='utf-8').write(page)
print('drawn rows', [r['row'] for r in pick])
