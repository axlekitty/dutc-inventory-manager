# Python port of build.ps1 for machines without PowerShell: merges src/*.cs, keeps the config
# module readable, minifies the rest. Usage: python3 build.py . DutcInventory_paste.cs [--members]
# --members also shortens the script's own fields and methods (never config names, anything
# used after a dot, nested-class members, or Main/Save/Program).
import re, sys, glob, os

LIMIT = 100000
TOK = re.compile(r'(?s)(?P<skip>//[^\n]*|/\*.*?\*/|\s+)'
                 r'|@"(?:[^"]|"")*"|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)+\''
                 r'|(?P<id>@?[A-Za-z_]\w*)|0[xX][\da-fA-F]+[uUlL]*|\d*\.?\d+(?:[eE][+-]?\d+)?[fFdDmMuUlL]*'
                 r'|<<=|>>=|\+\+|--|&&|\|\||[=!<>+\-*/%&|^]=|<<|>>|\?\?|\?\.|::|->|=>|.')
KEYWORDS = ('abstract as base bool break byte case catch char checked class const continue decimal default delegate do '
            'double else enum event explicit extern false finally fixed float for foreach goto if implicit in int interface '
            'internal is lock long namespace new null object operator out override params private protected public readonly '
            'ref return sbyte sealed short sizeof stackalloc static string struct switch this throw true try typeof uint '
            'ulong unchecked unsafe ushort using virtual void volatile while add alias ascending async await by descending '
            'dynamic equals from get global group into join let nameof on orderby partial remove select set value var when '
            'where yield').split(' ')
LETTERS = [chr(c) for c in range(ord('a'), ord('z') + 1)] + [chr(c) for c in range(ord('A'), ord('Z') + 1)]


def fail(why):
    print('FAIL: ' + why); sys.exit(1)


def tokens(code):
    return [m for m in TOK.finditer(code) if not m.group('skip')]


def short_names(toks, cfg_toks):
    taken = set(KEYWORDS); keep = set(KEYWORDS)
    for t in cfg_toks:
        if t.group('id'): taken.add(t.group(0)); keep.add(t.group(0))
    count = {}; outer = []; in_class = True; class_next = False; paren = 0; prev = ''
    for m in toks:
        t = m.group(0)
        if t == '{': outer.append(in_class); in_class = class_next; class_next = False
        elif t == '}': in_class = outer.pop()
        elif t in ('(', '['): paren += 1
        elif t in (')', ']'): paren -= 1
        elif m.group('id'):
            taken.add(t)
            if t in ('class', 'struct', 'enum', 'interface'): class_next = True
            if in_class and paren == 0: keep.add(t)
            if re.match(r'^[a-z]', t) and prev not in ('.', '?.'): count[t] = count.get(t, 0) + 1
        prev = t
    order = sorted('%06d %s' % (999999 - n, k) for k, n in count.items() if k not in keep)
    free = [a + b for a in [''] + LETTERS for b in LETTERS if a + b not in taken]
    mp = {}; fi = 0
    for o in order:
        name = o[7:]
        if fi < len(free) and len(free[fi]) < len(name): mp[name] = free[fi]; fi += 1
    if MEMBERS:
        mem = member_names(toks, cfg_toks)
        allc = {}
        pv = ''
        for m in toks:
            t = m.group(0)
            if t in mem and pv not in ('.', '?.'): allc[t] = allc.get(t, 0) + 1
            pv = t
        # biggest saving first: uses x (length - 2)
        for name in sorted(mem, key=lambda k: (-(allc.get(k, 0) * (len(k) - 2)), k)):
            if fi < len(free) and len(free[fi]) < len(name): mp[name] = free[fi]; fi += 1
    return mp


