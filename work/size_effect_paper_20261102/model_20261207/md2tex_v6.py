# -*- coding: utf-8 -*-
"""Build latex_ijms/main.tex for manuscript v6.
New prose is converted from manuscript_v6.md; methods 2.1-2.4, Tables 1-2, figure environments of Figs. 1-4, 6, 7, S1 and the
declarations are reused from the v5 main.tex.  usage: python md2tex_v6.py <manuscript_v6.md> <old main.tex> <out main.tex>"""
import re, sys
md_p, old_p, out_p = sys.argv[1:4]
md = open(md_p, encoding='utf-8').read()
old = open(old_p, encoding='utf-8').read()

KEYS = ['gibson1997', 'ashby2006', 'maconachie2019', 'benedetti2021', 'sun2021', 'xu2025', 'iso13314', 'lakes1983', 'andrews2001',
        'yoder2018', 'yoder2019', 'wheel2015', 'kirchhof2023', 'veluvali2026', 'onck2001', 'chen2002', 'tekoglu2011', 'lozanovski2019',
        'echeta2021', 'brezny1990', 'celik2026']


def msec(a, b):
    i = md.index(a); j = md.index(b, i + len(a)); return md[i + len(a):j]


def osec(a, b):
    i = old.index(a); j = old.index(b, i); return old[i:j]


FIG = {'1': 'fig:overview', '2': 'fig:geometry', '3': 'fig:experiment', '4': 'fig:separation', '5': 'fig:map', '6': 'fig:compare',
       '7': 'fig:limits', 'S1': 'fig:mass'}
TAB = {'1': 'tab:exp', '2': 'tab:sim', '3': 'tab:terms', '4': 'tab:transfer'}
SEC = {'2.4': 'sec:metrics', '2.5': 'sec:model', '2.6': 'sec:stats', '3.1': 'sec:measured', '3.2': 'sec:a', '3.3': 'sec:b', '3.4': 'sec:product',
       '3.5': 'sec:map', '3.6': 'sec:flat', '3.7': 'sec:fails', '3.8': 'sec:carry', '2.7': 'sec:transfer', '4.1': 'sec:sign', '4.2': 'sec:prediction', '4.3': 'sec:testing'}


def refs(t):
    t = t.replace('Figs. 1b, 2b', r'Figs.~\ref{fig:overview}b and \ref{fig:geometry}b')
    t = re.sub(r'Figs?\. (S1|\d)((?:[a-f](?:, [a-f])*)?)', lambda m: 'Fig.~\\ref{' + FIG[m.group(1)] + '}' + m.group(2), t)
    t = re.sub(r'Tables? (\d)', lambda m: 'Table~\\ref{' + TAB[m.group(1)] + '}', t)
    t = re.sub(r'Sections? (\d\.\d)', lambda m: 'Section~\\ref{' + SEC[m.group(1)] + '}', t)
    t = re.sub(r'limitation (\d)', r'limitation~\1', t)
    t = t.replace('Tables~\\ref{tab:exp}–2', 'Tables~\\ref{tab:exp}--\\ref{tab:sim}')
    return t


