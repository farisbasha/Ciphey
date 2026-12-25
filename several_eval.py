"""several_eval.py OUT.json MASTER_MCP BRANCH_MCP FORMS.json NONE.json: six decoders in separate calls against one call."""
import collections, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from mcpc import Mcp

out, master, branch, forms, none = sys.argv[1:]
SET = ['caesar', 'affine', 'atbash', 'vigenere', 'beaufort', 'railfence']
cases = json.load(open(forms)) + json.load(open(none))
fold = lambda t: ''.join(c for c in (t or '').lower() if c.isalnum())


def ask(m, **args):
    r = m.call('decode_with', **args)
    text = r['content'][0]['text']
    return (json.loads(text) if not r.get('isError') else {'candidates': [], 'error': text}), len(text)


def judge(candidates, expected):
    """right / wrong for an accepted answer; clue if the first rejected one is right, read either way; else nothing."""
    ok = [c for c in candidates if c['is_plaintext']]
    if ok:
        return 'right' if expected and fold(ok[0]['text']) == fold(expected) else 'wrong'
    best = max(candidates, key=lambda c: c.get('score') or 0, default=None)
    if best and expected and fold(expected) in (fold(best['text']), fold(best.get('reversed')), fold(best['text'])[::-1]):
        return 'clue'
    return 'nothing'


def separate(m, text, both):
    found, chars, calls = [], 0, 0
    for t in [text, text[::-1]][:1 + both]:
        for d in SET:
            a, n = ask(m, decoder=d, text=t, include_svg=False)
            found += a['candidates']
            chars, calls = chars + n, calls + 1
    return found, chars, calls


def together(m, text, decoder):
    a, n = ask(m, decoder=decoder, text=text, include_svg=False)
    if 'error' in a:
        print('ERROR', a['error'][:200])
    return a['candidates'], n, 1


ARMS = {
    'master, 6 calls': (master, lambda m, t: separate(m, t, False)),
    'master, 12 calls': (master, lambda m, t: separate(m, t, True)),
    'branch, list': (branch, lambda m, t: together(m, t, SET)),
    'branch, classic': (branch, lambda m, t: together(m, t, 'classic')),
    'branch, substitution': (branch, lambda m, t: together(m, t, 'substitution')),
    'branch, transposition': (branch, lambda m, t: together(m, t, 'transposition')),
    'branch, base': (branch, lambda m, t: together(m, t, 'base')),
}
rows = []


def run(job):
    arm, part = job
    binary, f = ARMS[arm]
    m, got = Mcp(binary), []
    for c in part:
        t = time.time()
        found, chars, calls = f(m, c['input'])
        got.append(dict(arm=arm, id=c['id'], verdict=judge(found, c['expected']), chars=chars, calls=calls, secs=time.time() - t,
                        answer=next((x for x in found if x['is_plaintext']), None)))
    m.close()
    return got


for arm in ARMS:
    with ThreadPoolExecutor(2) as pool:
        for got in pool.map(run, [(arm, cases[i::2]) for i in range(2)]):
            rows += got
json.dump(rows, open(out, 'w'))
table = collections.defaultdict(collections.Counter)
total = collections.defaultdict(lambda: [0, 0, 0, 0.0])
for r in rows:
    kind = r['id'].rsplit('.', 1)[0].rsplit('.', 1)[0] if not r['id'].startswith('none') else 'no plaintext'
    table[r['arm'], kind][r['verdict']] += 1
    t = total[r['arm']]
    t[0] += 1; t[1] += r['calls']; t[2] += r['chars']; t[3] += r['secs']
for (arm, kind), c in table.items():
    print(f"{arm:22} {kind:20} right {c['right']:4} clue {c['clue']:4} nothing {c['nothing']:4} wrong {c['wrong']:4}")
for arm, (n, calls, chars, secs) in total.items():
    print(f'{arm:22} calls {calls / n:.1f} characters {chars / n:.0f} seconds {secs / n:.2f}')
