# Seal a reader's answer: python -I -B seal.py <name> <answer-file>
import sys, hashlib, shutil, os, datetime
name, src = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
dst = os.path.join(here, 'sealed', name + '.txt'); shutil.copyfile(src, dst)
h = hashlib.sha256(open(dst, 'rb').read()).hexdigest()
with open(os.path.join(here, 'sealed', 'SEALS.txt'), 'a', encoding='utf-8') as f:
    f.write('%s %s %s\n' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), name, h))
print(name, h)