VAR = r'(?<![\w$\\])'
def inline(s):
    s = s.replace('%', r'\%').replace('&', r'\&')
    s = re.sub(r'\[BLANK: ([^\]]*)\]', lambda m: r'\blank{' + m.group(1) + '}', s)
    s = re.sub(r'\[(\d+(?:, \d+)*)\]', lambda m: r'\cite{' + ','.join(KEYS[int(k) - 1] for k in m.group(1).split(', ')) + '}', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'\\textbf{\1}', s)
    # symbols with subscripts first
    rep = [('W40', r'$\W$'), ('W∞', r'$W_\infty$'), ('W_p', r'$W_p$'), ('W_c', r'$W_c$'), ('ρ_p', r'$\rho_p$'), ('ρ_c', r'$\rho_c$'),
           ('ρ∞', r'$\rho_\infty$'), ('ρ_s', r'$\rho_s$'), ('N_x × N_y × N_z', r'$N_x \times N_y \times N_z$'),
           ('Π_i(1 + a_i/N_i)(1 + b_i/N_i)', r'$\prod_i(1 + a_i/N_i)(1 + b_i/N_i)$'), ('ab/N²', r'$ab/N^2$'), ('N²', r'$N^2$'),
           ('(N + 1)²', r'$(N+1)^2$'), ('1/N²', r'$1/N^2$'), ('R²', r'$R^2$'), ('MJ m⁻³', r'MJ\,m$^{-3}$'), ('g cm⁻³', r'g\,cm$^{-3}$'),
           ('η', r'$\eta$'), ('ε', r'$\varepsilon$'), ('≈', r'$\approx$'), ('≥', r'$\ge$'), ('≤', r'$\le$'), ('≪', r'$\ll$'),
           ('±', r'$\pm$'), ('×', r'$\times$'), ('—', '---'), ('–', '--'), ('→', r'$\to$'), ('†', r'\dg{}')]
    for a, b in rep: s = s.replace(a, b)
    # variables
    s = re.sub(VAR + r'(\d*)(N|n|r|p|S|a|b)(?=\s*(=|/|\+|≥|<|>|\)|,|\.|;|:| ≈| ≥| ≤| >| <| \+| and | from| alone| changes| over| beyond| is| with| a| b| does| should| as| term| of| to| must| also| moves| becomes| fitted| follows| can| has| \$))',
               lambda m: m.group(0), s)
    return s


def mathify(s):
    """italicise single-letter variables in contexts that cannot be the article 'a'"""
    pats = [r'\bN = ', r'\bn = ', r'\br = ', r'\bp = ', r'\bp < ', r'\bS = ', r'\ba = ', r'\bb = ', r'\bS > 0', r'\bS < 0', r'\b1/N\b',
            r'\ba/N\b', r'\bb/N\b', r'\ba \+ b\b', r'\(a, b\)', r'\ba ≥ 0', r'\ba ≤ 0', r'\ba > 0', r'\ba ≈ 0', r'\b1 \+ S/N\b',
            r'\b\|S\|/ε', r'\|S\|', r'\bN ≈ ', r'\bN ≥ 2', r'\bN ≥ 3']
    return s


# ---- the conversion of a block of md prose ----
def block(t):
    out = []; lst = None
    for para in re.split(r'\n\s*\n', t.strip()):
        p = para.strip()
        if not p: continue
        if p.startswith('<!--'): continue
        if p.startswith('### ') or p.startswith('## ') or p.startswith('# '):
            raise ValueError('heading inside block: ' + p[:40])
        if re.match(r'^\d+\. ', p):
            items = re.split(r'\n(?=\d+\. )', p)
            out.append('\\begin{enumerate}\n' + '\n'.join('\\item ' + conv(re.sub(r'^\d+\. ', '', i)) for i in items) + '\n\\end{enumerate}')
        elif p.startswith('- '):
            items = re.split(r'\n(?=- )', p)
            out.append('\\begin{itemize}\n' + '\n'.join('\\item ' + conv(i[2:]) for i in items) + '\n\\end{itemize}')
        else:
            m = re.match(r'^\*\*([^*]+)\*\* ', p)
            if m:
                out.append('\\paragraph{' + conv(m.group(1).rstrip('.')) + '} ' + conv(p[m.end():]))
            else:
                out.append(conv(p))
    return '\n\n'.join(out)


VARS = re.compile(r'(?<![\w\\$])(N|n|r|p|S|a|b|m)(?![\w$])')
SAFE_AFTER = re.compile(r'^\s*(=|<|>|≥|≤|≈|/|\+|−|\)|,|\.|;|:|$)')


