#!/usr/bin/env python3
"""fprg_tool.py - repair, normalize, lint and render Flowgorithm (.fprg) files.

Python port of the pipeline in FPRG Builder (index.html):
    repairAttrs -> parse -> normalizeDoc -> serialize -> lint -> render (SVG)

Usage:
    python3 fprg_tool.py INPUT [--out-dir DIR] [--name BASE] [--png] [--lang en|id]
                               [--theme flowgorithm|classic-red] [--palette FILE.json]

INPUT is a .fprg/.xml file, a markdown/chat file containing a ```fprg fence,
or "-" for stdin. Writes BASE.fprg (normalized) and BASE.svg (and BASE.png
with --png when cairosvg or rsvg-convert is available) and prints a JSON
report: {"ok", "fatal", "errors", "warnings", "notes", "files"}.

Exit code: 0 = no errors, 1 = lint errors (files still written), 2 = fatal.
Only the standard library is required.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

TYPES = ['Integer', 'Real', 'String', 'Boolean']
KEYWORDS = {'and', 'or', 'not', 'mod', 'true', 'false', 'pi'}
BUILTINS = {
    'abs', 'ceiling', 'floor', 'int', 'log', 'max', 'min', 'random', 'round', 'sign',
    'sqrt', 'sin', 'cos', 'tan', 'arcsin', 'arccos', 'arctan', 'length', 'substring',
    'find', 'char', 'ascii', 'tochar', 'tointeger', 'toreal', 'tostring', 'toupper',
    'tolower', 'rtrim', 'ltrim', 'trim'}
NAME_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


def kids(el, tag=None):
    if el is None:
        return []
    return [c for c in list(el) if tag is None or c.tag == tag]


def kid(el, tag):
    k = kids(el, tag)
    return k[0] if k else None


def attr(el, name):
    return (el.get(name) or '') if el is not None else ''


# --------------------------------------------------------------------------- input

def extract_xml(text):
    """Pull the .fprg XML out of a chat reply (fenced block or raw)."""
    m = re.search(r'```[ \t]*(?:fprg|xml)?[ \t]*\n(.*?)\n[ \t]*```', text, re.S | re.I)
    if m and '<flowgorithm' in m.group(1):
        return m.group(1).strip()
    a, b = text.find('<?xml'), text.rfind('</flowgorithm>')
    if a < 0:
        a = text.find('<flowgorithm')
    if a >= 0 and b > a:
        return text[a:b + len('</flowgorithm>')].strip()
    return text.strip()


def repair_attrs(src):
    """Escape stray quotes, & < > inside attribute values (typical LLM slip)."""
    out, i, n = [], 0, len(src)
    end_re = re.compile(r'^"\s*(?:/?>|[A-Za-z_:][\w:.-]*\s*=\s*")')
    while i < n:
        lt = src.find('<', i)
        if lt < 0:
            out.append(src[i:])
            break
        out.append(src[i:lt])
        i = lt
        if not re.match(r'[A-Za-z]', src[i + 1:i + 2] or ''):
            gt = src.find('>', i)
            end = n if gt < 0 else gt + 1
            out.append(src[i:end])
            i = end
            continue
        j = i + 1
        while j < n and re.match(r'[\w:.-]', src[j]):
            j += 1
        out.append(src[i:j])
        i = j
        while True:
            ws = re.match(r'\s*', src[i:]).group(0)
            out.append(ws)
            i += len(ws)
            if i >= n or src[i] in '/>':
                break
            nm = re.match(r'[\w:.-]+\s*=\s*"', src[i:])
            if not nm:
                break
            out.append(nm.group(0))
            i += len(nm.group(0))
            k = i
            while k < n and not (src[k] == '"' and end_re.match(src[k:k + 200])):
                k += 1
            val = src[i:k]
            val = re.sub(r'&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)', '&amp;', val)
            val = val.replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
            out.append(val + '"')
            i = k + 1
        close = re.match(r'/?>', src[i:])
        if close:
            out.append(close.group(0))
            i += len(close.group(0))
    return ''.join(out)


def parse(src):
    # .fprg never needs a DTD; refusing it also blocks entity-expansion attacks on ElementTree.
    if re.search(r'<!\s*(DOCTYPE|ENTITY)', src, re.I):
        return None, 'DOCTYPE and ENTITY declarations are not allowed in .fprg files.'
    try:
        root = ET.fromstring(src.encode('utf-8'))
    except ET.ParseError as e:
        line, col = e.position
        return None, 'Invalid XML. Line %d, column %d: %s' % (line, col, str(e).split(':')[0])
    if root.tag != 'flowgorithm':
        return None, 'Root element must be <flowgorithm>.'
    return root, None


# --------------------------------------------------------------------------- normalize

def saved_stamp():
    d = datetime.datetime.now()
    h = d.hour
    ap = 'PM' if h >= 12 else 'AM'
    h = h % 12 or 12
    return '%04d-%02d-%02d %02d:%02d:%02d %s' % (d.year, d.month, d.day, h, d.minute, d.second, ap)


def normalize(root, notes):
    if root.get('fileversion') != '3.0':
        root.set('fileversion', '3.0')
        notes.append('fileversion set to 3.0.')
    attrs = kid(root, 'attributes')
    if attrs is None:
        attrs = ET.Element('attributes')
        root.insert(0, attrs)
    for name, val in (('name', 'Flowchart'), ('authors', 'easy-flowchart'), ('about', ''), ('saved', saved_stamp())):
        if not any(a.get('name') == name for a in kids(attrs, 'attribute')):
            ET.SubElement(attrs, 'attribute', {'name': name, 'value': val})
    for fn in kids(root, 'function'):
        if fn.get('type') is None:
            fn.set('type', 'None')
        if fn.get('variable') is None:
            fn.set('variable', '')
        body = kid(fn, 'body')
        if kid(fn, 'parameters') is None:
            p = ET.Element('parameters')
            fn.insert(list(fn).index(body) if body is not None else len(list(fn)), p)
        if body is None:
            body = ET.SubElement(fn, 'body')
        norm_block(body, notes)


def norm_block(parent, notes):
    for el in kids(parent):
        t = el.tag
        if t == 'declare':
            if el.get('variables') is not None and el.get('name') is None:
                el.set('name', el.get('variables'))
                notes.append('Attribute "variables" on <declare> renamed to "name".')
            el.attrib.pop('variables', None)
            ty = el.get('type') or ''
            fixed = next((x for x in TYPES if x.lower() == ty.lower()), None)
            if fixed and fixed != ty:
                el.set('type', fixed)
            names = ', '.join(s.strip() for s in (el.get('name') or '').split(',') if s.strip())
            el.set('name', names)
            if el.get('array') is None:
                el.set('array', 'False')
            else:
                el.set('array', 'True' if el.get('array').lower() == 'true' else 'False')
            if el.get('size') is None:
                el.set('size', '')
        elif t == 'output':
            if el.get('newline') is None:
                el.set('newline', 'True')
            else:
                el.set('newline', 'False' if el.get('newline').lower() == 'false' else 'True')
        elif t == 'if':
            th, el2 = kid(el, 'then'), kid(el, 'else')
            if th is None:
                th = ET.Element('then')
                el.insert(0, th)
            if el2 is None:
                el2 = ET.SubElement(el, 'else')
            elif list(el)[-1] is not el2:
                el.remove(el2)
                el.append(el2)
            norm_block(th, notes)
            norm_block(el2, notes)
        elif t in ('while', 'for', 'do'):
            for b in kids(el, 'body'):
                idx = list(el).index(b)
                el.remove(b)
                for off, c in enumerate(list(b)):
                    el.insert(idx + off, c)
                notes.append('<body> inside <%s> removed (loop content goes directly under the loop tag).' % t)
            if t == 'for':
                if el.get('direction') is None:
                    el.set('direction', 'inc')
                if el.get('step') is None:
                    el.set('step', '1')
            norm_block(el, notes)


def esc_attr(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


ATTR_ORDER = {
    'declare': ['name', 'type', 'array', 'size'],
    'for': ['variable', 'start', 'end', 'direction', 'step'],
    'function': ['name', 'type', 'variable'],
}


def ser(node, d):
    ind = '    ' * d
    items = list(node.attrib.items())
    order = ATTR_ORDER.get(node.tag)
    if order:
        items.sort(key=lambda kv: order.index(kv[0]) if kv[0] in order else 99)
    at = ''.join(' %s="%s"' % (k, esc_attr(v)) for k, v in items)
    ch = list(node)
    if not ch:
        return '%s<%s%s/>' % (ind, node.tag, at)
    return '%s<%s%s>\n%s\n%s</%s>' % (ind, node.tag, at, '\n'.join(ser(c, d + 1) for c in ch), ind, node.tag)


def serialize(root):
    return '<?xml version="1.0"?>\n' + ser(root, 0) + '\n'


# --------------------------------------------------------------------------- lint

def lint(root):
    errors, warnings = [], []
    E = lambda text, where: errors.append({'text': text, 'where': where})
    W = lambda text, where: warnings.append({'text': text, 'where': where})
    fns = kids(root, 'function')
    user_fns = {attr(f, 'name').lower() for f in fns}
    if not fns:
        E('No <function>.', '')
    elif 'main' not in user_fns:
        E('No Main function.', '')

    def check_expr(expr, ctx, where, what):
        s = str(expr)
        q = re.sub(r'"(?:[^"]|"")*"', '""', s)
        if q.count('"') % 2:
            E('Unbalanced quotes in %s: %s' % (what, expr), where)
        depth, bad = 0, False
        for ch in q.replace('""', ''):
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
                if depth < 0:
                    bad = True
        if depth != 0 or bad:
            E('Unbalanced parentheses in %s: %s' % (what, expr), where)
        bare = q.replace('""', ' ')
        bare = re.sub(r'\b\d+(\.\d+)?([eE][+-]?\d+)?\b', ' ', bare)
        for m in re.finditer(r'([A-Za-z_][A-Za-z0-9_]*)(\s*\()?', bare):
            ident = m.group(1).lower()
            if ident in KEYWORDS:
                continue
            if m.group(2):
                if ident not in BUILTINS and ident not in user_fns:
                    W('Function "%s" is neither built-in nor user-defined.' % m.group(1), where)
                continue
            if ident not in ctx:
                E('Variable "%s" used before declaration (%s).' % (m.group(1), what), where)
        return q

    base = lambda v: str(v).split('[')[0].strip()

    def lit_type(e):
        e = e.strip()
        if re.fullmatch(r'"(?:[^"]|"")*"', e):
            return 'String'
        if re.fullmatch(r'-?\d+', e):
            return 'Integer'
        if re.fullmatch(r'-?\d*\.\d+', e):
            return 'Real'
        if re.fullmatch(r'(?i)true|false', e):
            return 'Boolean'
        return None

    def walk(parent, ctx, where):
        lst = kids(parent)
        for idx, el in enumerate(lst):
            t = el.tag
            w = where + ' > ' + t
            if t == 'declare':
                ty = attr(el, 'type')
                if ty not in TYPES:
                    E('Invalid type "%s" in <declare>. Use Integer, Real, String or Boolean.' % ty, w)
                names = [s.strip() for s in attr(el, 'name').split(',') if s.strip()]
                if not names:
                    E('<declare> without variable name.', w)
                for n in names:
                    if not NAME_RE.match(n):
                        E('Invalid variable name "%s" (letters, digits, underscore; no leading digit).' % n, w)
                    if n.lower() in ctx:
                        E('Variable "%s" declared more than once.' % n, w)
                    ctx[n.lower()] = ty
                if attr(el, 'array') == 'True' and not attr(el, 'size'):
                    W('Array without size in <declare>.', w)
            elif t == 'input':
                v = attr(el, 'variable')
                if base(v).lower() not in ctx:
                    E('Variable "%s" in <input> is not declared.' % v, w)
                prev = lst[idx - 1] if idx > 0 else None
                if prev is None or prev.tag != 'output':
                    W('<input variable="%s"> is not preceded by an <output> prompt.' % v, w)
            elif t == 'output':
                check_expr(attr(el, 'expression'), ctx, w, '<output>')
            elif t == 'assign':
                v, ex = attr(el, 'variable'), attr(el, 'expression')
                ty = ctx.get(base(v).lower())
                if base(v).lower() not in ctx:
                    E('Variable "%s" in <assign> is not declared.' % v, w)
                if not ex.strip():
                    E('<assign> for "%s" has no expression.' % v, w)
                else:
                    check_expr(ex, ctx, w, '<assign>')
                    lt = lit_type(ex)
                    if ty and lt and lt != ty and not (ty == 'Real' and lt == 'Integer'):
                        W('%s value assigned to %s variable "%s".' % (lt, ty, v), w)
            elif t == 'call':
                check_expr(attr(el, 'expression'), ctx, w, '<call>')
            elif t in ('if', 'while', 'do'):
                ex = attr(el, 'expression')
                if not ex.strip():
                    E('<%s> without condition expression.' % t, w)
                else:
                    q = check_expr(ex, ctx, w, '<%s>' % t)
                    if re.search(r'(^|[^=!<>])=($|[^=])', q):
                        W('Condition uses a single "=". Use "==" for comparison.', w)
                if t == 'if':
                    walk(kid(el, 'then'), ctx, w + ' > then')
                    walk(kid(el, 'else'), ctx, w + ' > else')
                else:
                    walk(el, ctx, w)
            elif t == 'for':
                v = attr(el, 'variable')
                if base(v).lower() not in ctx:
                    E('Loop variable "%s" is not declared.' % v, w)
                for a in ('start', 'end', 'step'):
                    if not attr(el, a).strip():
                        E('<for> without attribute %s.' % a, w)
                    else:
                        check_expr(attr(el, a), ctx, w, '<for %s>' % a)
                if attr(el, 'direction') not in ('inc', 'dec'):
                    W('direction on <for> should be inc or dec.', w)
                walk(el, ctx, w)
            elif t == 'comment':
                pass
            else:
                E('Unknown tag <%s> inside body.' % t, w)

    for fn in fns:
        name = attr(fn, 'name') or '(unnamed)'
        ctx = {}
        for p in kids(kid(fn, 'parameters'), 'parameter'):
            ctx[attr(p, 'name').lower()] = attr(p, 'type')
        rv = attr(fn, 'variable')
        # Flowgorithm declares the return variable inside the body, so it is not pre-registered.
        walk(kid(fn, 'body'), ctx, name)
        if attr(fn, 'type') != 'None' and rv and rv.lower() not in ctx:
            W('Return variable "%s" of function %s is never declared.' % (rv, name), name)
    return errors, warnings


# --------------------------------------------------------------------------- render

LH, PADX, PADY, GAP = 17, 14, 9, 28
FONT = '13px system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif'
LABELS = {'id': ('Ya', 'Tidak'), 'en': ('Yes', 'No')}

# ---- palettes -------------------------------------------------------------
# A role value is a fill string or a dict {fill, stroke, width, text}.
# Flowgorithm publishes no hex values. Input, output and declare hues are documented;
# the roles in ESTIMATED are guesses (see references/palette.md).
ROLES = ['declare', 'assign', 'input', 'output', 'call', 'if', 'while', 'for', 'do', 'terminal', 'other']
THEMES = {
    'flowgorithm': {
        'bg': '#ffffff', 'line': '#333333', 'text': '#1b1b1b', 'muted': '#555555',
        'stroke': '#3a3a3a', 'strokeWidth': 1.25, 'lineWidth': 1.4,
        'declare': '#fff7b0', 'input': '#bcd9f5', 'output': '#c5e9c0',
        'assign': '#ffddb0', 'call': '#ebcdeb', 'if': '#f8cbd2',
        'while': '#d8ccf0', 'for': '#d8ccf0', 'do': '#d8ccf0',
        'terminal': '#e2e2e2', 'other': '#eeeeee'},
    'classic-red': {
        'bg': '#ffffff', 'line': '#111111', 'text': '#111111', 'muted': '#595959',
        'stroke': '#111111', 'strokeWidth': 1.5, 'lineWidth': 1.5,
        'declare': '#ffffff', 'assign': '#ffffff', 'call': '#ffffff', 'other': '#ffffff',
        'input': '#f0f0f0', 'output': '#f0f0f0',
        'if': {'fill': '#f8e3e3', 'stroke': '#c81e1e', 'width': 2},
        'while': {'fill': '#f8e3e3', 'stroke': '#c81e1e', 'width': 2},
        'for': {'fill': '#f8e3e3', 'stroke': '#c81e1e', 'width': 2},
        'do': {'fill': '#f8e3e3', 'stroke': '#c81e1e', 'width': 2},
        'terminal': {'fill': '#c81e1e', 'stroke': '#c81e1e', 'text': '#ffffff'}},
}
ESTIMATED = ('assign', 'call', 'if', 'while', 'for', 'do', 'terminal')
PAL = dict(THEMES['flowgorithm'])
PAL_OVERRIDDEN = set()


def set_theme(name='flowgorithm', path=None):
    global PAL, PAL_OVERRIDDEN
    PAL = dict(THEMES[name])
    PAL_OVERRIDDEN = set()
    if path:
        with open(path, encoding='utf-8') as f:
            over = json.load(f)
        PAL.update(over)
        PAL_OVERRIDDEN = set(over)


def role_style(role):
    v = PAL.get(role, PAL['other'])
    if isinstance(v, str):
        v = {'fill': v}
    return {'fill': v['fill'], 'stroke': v.get('stroke', PAL['stroke']),
            'width': v.get('width', PAL['strokeWidth']), 'text': v.get('text', PAL['text'])}


def _lum(c):
    c = c.lstrip('#')
    if len(c) == 3:
        c = ''.join(ch * 2 for ch in c)
    chans = []
    for i in (0, 2, 4):
        v = int(c[i:i + 2], 16) / 255
        chans.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * chans[0] + 0.7152 * chans[1] + 0.0722 * chans[2]


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def estimated_roles(theme):
    """Roles whose colors are guesses, not measured from Flowgorithm. Empty for other themes."""
    if theme != 'flowgorithm':
        return []
    return [r for r in ESTIMATED if r not in PAL_OVERRIDDEN]


def contrast_report():
    """WCAG contrast ratio of text on each element fill (AA needs >= 4.5)."""
    out = {r: round(contrast(role_style(r)['text'], role_style(r)['fill']), 1) for r in ROLES}
    out['branch-label'] = round(contrast(PAL['muted'], PAL['bg']), 1)
    return out


def build_css():
    css = '.fc-bg{fill:%s}' % PAL['bg']
    for r in ROLES:
        s = role_style(r)
        css += '.fc-%s{fill:%s;stroke:%s;stroke-width:%s}' % (r, s['fill'], s['stroke'], s['width'])
    css += '.fc-line{fill:none;stroke:%s;stroke-width:%s}.fc-ah{fill:%s}' % (PAL['line'], PAL.get('lineWidth', 1.5), PAL['line'])
    css += '.fc-text{fill:%s;font:%s}.fc-term-text{fill:%s;font:700 %s}' % (
        PAL['text'], FONT, role_style('terminal')['text'], FONT)
    css += '.fc-label{fill:%s;font:700 12px system-ui,Arial,sans-serif}' % PAL['muted']
    return css


def _make_measure():
    """Text width estimator. Uses Pillow + DejaVu Sans when available."""
    try:
        from PIL import ImageFont
        for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                  '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
            if os.path.exists(p):
                f = ImageFont.truetype(p, 13)
                return lambda s: f.getlength(s) * 0.98
    except Exception:
        pass
    return lambda s: len(s) * 7.3


MEASURE = _make_measure()
YES, NO = LABELS['en']


def shift(items, dx, dy):
    out = []
    for it in items:
        c = dict(it)
        if 'pts' in c:
            c['pts'] = [[p[0] + dx, p[1] + dy] for p in c['pts']]
        if 'x' in c:
            c['x'] += dx
        if 'y' in c:
            c['y'] += dy
        out.append(c)
    return out


EMPTY = lambda: {'w': 0, 'h': 0, 'cx': 0, 'items': [], 'empty': True}
line = lambda pts, arrow=False: {'k': 'line', 'pts': pts, 'arrow': bool(arrow)}
label = lambda x, y, s, anchor: {'k': 'label', 'x': x, 'y': y, 's': s, 'anchor': anchor}


def wrap_text(s, maxpx):
    words = [w for w in re.split(r'\s+', str(s)) if w]
    lines, cur = [], ''
    for w in words:
        while MEASURE(w) > maxpx and len(w) > 4:
            k = len(w)
            while k > 1 and MEASURE(w[:k]) > maxpx:
                k -= 1
            if cur:
                lines.append(cur)
                cur = ''
            lines.append(w[:k])
            w = w[k:]
        if not w:
            continue
        t = cur + ' ' + w if cur else w
        if MEASURE(t) <= maxpx:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or ['']


def widest(lines):
    return max([MEASURE(l) for l in lines] + [0])


def box(kind, text, role=None):
    role = role or {'term': 'terminal', 'io': 'output', 'box': 'assign', 'call': 'call'}[kind]
    lines = wrap_text(text, 250)
    tw = widest(lines)
    extra = 26 if kind == 'io' else 0
    w = max(tw + 2 * PADX + extra, 84 if kind == 'term' else 76)
    h = max(len(lines) * LH + 2 * PADY, 38)
    items = []
    if kind == 'term':
        items.append({'k': 'rect', 'x': 0, 'y': 0, 'w': w, 'h': h, 'rx': h / 2, 'cls': 'fc-' + role})
    elif kind == 'io':
        s = 12
        items.append({'k': 'poly', 'pts': [[s, 0], [w, 0], [w - s, h], [0, h]], 'cls': 'fc-' + role})
    else:
        items.append({'k': 'rect', 'x': 0, 'y': 0, 'w': w, 'h': h, 'rx': 3, 'cls': 'fc-' + role})
    if kind == 'call':
        items.append(line([[9, 0], [9, h]]))
        items.append(line([[w - 9, 0], [w - 9, h]]))
    items.append({'k': 'text', 'x': w / 2, 'y': h / 2, 'lines': lines,
                  'cls': 'fc-term-text' if kind == 'term' else 'fc-text', 'anchor': 'middle'})
    return {'w': w, 'h': h, 'cx': w / 2, 'items': items}


def diamond(text, role='if'):
    lines = wrap_text(text, 190)
    tw, th = widest(lines), len(lines) * LH
    b = max(30, th / 2 + 20)
    a = (tw / 2) / (1 - th / (2 * b)) + 8
    w, h = max(2 * a, 96), 2 * b
    return {'w': w, 'h': h, 'cx': w / 2, 'items': [
        {'k': 'poly', 'pts': [[w / 2, 0], [w, h / 2], [w / 2, h], [0, h / 2]], 'cls': 'fc-' + role},
        {'k': 'text', 'x': w / 2, 'y': h / 2, 'lines': lines, 'cls': 'fc-text', 'anchor': 'middle'}]}


def hexagon(text, role='for'):
    lines = wrap_text(text, 230)
    tw, s = widest(lines), 18
    w = max(tw + 2 * PADX + 2 * s, 110)
    h = max(len(lines) * LH + 2 * PADY + 8, 42)
    return {'w': w, 'h': h, 'cx': w / 2, 'items': [
        {'k': 'poly', 'pts': [[0, h / 2], [s, 0], [w - s, 0], [w, h / 2], [w - s, h], [s, h]], 'cls': 'fc-' + role},
        {'k': 'text', 'x': w / 2, 'y': h / 2, 'lines': lines, 'cls': 'fc-text', 'anchor': 'middle'}]}


def seq(nodes):
    nodes = [n for n in nodes if n and not n.get('empty')]
    if not nodes:
        return EMPTY()
    CX = max(n['cx'] for n in nodes)
    right = max(n['w'] - n['cx'] for n in nodes)
    y, items = 0, []
    for i, n in enumerate(nodes):
        if i > 0:
            items.append(line([[CX, y], [CX, y + GAP]], True))
            y += GAP
        items += shift(n['items'], CX - n['cx'], y)
        y += n['h']
    return {'w': CX + right, 'h': y, 'cx': CX, 'items': items}


def block_seq(parent):
    return seq([stmt_node(c) for c in kids(parent)])


def if_node(el):
    d = diamond(attr(el, 'expression'))
    T, E2 = block_seq(kid(el, 'then')), block_seq(kid(el, 'else'))
    vT = {'w': 20, 'cx': 10} if T.get('empty') else T
    vE = {'w': 20, 'cx': 10} if E2.get('empty') else E2
    a = d['w'] / 2
    gap = max(36, 2 * a + 12 - (vT['w'] - vT['cx']) - vE['cx'])
    Lcx, Rcx = vT['cx'], vT['w'] + gap + vE['cx']
    mid, W = (Lcx + Rcx) / 2, vT['w'] + gap + vE['w']
    cy, yB = d['h'] / 2, d['h'] + GAP
    yBottom = yB + max(0 if T.get('empty') else T['h'], 0 if E2.get('empty') else E2['h'])
    yJoin = yBottom + 22
    items = shift(d['items'], mid - a, 0)
    items.append(line([[mid - a, cy], [Lcx, cy], [Lcx, yJoin if T.get('empty') else yB]], not T.get('empty')))
    if not T.get('empty'):
        items += shift(T['items'], Lcx - T['cx'], yB)
        items.append(line([[Lcx, yB + T['h']], [Lcx, yJoin]]))
    items.append(line([[mid + a, cy], [Rcx, cy], [Rcx, yJoin if E2.get('empty') else yB]], not E2.get('empty')))
    if not E2.get('empty'):
        items += shift(E2['items'], Rcx - E2['cx'], yB)
        items.append(line([[Rcx, yB + E2['h']], [Rcx, yJoin]]))
    items.append(line([[Lcx, yJoin], [Rcx, yJoin]]))
    items += [label(Lcx - 6, cy + 18, YES, 'end'), label(Rcx + 6, cy + 18, NO, 'start')]
    return {'w': W, 'h': yJoin, 'cx': mid, 'items': items}


def loop_node(el, head_text, hexa, role):
    H = hexagon(head_text, role) if hexa else diamond(head_text, role)
    B = block_seq(el)
    lm = rm = 36
    Be = B.get('empty')
    left = max(H['cx'], 0 if Be else B['cx'])
    right = max(H['w'] - H['cx'], 0 if Be else B['w'] - B['cx'])
    CX = lm + left
    W = CX + right + rm
    hx, cy = CX - H['cx'], H['h'] / 2
    yB = H['h'] + GAP
    bh = 0 if Be else B['h']
    yLoop, yExit = yB + bh + 24, yB + bh + 24 + 28
    xL, xR = CX - left - 18, CX + right + 18
    items = shift(H['items'], hx, 0)
    if not Be:
        items.append(line([[CX, H['h']], [CX, yB]], True))
        items += shift(B['items'], CX - B['cx'], yB)
        items.append(line([[CX, yB + bh], [CX, yLoop], [xL, yLoop], [xL, cy], [hx, cy]], True))
    else:
        items.append(line([[CX, H['h']], [CX, yLoop], [xL, yLoop], [xL, cy], [hx, cy]], True))
    items.append(line([[hx + H['w'], cy], [xR, cy], [xR, yExit], [CX, yExit]]))
    items += [label(CX + 7, H['h'] + 18, YES, 'start'), label(hx + H['w'] + 6, cy - 6, NO, 'start')]
    return {'w': W, 'h': yExit, 'cx': CX, 'items': items}


def do_node(el):
    B, D = block_seq(el), diamond(attr(el, 'expression'), 'do')
    lm, rm = 56, 36  # extra left room keeps the Yes label clear of the back edge
    Be = B.get('empty')
    left = max(D['cx'], 0 if Be else B['cx'])
    right = max(D['w'] - D['cx'], 0 if Be else B['w'] - B['cx'])
    CX = lm + left
    W = CX + right + rm
    yB = 24
    bh = 0 if Be else B['h']
    yD = yB + bh + GAP
    items = [line([[CX, 0], [CX, yB]], True)]
    if not Be:
        items += shift(B['items'], CX - B['cx'], yB)
    items.append(line([[CX, yB + bh], [CX, yD]], True))
    items += shift(D['items'], CX - D['cx'], yD)
    dcy = yD + D['h'] / 2
    xL, h = CX - left - 38, yD + D['h'] + 26
    items.append(line([[CX - D['cx'], dcy], [xL, dcy], [xL, 10], [CX, 10]]))
    items.append(line([[CX, yD + D['h']], [CX, h]]))
    items += [label(CX - D['cx'] - 8, dcy - 9, YES, 'end'), label(CX + 7, yD + D['h'] + 16, NO, 'start')]
    return {'w': W, 'h': h, 'cx': CX, 'items': items}


def stmt_node(el):
    t = el.tag
    if t == 'declare':
        arr = '[%s]' % attr(el, 'size') if attr(el, 'array') == 'True' else ''
        return box('box', 'Declare %s%s As %s' % (attr(el, 'name'), arr, attr(el, 'type')), 'declare')
    if t == 'input':
        return box('io', 'Input ' + attr(el, 'variable'), 'input')
    if t == 'output':
        return box('io', 'Output ' + attr(el, 'expression'), 'output')
    if t == 'assign':
        return box('box', attr(el, 'variable') + ' = ' + attr(el, 'expression'), 'assign')
    if t == 'call':
        return box('call', 'Call ' + attr(el, 'expression'))
    if t == 'if':
        return if_node(el)
    if t == 'while':
        return loop_node(el, attr(el, 'expression'), False, 'while')
    if t == 'for':
        st = attr(el, 'step')
        dec = attr(el, 'direction') == 'dec'
        head = '%s = %s%s%s%s' % (attr(el, 'variable'), attr(el, 'start'),
                                  ' down to ' if dec else ' to ', attr(el, 'end'),
                                  ' step ' + st if st and st != '1' else '')
        return loop_node(el, head, True, 'for')
    if t == 'do':
        return do_node(el)
    if t == 'comment':
        return None
    return box('box', '<%s>' % t, 'other')


def build_function(fn):
    name = attr(fn, 'name') or 'Main'
    params = ', '.join(p for p in (attr(p, 'name') for p in kids(kid(fn, 'parameters'), 'parameter')) if p)
    rv, ty = attr(fn, 'variable'), attr(fn, 'type')
    nodes = [box('term', '%s(%s)' % (name, params) if params else name)]
    nodes += [stmt_node(c) for c in kids(kid(fn, 'body'))]
    nodes.append(box('term', 'Return ' + rv if ty != 'None' and rv else 'End'))
    return seq(nodes)


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def f1(n):
    r = round(n * 10) / 10
    return str(int(r)) if r == int(r) else str(r)


def draw_items(items, mid):
    out = []
    for it in items:
        k = it['k']
        if k == 'rect':
            out.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" class="%s"/>' % (
                f1(it['x']), f1(it['y']), f1(it['w']), f1(it['h']), f1(it['rx']), it['cls']))
        elif k == 'poly':
            out.append('<polygon points="%s" class="%s"/>' % (
                ' '.join('%s,%s' % (f1(p[0]), f1(p[1])) for p in it['pts']), it['cls']))
        elif k == 'line':
            out.append('<polyline points="%s" class="fc-line"%s/>' % (
                ' '.join('%s,%s' % (f1(p[0]), f1(p[1])) for p in it['pts']),
                ' marker-end="url(#%s)"' % mid if it['arrow'] else ''))
        elif k == 'text':
            n = len(it['lines'])
            y0 = it['y'] - (n - 1) * LH / 2 + 4.6
            spans = ''.join('<tspan x="%s" y="%s">%s</tspan>' % (f1(it['x']), f1(y0 + i * LH), esc(l))
                            for i, l in enumerate(it['lines']))
            out.append('<text class="%s" text-anchor="%s">%s</text>' % (it['cls'], it['anchor'], spans))
        elif k == 'label':
            out.append('<text class="fc-label" x="%s" y="%s" text-anchor="%s">%s</text>' % (
                f1(it['x']), f1(it['y']), it['anchor'], esc(it['s'])))
    return ''.join(out)


STEP_TAGS = ('declare', 'assign', 'input', 'output', 'call', 'if', 'while', 'for', 'do')


def render_svg(root, title='Flowchart'):
    fns = kids(root, 'function')
    fns.sort(key=lambda f: 0 if attr(f, 'name').lower() == 'main' else 1)
    nodes = [build_function(f) for f in fns]
    M, GX = 30, 80
    x, H, items = M, 0, []
    for n in nodes:
        items += shift(n['items'], x, M)
        x += n['w'] + GX
        H = max(H, n['h'])
    W, Ht = int(-(-(x - GX + M) // 1)), int(-(-(H + 2 * M) // 1))
    mid = 'fc-ah-1'
    inner = ('<defs><marker id="%s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
             'orient="auto"><path d="M0,0 L10,5 L0,10 z" class="fc-ah"/></marker></defs>' % mid) + draw_items(items, mid)
    css = build_css()
    steps = sum(1 for f in fns for e in f.iter() if e.tag in STEP_TAGS)
    desc = 'Flowchart "%s": %d step%s in %d function%s (%s).' % (
        title, steps, '' if steps == 1 else 's', len(fns), '' if len(fns) == 1 else 's',
        ', '.join(attr(f, 'name') for f in fns))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d" role="img" aria-labelledby="fc-title fc-desc"><title id="fc-title">%s</title>'
            '<desc id="fc-desc">%s</desc><style>%s</style><rect width="100%%" height="100%%" class="fc-bg"/>%s</svg>\n'
            % (W, Ht, W, Ht, esc(title), esc(desc), css, inner))


# --------------------------------------------------------------------------- pipeline

def process(raw):
    notes = []
    src = extract_xml(raw)
    root, err = parse(src)
    if err:
        fixed = repair_attrs(src)
        if fixed != src:
            root2, err2 = parse(fixed)
            if not err2:
                root, err, src = root2, None, fixed
                notes.append('Special characters in attributes (quote, &, <, >) were auto-escaped.')
    if err:
        return {'fatal': err, 'errors': [{'text': err, 'where': ''}], 'warnings': [], 'notes': notes,
                'xml': src, 'svg': None, 'name': ''}
    normalize(root, notes)
    xml = serialize(root)
    errors, warnings = lint(root)
    svg = None
    name = next((a.get('value') for a in kids(kid(root, 'attributes'), 'attribute') if a.get('name') == 'name'), '')
    try:
        svg = render_svg(root, name or 'Flowchart')
    except Exception as e:  # keep going: the .fprg is still useful
        warnings.append({'text': 'Diagram could not be drawn: %s' % e, 'where': ''})
    return {'fatal': None, 'errors': errors, 'warnings': warnings, 'notes': notes, 'xml': xml, 'svg': svg, 'name': name}


def slug(s):
    s = re.sub(r'[^A-Za-z0-9 _-]+', '', s or '').strip().replace(' ', '-')
    return s[:60] or 'flowchart'


def svg_to_png(svg_path, png_path):
    try:
        import cairosvg  # type: ignore
        cairosvg.svg2png(url=svg_path, write_to=png_path, scale=2)
        return True
    except Exception:
        pass
    for exe, args in (('rsvg-convert', ['-z', '2', '-o', png_path, svg_path]),
                      ('inkscape', [svg_path, '-o', png_path, '--export-dpi=192'])):
        if shutil.which(exe):
            if subprocess.run([exe] + args, capture_output=True).returncode == 0:
                return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('input')
    ap.add_argument('--out-dir', default='.')
    ap.add_argument('--name', help='base file name (default: from flowchart name attribute)')
    ap.add_argument('--png', action='store_true')
    ap.add_argument('--lang', choices=['id', 'en'], default='en', help='branch labels: en = Yes/No, id = Ya/Tidak')
    ap.add_argument('--theme', choices=sorted(THEMES), default='flowgorithm',
                    help='color theme (default: flowgorithm = pastel, per-element like Flowgorithm)')
    ap.add_argument('--palette', help='JSON file overriding palette keys, e.g. {"assign": "#ffd9a8"}')
    ap.add_argument('--dump-palette', action='store_true', help='print the chosen theme as JSON and exit')
    a = ap.parse_args()
    global YES, NO
    YES, NO = LABELS[a.lang]
    set_theme(a.theme, a.palette)
    if a.dump_palette:
        print(json.dumps(PAL, indent=2))
        return

    raw = sys.stdin.read() if a.input == '-' else open(a.input, encoding='utf-8').read()
    res = process(raw)
    report = {'ok': not res['fatal'] and not res['errors'], 'fatal': res['fatal'], 'errors': res['errors'],
              'warnings': res['warnings'], 'notes': res['notes'], 'files': [],
              'theme': a.theme, 'estimated_roles': estimated_roles(a.theme), 'text_contrast': contrast_report()}
    if res['fatal']:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        sys.exit(2)
    if report['estimated_roles']:
        report['notes'].append('Colors for %s are estimates, not measured from Flowgorithm (see references/palette.md).'
                               % ', '.join(report['estimated_roles']))
    os.makedirs(a.out_dir, exist_ok=True)
    base = os.path.join(a.out_dir, a.name or slug(res['name']))
    with open(base + '.fprg', 'w', encoding='utf-8') as f:
        f.write(res['xml'])
    report['files'].append(base + '.fprg')
    if res['svg']:
        with open(base + '.svg', 'w', encoding='utf-8') as f:
            f.write(res['svg'])
        report['files'].append(base + '.svg')
        if a.png:
            if svg_to_png(base + '.svg', base + '.png'):
                report['files'].append(base + '.png')
            else:
                report['notes'].append('PNG skipped: install cairosvg (pip install cairosvg) or rsvg-convert.')
    print(json.dumps(report, indent=2, ensure_ascii=False))
    sys.exit(1 if res['errors'] else 0)


if __name__ == '__main__':
    main()