def member_names(toks, cfg_toks):
    """Fields, constants and methods declared directly in the Program body."""
    cfg_ids = {t.group(0) for t in cfg_toks if t.group('id')}
    dotted = set(); nested = set(); declared = set()
    depth = 0; paren = 0; class_next = False; cls = []   # cls: is each open brace a nested class body
    angle = 0   # inside <...> of a generic type at the top level: type names, never declarations
    for i, m in enumerate(toks):
        t = m.group(0)
        prev = toks[i - 1].group(0) if i else ''
        nxt = toks[i + 1].group(0) if i + 1 < len(toks) else ''
        if depth == 0 and paren == 0:
            if t == '<': angle += 1; continue
            if t == '>': angle = max(0, angle - 1); continue
            if t == '>>': angle = max(0, angle - 2); continue
            if t in (';', '='): angle = 0
        if t == '{': angle = 0; cls.append(class_next); class_next = False; depth += 1; continue
        if t == '}': cls.pop(); depth -= 1; continue
        if t in ('(', '['): paren += 1; continue
        if t in (')', ']'): paren -= 1; continue
        if not m.group('id'): continue
        if prev in ('.', '?.'): dotted.add(t)
        if t in ('class', 'struct', 'enum', 'interface'): class_next = True; continue
        if cls and all(cls) and paren == 0: nested.add(t)          # member of a nested class
        if depth == 0 and paren == 0 and angle == 0 and nxt in ('=', ';', ',', '(') and prev not in ('new', '.', '?.') \
                and (re.match(r'^@?[A-Za-z_]\w*$', prev) or prev in ('>', '>>', ']', '?', ',')):
            declared.add(t)
    skip = set(KEYWORDS) | cfg_ids | dotted | nested | {'Main', 'Save', 'Program'}
    return {d for d in declared if d not in skip}


def short(mp, t, prev):
    return mp[t] if prev not in ('.', '?.') and t in mp else t


def minify(all_m, mp):
    out = []; gap = False; ll = 0; prev = ''; prev_old = ''
    for m in all_m:
        if m.group('skip'): gap = True; continue
        t = short(mp, m.group(0), prev_old)
        if gap and prev:
            if ll >= 200: out.append('\n'); ll = 0
            elif re.match(r'^\w\w$', prev[-1] + t[0]) or TOK.match(prev + t).group(0) != prev: out.append(' '); ll += 1
        out.append(t); ll += len(t); prev = t; prev_old = m.group(0); gap = False
    return ''.join(out)


root, out_file = sys.argv[1], sys.argv[2]
MEMBERS = '--members' in sys.argv
files = sorted(glob.glob(os.path.join(root, 'src', '*.cs')))
config = ''; source = ''
for f in files:
    text = open(f, encoding='utf-8').read().replace('\r\n', '\n')
    if os.path.basename(f).startswith('00_'): config += text
    else: source += text + '\n'
toks = tokens(source); cfg = tokens(config)
for m in toks:
    if m.group(0) == '#': fail('#if/#region needs its own line')
    if m.group(0) == '$': fail('$"..." strings hide names from the minifier')
o = sum(1 for m in cfg + toks if m.group(0) == '{'); c = sum(1 for m in cfg + toks if m.group(0) == '}')
if o != c: fail('unbalanced braces (%d/%d)' % (o, c))
mp = short_names(toks, cfg)
mn = minify(list(TOK.finditer(source)), mp)
back = tokens(mn)
if len(back) != len(toks): fail('minifying changed the token count')
prev = ''
for i, m in enumerate(toks):
    if back[i].group(0) != short(mp, m.group(0), prev): fail("'%s' became '%s'" % (m.group(0), back[i].group(0)))
    prev = m.group(0)
# extra check of mine: every new name is unused anywhere else and maps from exactly one old name
alln = {m.group(0) for m in toks + cfg if m.group('id')}
if len(set(mp.values())) != len(mp) or any(v in alln for v in mp.values()): fail('short name collision')
text = config.rstrip() + '\n' + mn + '\n'
if len(text) > LIMIT: fail('%d chars - too big' % len(text))
open(out_file, 'w', encoding='utf-8-sig').write(text)
print('Characters: %d / %d, %d names shortened' % (len(text), LIMIT, len(mp)))