def conv(p):
    p = refs(p.replace('\n', ' '))
    p = re.sub(r'\\ref\{[^}]*\}|\\eqref\{[^}]*\}', lambda m: m.group(0).replace('a', '\x03').replace('b', '\x04').replace('p', '\x05').replace('m', '\x06').replace('r', '\x07').replace('S', '\x0e').replace('n', '\x0f'), p)
    # protect: italicise variables. 'a' and 'S'/'p'/'m' only in safe contexts
    def repl(m):
        v = m.group(1); after = p[m.end():m.end() + 12]; before = p[max(0, m.start() - 12):m.start()]
        if v in 'Nn':
            if v == 'n' and not re.match(r'^\s*=', after): return v
            return '\x01' + v + '\x02'
        if v in 'ab':
            ok = SAFE_AFTER.match(after) or re.search(r'(weighed|CAD|term|the|with|of|where|and|both|from|that|comparing|plane|minus|in|terms|mainly|gives) $', before) and not re.match(r'^\s+[a-z]{3,}', after) \
                or re.match(r'^ (alone|from|is|has|follows|should|must|also|moves|exceeds|comes|of either|is not)', after)
            if v == 'a' and re.match(r'^ [a-z]', after) and not re.match(r'^ (alone|from|is|has|follows|should|must|also|moves|exceeds|comes|of either|and|by|in|=|with)\b', after):
                ok = False
            if v == 'a' and re.match(r'^ (\d|[a-z]{2,} [a-z])', after) and not re.match(r'^ (alone|from|is|has|follows|should|must|also|moves|exceeds|comes|and|by|in|with)\b', after):
                ok = False
            return '\x01' + v + '\x02' if ok else v
        if v in 'Srpm':
            ok = re.match(r'^\s*(=|<|>|≈|/|,|\.|\)|;)', after) or (v == 'S' and re.match(r'^ (correlates|is|from|of|values|tracks|uses|would|falls|with|=)', after)) or re.search(r'(boundary number|model|test|measured|the|with|that|of|and|first-order sum a \+ b,|Equation \(5\) allows either sign|weighed a) $', before) and v == 'S'
            if v == 'r' and not re.match(r'^\s*=', after): ok = False
            if v in 'pm' and not re.match(r'^\s*(=|<)', after): ok = False
            return '\x01' + v + '\x02' if ok else v
        return v
    p = VARS.sub(repl, p)
    p = re.sub(r'\x01(\w)\x02', r'$\1$', p)
    p = inline(p)
    # tidy: merge adjacent math like $N$ = 2 -> $N = 2$
    p = re.sub(r'\$(\w)\$ = (\d+(?:\.\d+)?)', r'$\1 = \2$', p)
    p = re.sub(r'\$(\w)\$ \$\\(ge|le|approx)\$ (\d+(?:\.\d+)?)', r'$\1 \\\2 \3$', p)
    p = p.replace('−', '$-$')
    p = re.sub(r'\$\$', '', p)
    for _ in range(3):
        p = re.sub(r'\$([^$ ]{1,30})\$/\$([^$ ]{1,30})\$', r'$\1/\2$', p)
        p = re.sub(r'\$(\w)\$ \+ \$(\w)\$', r'$\1 + \2$', p)
        p = re.sub(r'\$(\w)\$ \$\\approx\$ \$([^$]{1,20})\$', r'$\1 \\approx \2$', p)
        p = re.sub(r'\$(\w)\$ = \$-\$(\d+(?:\.\d+)?)', r'$\1 = -\2$', p)
        p = re.sub(r'\$(\w)\$ = (\d+(?:\.\d+)?)', r'$\1 = \2$', p)
        p = re.sub(r'\(\$a\$, \$b\$\)', r'$(a, b)$', p)
        p = re.sub(r'(?<![\d.])1 \+ \$([^$ ]{1,10})\$', r'$1 + \1$', p)
        p = re.sub(r'\$([^$]{1,40})\$\(\$([^$]{1,40})\$\)', r'$\1(\2)$', p)
        p = re.sub(r'\$([^$]{1,40})\$ = \$([^$]{1,40})\$', r'$\1 = \2$', p)
        p = re.sub(r'\$(\w)\$ (>|<) 0', r'$\1 \2 0$', p)
        p = re.sub(r'\b(weighed|CAD|shifts|either) a\b(?! (whole|separate|shape|product))', r'\1 $a$', p)
        p = re.sub(r'(?<![\w$\\{])b(?= (but|strongly|of|with|correlates|treated|\(cut))', r'$b$', p)
        p = p.replace('$a$ + b', '$a + b$').replace('($N$ + 1)²', '$(N+1)^2$')
        p = re.sub(r'\$(\w)\$ \$\\(ge|le|approx|ll)\$ (\d+(?:\.\d+)?)', r'$\1 \\\2 \3$', p)
    p = re.sub(r'(\\ref\{fig:[^}]*\})\$([a-f])\$', r'\1\2', p)
    p = re.sub(r'(?<![\w$\\{])S(?=: )', r'$S$', p)
    for k, v in (('\x03', 'a'), ('\x04', 'b'), ('\x05', 'p'), ('\x06', 'm'), ('\x07', 'r'), ('\x0e', 'S'), ('\x0f', 'n')):
        p = p.replace(k, v)
    return p


