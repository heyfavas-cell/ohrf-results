"""Numeric check of the rewrite rules in seq-eg/rules*.txt. Reads rule text as data (no eval of file content:
angle expressions go through a small ast-based evaluator that accepts numbers, pi, theta names and + - * /)."""
import ast, json, math, operator, re, sys, time
import numpy as np
from pathlib import Path

root, outdir = Path(sys.argv[1]), Path(sys.argv[2])
rng = np.random.default_rng(5)
SX = 0.5 * np.array([[1 + 1j, 1 - 1j], [1 - 1j, 1 + 1j]])
X = np.array([[0, 1], [1, 0]], complex)
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def safe_eval(expr, env):
    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return float(n.value)
        if isinstance(n, ast.Name) and n.id in env: return env[n.id]
        if isinstance(n, ast.BinOp) and type(n.op) in OPS: return OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -ev(n.operand) if isinstance(n.op, ast.USub) else ev(n.operand)
        raise ValueError("bad expression")
    return ev(ast.parse(expr.strip(), mode="eval"))


def RZ(t): return np.diag([np.exp(-1j * t / 2), np.exp(1j * t / 2)])


def apply1(U, G, q, n):
    U = U.reshape([2] * n + [-1])
    U = np.moveaxis(np.tensordot(G, U, axes=([1], [q])), 0, q)
    return U.reshape(2 ** n, -1)


def applycx(U, c, t, n):
    U = U.reshape([2] * n + [-1]).copy()
    idx = [slice(None)] * (n + 1); idx[c] = 1
    sub = U[tuple(idx)]; tq = t if t < c else t - 1
    U[tuple(idx)] = np.flip(sub, axis=tq)
    return U.reshape(2 ** n, -1)


def parse_side(s):
    gates = []
    for g in s.split(';'):
        g = g.strip()
        if not g or g == 'empty': continue
        m = re.match(r'(\w+)\s*(\(.*\))?\s*([\w\s]*)$', g)
        if not m: raise ValueError(g)
        gates.append((m.group(1), m.group(2), m.group(3).split()))
    return gates


def build(gates, qmap, th, n):
    U = np.eye(2 ** n, dtype=complex)
    for name, par, qs in gates:
        if name == 'cx': U = applycx(U, qmap[qs[0]], qmap[qs[1]], n)
        elif name == 'x': U = apply1(U, X, qmap[qs[0]], n)
        elif name == 'sx': U = apply1(U, SX, qmap[qs[0]], n)
        elif name == 'rz': U = apply1(U, RZ(safe_eval(par, dict(th, pi=math.pi))), qmap[qs[0]], n)
        else: raise ValueError(name)
    return U


def classify(A, B):
    if np.max(np.abs(A - B)) < 1e-9: return 'exact'
    z = np.vdot(B, A)
    if abs(z) > 1e-12 and np.max(np.abs(A - z / abs(z) * B)) < 1e-9: return 'global_phase_only'
    M = B.conj().T @ A
    if np.max(np.abs(M - np.diag(np.diag(M)))) < 1e-9: return 'diagonal_relative_phase'
    return 'other_mismatch'


ORDER = ['exact', 'global_phase_only', 'diagonal_relative_phase', 'other_mismatch']
t0 = time.process_time(); res = {}
for f in ['rules.txt', 'rules_pairwise.txt', 'rules_full.txt']:
    cnt, samples, touch = {}, {}, {}
    for ln in (root / f).read_text().splitlines():
        s = ln.split('#')[0].strip()
        if not s: continue
        s = re.sub(r'when .*$', '', s).strip()
        if '==>' in s: a, b = s.split('==>', 1)
        elif '|' in s: a, b = s.split('|', 1)
        else:
            cnt['unparsed'] = cnt.get('unparsed', 0) + 1; continue
        try:
            ga, gb = parse_side(a), parse_side(b)
            names = sorted({q for g in ga + gb for q in g[2]}); n = len(names); qmap = {q: i for i, q in enumerate(names)}
            worst = 'exact'
            for _ in range(2):
                th = {k: float(rng.uniform(-3, 3)) for k in ('theta', 'theta1', 'theta2')}
                c = classify(build(ga, qmap, th, n), build(gb, qmap, th, n))
                if ORDER.index(c) > ORDER.index(worst): worst = c
        except Exception:
            worst = 'unparsed'
        cnt[worst] = cnt.get(worst, 0) + 1
        if worst != 'exact' and len(samples.setdefault(worst, [])) < 3: samples[worst].append(ln.strip()[:170])
    res[f] = {'counts': cnt, 'samples': samples}
    print(f, cnt, flush=True)
res['cpu_s'] = time.process_time() - t0
(outdir / 'rule_check.json').write_text(json.dumps(res, indent=1))
print('cpu', round(res['cpu_s'], 1))