def table_md(t, caption, label, colspec):
    rows = [r for r in t.strip().split('\n') if r.startswith('|')]
    head = [c.strip() for c in rows[0].strip('|').split('|')]
    body = [[c.strip() for c in r.strip('|').split('|')] for r in rows[2:]]
    L = ['\\begin{table}[!htbp]', '\\centering', '\\caption{' + caption + '}', '\\label{' + label + '}', '\\footnotesize',
         '\\resizebox{\\textwidth}{!}{%', '\\begin{tabular}{' + colspec + '}', '\\toprule', ' & '.join(conv(h) for h in head) + ' \\\\', '\\midrule']
    L += [' & '.join(conv(c) for c in r) + ' \\\\' for r in body]
    L += ['\\bottomrule', '\\end{tabular}}', '\\end{table}']
    return '\n'.join(L)


def sec(title, label, star=False, sub=False):
    return ('\\subsection' if sub else '\\section') + '{' + conv(title) + '}\n\\label{' + label + '}\n\n'


title = re.search(r'\n1\. (.+)', msec('# Working titles', '# Highlights')).group(1)
alt = re.search(r'\n2\. (.+)', msec('# Working titles', '# Highlights')).group(1)
abstract = conv(msec('# Abstract', '# 1. Introduction').strip())

pre = old[:old.index('\\begin{document}')]
pre = re.sub(r'^%% Size-effect paper, LaTeX version of manuscript_v5.md \(2026-12-05\), prepared for',
             '%% Size-effect paper, LaTeX version of manuscript_v6.md (2026-12-08), prepared for', pre)
pre = pre.replace('%% Red [BLANK: ...] = data or fact still missing; blue [REF: ...] = citation still to be found.',
                  '%% Red [BLANK: ...] = data or fact still missing.')
front = old[old.index('\\begin{document}'):old.index('\\begin{abstract}')]
front = re.sub(r'\\title\{[^}]*\}', lambda m: '\\title{' + title + '}', front)
front = re.sub(r'%% Alternative title: .*', '%% Alternative title: ' + alt, front)
kw = old[old.index('\\end{abstract}'):old.index('%% =====================================================================\n\\section{Introduction}')]
kw = kw.replace('\\sep Boundary effect', '\\sep Boundary effect \\sep Scaling law')

intro = msec('# 1. Introduction', '# 2. Methods')
methods_old = osec('%% =====================================================================\n\\section{Methods}', '\\subsection{Statistics}')
m25 = msec('## 2.5 The boundary model', '## 2.6 Statistics')
m26 = msec('## 2.6 Statistics', '## 2.7 Transfer test')
m27 = msec('## 2.7 Transfer test', '# 3. Results')

EQ3 = '\\begin{equation}\nW_p(N) = W_c(N)\\,\\frac{\\rho_p(N)}{\\rho_c(N)},\n\\label{eq:formula}\n\\end{equation}'
EQ4 = '\\begin{equation}\n\\W(N) = W_\\infty \\left(1 + \\frac{b}{N}\\right)\\left(1 + \\frac{a}{N}\\right).\n\\label{eq:boundary}\n\\end{equation}'
EQ5 = '\\begin{equation}\nS \\approx a + b.\n\\label{eq:S}\n\\end{equation}'


def eqs(t):
    t = re.sub(r'\n  W_p\(N\) = W_c\(N\) · ρ_p\(N\)/ρ_c\(N\),  \(3\)\n', '\n@@EQ3@@\n', t)
    t = re.sub(r'\n  W40\(N\) = W∞ \(1 \+ b/N\)\(1 \+ a/N\)\.  \(4\)\n', '\n@@EQ4@@\n', t)
    t = re.sub(r'\n  S ≈ a \+ b\.  \(5\)\n', '\n@@EQ5@@\n', t)
    return t


def body(t):
    t = eqs(t)
    t = re.sub(r'Eqs?\. \((\d)\)', lambda m: {'3': r'Eq.~\eqref{eq:formula}', '4': r'Eq.~\eqref{eq:boundary}', '5': r'Eq.~\eqref{eq:S}'}[m.group(1)], t)
    t = re.sub(r'Equation \((\d)\)', lambda m: {'3': r'Equation~\eqref{eq:formula}', '4': r'Equation~\eqref{eq:boundary}', '5': r'Equation~\eqref{eq:S}'}[m.group(1)], t)
    t = re.sub(r'\(Eq\. (\d);', lambda m: '(Eq.~\\eqref{eq:formula};', t)
    out = block(t)
    out = out.replace('@@EQ3@@', EQ3).replace('@@EQ4@@', EQ4).replace('@@EQ5@@', EQ5)
    out = re.sub(r'(?<!\w)\$?\\?\{?eq:formula\}?', lambda m: m.group(0), out)
    return out


def figenv(stem):
    i = old.index('figures/' + stem + '.pdf'); a = old.rindex('\\begin{figure}', 0, i); b = old.index('\\end{figure}', i) + len('\\end{figure}')
    return old[a:b]


def tabenv(label):
    i = old.index('\\label{' + label + '}'); a = old.rindex('\\begin{table}', 0, i); b = old.index('\\end{table}', i) + len('\\end{table}')
    return old[a:b]


res = md[md.index('# 3. Results'):md.index('# References')]
parts = re.split(r'\n(?=#{1,2} )', res)
SECLAB = {}
tex_res = []
for prt in parts:
    h = prt.split('\n', 1)[0]; txt = prt.split('\n', 1)[1] if '\n' in prt else ''
    m = re.match(r'^(#+) (\d(?:\.\d)?)\.? (.+)$', h)
    lvl, num, ttl = m.group(1), m.group(2), m.group(3)
    if lvl == '#':
        lab = {'3': 'sec:results', '4': 'sec:discussion', '5': 'sec:conclusions', '6': 'sec:limitations'}[num]
        tex_res.append('%% =====================================================================\n\\section{' + ttl + '}\n\\label{' + lab + '}\n')
    else:
        tex_res.append('\\subsection{' + conv(ttl) + '}\n\\label{' + SEC[num] + '}\n')
    # tables in this part
    if num == '3.1':
        txt = re.sub(r'Table 1\..*?\n\n\|.*?\n\n', '', txt, flags=re.S); tex_res.append(tabenv('tab:exp'))
    if num == '3.2':
        txt = re.sub(r'Table 2\..*?\n\n\|.*?\n\n', '', txt, flags=re.S); tex_res.append(tabenv('tab:sim'))
    if num == '3.5':
        cap = re.search(r'Table 3\. (.*?)\n', txt).group(1)
        tb = re.search(r'\n(\|.*?)\n\n', txt, flags=re.S).group(1)
        txt = re.sub(r'Table 3\..*?\n\n\|.*?\n\n', '', txt, flags=re.S)
        tex_res.append(table_md(tb, conv(cap), 'tab:terms', 'lcccccc'))
    if num == '3.8':
        cap = re.search(r'Table 4\. (.*?)\n', txt).group(1)
        tb = re.search(r'\n(\|.*?)\n\n', txt, flags=re.S).group(1)
        txt = re.sub(r'Table 4\..*?\n\n\|.*?\n\n', '', txt, flags=re.S)
        tex_res.append(table_md(tb, conv(cap), 'tab:transfer', 'lcccc'))
    if txt.strip():
        tex_res.append(body(txt))
    if num == '3.1': tex_res += [figenv('fig1_overview'), figenv('fig2_geometry'), figenv('fig3_experiment')]
    if num == '3.4': tex_res.append(figenv('fig4_separation'))
    if num == '3.5':
        cap = conv(re.search(r'\*\*Fig\. 5\.\*\* (.*?)\n', md).group(1))
        tex_res.append('\\begin{figure}[!htbp]\n\\centering\n\\includegraphics[width=\\textwidth]{figures/fig5_boundary_map.pdf}\n\\caption{\\textbf{'
                       + cap.split('. ', 1)[0] + '.} ' + cap.split('. ', 1)[1] + '}\n\\label{fig:map}\n\\end{figure}')
    if num == '3.7':
        tex_res += [figenv('fig5_exp_vs_model'), figenv('fig6_limits')]
tex_res = '\n\n'.join(tex_res)

decl = old[old.index('%% =====================================================================\n%% Declarations'):old.index('\\end{document}')]
supp = figenv('fig7_per_mass').replace('\\begin{figure}[!htbp]', '\\renewcommand{\\thefigure}{S1}\n\\begin{figure}[!htbp]')

intro_tex = '%% =====================================================================\n\\section{Introduction}\n\\label{sec:intro}\n\n' + body(intro)
m_tex = (methods_old + '\\subsection{The boundary model}\n\\label{sec:model}\n\n' + body(m25) + '\n\n\\subsection{Statistics}\n\\label{sec:stats}\n\n' + body(m26) + '\n\n'
         + '\\subsection{Transfer test}\n\\label{sec:transfer}\n\n' + body(m27) + '\n\n')
doc = (pre + front + '\\begin{abstract}\n' + abstract + '\n' + kw + intro_tex + '\n\n' + m_tex + tex_res + '\n\n' + decl
       + '\n%% Supplementary figure (move to a separate supplementary file at submission)\n\\clearpage\n' + supp + '\n\n\\end{document}\n')
doc = refs(doc) if False else doc
# apply cross-reference conversion only to the generated prose (old environments already use \ref)
for a_, b_ in [(r'$\rho_p(N)$/$\rho_c(N) = 1 + a/N$', r'$\rho_p(N)/\rho_c(N) = 1 + a/N$'),
               (r'$\rho_p/\rho_c$ $-$ 1', r'$\rho_p/\rho_c - 1$'),
               (r'$N$ $\approx$ |S|/$\varepsilon$', r'$N \approx |S|/\varepsilon$'),
               (r'$N$ $\times$ $N$ $\times$ 2$N$', r'$N \times N \times 2N$'),
               (r'$W_\infty$ $\prod_i', r'$W_\infty \prod_i'),
               (r' 1/$N$', r' $1/N$'), (r'(1/$N$', r'($1/N$'), (r' |S|', r' $|S|$')]:
    doc = doc.replace(a_, b_)
doc = (doc.replace('"$\\W$ $\\ge$ target"', "``$\\W \\ge$ target''").replace('ratio of Eq. (3)', 'ratio of Eq.~\\eqref{eq:formula}')
       .replace('$p < 0$.05', '$p < 0.05$').replace('ğ', r'\u{g}'))
doc = doc.replace(r'$N \approx $|S|$/\varepsilon$', r'$N \approx |S|/\varepsilon$').replace(r'$|S|$ $\ll$ 1', r'$|S| \ll 1$')
open(out_p, 'w', encoding='utf-8').write(doc)
print(len(doc))
