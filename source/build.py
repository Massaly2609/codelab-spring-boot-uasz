"""
Construit le site guide du TP à partir de guide.html (le texte) et du projet gestion-etudiants (le code).

    python build.py                      -> écrit ../index.html (à ouvrir dans un navigateur, même hors ligne)
    python build.py --artifact chemin    -> écrit aussi la version « page seule » pour une publication en ligne

Le code affiché sur le site est lu directement dans le projet testé : si vous modifiez le projet,
relancez ce script et le site est à jour.
"""
import html
import io
import math
import os
import random
import re
import shutil
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(ICI)
RACINE = os.path.dirname(SITE)
PROJET = os.path.join(RACINE, "gestion-etudiants")
CAPTURES_SRC = os.path.join(RACINE, "captures-intellij")


# ---------------------------------------------------------------------------
# Coloration syntaxique (sans dépendance)
# ---------------------------------------------------------------------------
def esc(t):
    return html.escape(t, quote=False)


def span(cls, text):
    return '<span class="t-%s">%s</span>' % (cls, esc(text))


JAVA_KW = set("""abstract assert boolean break byte case catch char class const continue default do double
else enum extends final finally float for goto if implements import instanceof int interface long native new
package private protected public return short static strictfp super switch synchronized this throw throws
transient try void volatile while var record yield sealed permits true false null""".split())

TOK_JAVA = re.compile(r'''
 (?P<tb>"""[\s\S]*?""")
|(?P<com>//[^\n]*|/\*[\s\S]*?\*/)
|(?P<str>"(?:\\.|[^"\\\n])*")
|(?P<chr>'(?:\\.|[^'\\\n])')
|(?P<ann>@[A-Za-z_]\w*)
|(?P<num>\b\d+(?:\.\d+)?[LlFfDd]?\b)
|(?P<id>[A-Za-z_]\w*)
|(?P<other>[\s\S])
''', re.X)


def hl_java(src):
    out = []
    for m in TOK_JAVA.finditer(src):
        k, t = m.lastgroup, m.group()
        if k in ("tb", "str", "chr"):
            out.append(span("str", t))
        elif k == "com":
            out.append(span("com", t))
        elif k == "ann":
            out.append(span("ann", t))
        elif k == "num":
            out.append(span("num", t))
        elif k == "id":
            if t in JAVA_KW:
                out.append(span("kw", t))
            elif t.isupper() and len(t) > 1:
                out.append(span("num", t))
            elif t[0].isupper():
                out.append(span("ty", t))
            else:
                out.append(esc(t))
        else:
            out.append(esc(t))
    return "".join(out)


def hl_props(src):
    lines = []
    for line in src.split("\n"):
        s = line.lstrip()
        if s.startswith("#") or s.startswith("!"):
            lines.append(span("com", line))
        elif "=" in line:
            k, v = line.split("=", 1)
            lines.append(span("key", k) + esc("=") + span("str", v))
        else:
            lines.append(esc(line))
    return "\n".join(lines)


TOK_JSON = re.compile(r'(?P<str>"(?:\\.|[^"\\])*")(?P<colon>\s*:)?|(?P<num>-?\b\d+(?:\.\d+)?\b)|(?P<kw>\b(?:true|false|null)\b)|(?P<other>[\s\S])')


def hl_json(src):
    out = []
    for m in TOK_JSON.finditer(src):
        if m.group("str") is not None:
            out.append(span("key" if m.group("colon") else "str", m.group("str")))
            if m.group("colon"):
                out.append(esc(m.group("colon")))
        elif m.group("num"):
            out.append(span("num", m.group("num")))
        elif m.group("kw"):
            out.append(span("kw", m.group("kw")))
        else:
            out.append(esc(m.group("other")))
    return "".join(out)


TOK_XML = re.compile(r'(?P<com><!--[\s\S]*?-->)|(?P<tag></?[\w:.-]+)|(?P<str>"[^"]*")|(?P<end>/?>)|(?P<other>[\s\S])')


def hl_xml(src):
    out = []
    for m in TOK_XML.finditer(src):
        k, t = m.lastgroup, m.group()
        if k == "com":
            out.append(span("com", t))
        elif k in ("tag", "end"):
            out.append(span("kw", t))
        elif k == "str":
            out.append(span("str", t))
        else:
            out.append(esc(t))
    return "".join(out)


def hl_inline_strings(t):
    out, pos = [], 0
    for m in re.finditer(r"'[^']*'|\"[^\"]*\"", t):
        out.append(esc(t[pos:m.start()]))
        out.append(span("str", m.group()))
        pos = m.end()
    out.append(esc(t[pos:]))
    return "".join(out)


def hl_shell(src):
    lines = []
    for line in src.split("\n"):
        if line.lstrip().startswith("#"):
            lines.append(span("com", line))
            continue
        m = re.match(r"^(\s*)(\S+)(.*)$", line)
        if m and not line.startswith("  "):
            lines.append(esc(m.group(1)) + span("kw", m.group(2)) + hl_inline_strings(m.group(3)))
        else:
            lines.append(hl_inline_strings(line))
    return "\n".join(lines)


def hl_http(src):
    lines = []
    for line in src.split("\n"):
        if line.startswith("#"):
            lines.append(span("com", line))
        elif re.match(r"^(GET|POST|PUT|PATCH|DELETE)\s", line):
            meth, rest = line.split(" ", 1)
            lines.append(span("kw", meth) + " " + span("str", rest))
        elif re.match(r"^[\w-]+:\s", line):
            k, v = line.split(":", 1)
            lines.append(span("key", k) + ":" + esc(v))
        elif line.strip().startswith(("{", "[")):
            lines.append(hl_json(line))
        else:
            lines.append(esc(line))
    return "\n".join(lines)


SQL_KW = set("""create table primary key not null bigint generated by default as identity integer varchar select from
where like upper escape insert into values alter if exists drop constraint add unique""".split())


def hl_sql(src):
    def rep(m):
        w = m.group()
        return span("kw", w) if w.lower() in SQL_KW else esc(w)
    out, pos = [], 0
    for m in re.finditer(r"'[^']*'|[A-Za-z_]\w*", src):
        out.append(esc(src[pos:m.start()]))
        out.append(span("str", m.group()) if m.group().startswith("'") else rep(m))
        pos = m.end()
    out.append(esc(src[pos:]))
    return "".join(out)


def hl_log(src):
    out = []
    for line in src.split("\n"):
        e = esc(line)
        e = re.sub(r"\b(INFO|WARN|ERROR)\b", lambda m: '<span class="t-%s">%s</span>' % (
            "str" if m.group(1) == "INFO" else "num", m.group(1)), e)
        out.append(e)
    return "\n".join(out)


HIGHLIGHT = {"java": hl_java, "properties": hl_props, "json": hl_json, "xml": hl_xml, "shell": hl_shell,
             "powershell": hl_shell, "http": hl_http, "sql": hl_sql, "log": hl_log, "text": esc}
LANG_LABEL = {"java": "Java", "properties": "Properties", "json": "JSON", "xml": "XML", "shell": "Terminal",
              "powershell": "PowerShell", "http": "HTTP", "sql": "SQL", "log": "Console", "text": "Texte"}


def code_block(code, lang, title):
    code = code.rstrip("\n")
    body = HIGHLIGHT.get(lang, esc)(code)
    return ('<figure class="code"><figcaption class="code-head"><span class="code-file">%s</span>'
            '<span class="code-lang">%s</span><button class="copy" type="button" aria-label="Copier ce code">'
            '<svg class="ico" aria-hidden="true"><use href="#i-copy"/></svg><span>Copier</span></button>'
            '</figcaption><pre><code class="lang-%s">%s</code></pre></figure>'
            % (esc(title), LANG_LABEL.get(lang, lang), lang, body))


# ---------------------------------------------------------------------------
# Schémas « à main levée » (style Excalidraw), en SVG statique
# ---------------------------------------------------------------------------
class Rough:
    def __init__(self, seed, prefix):
        self.r = random.Random(seed)
        self.prefix = prefix
        self.n = 0

    def j(self, a=1.4):
        return self.r.uniform(-a, a)

    def line(self, x1, y1, x2, y2, cls="rk", w=1.7):
        d = []
        for _ in range(2):
            mx = (x1 + x2) / 2 + self.j(1.8)
            my = (y1 + y2) / 2 + self.j(1.8)
            d.append("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (x1 + self.j(), y1 + self.j(), mx, my, x2 + self.j(), y2 + self.j()))
        return '<path class="%s" d="%s" stroke-width="%s" fill="none" stroke-linecap="round"/>' % (cls, " ".join(d), w)

    def rect(self, x, y, w, h, color=None):
        parts = []
        if color:
            self.n += 1
            cid = "%s-c%d" % (self.prefix, self.n)
            parts.append('<clipPath id="%s"><rect x="%s" y="%s" width="%s" height="%s" rx="7"/></clipPath>' % (cid, x, y, w, h))
            parts.append('<rect x="%s" y="%s" width="%s" height="%s" rx="7" class="fill-%s"/>' % (x, y, w, h, color))
            hach, t = [], -h
            while t < w:
                hach.append("M%.1f,%.1f L%.1f,%.1f" % (x + t, y + h, x + t + h, y))
                t += 8
            parts.append('<path d="%s" class="hatch-%s" clip-path="url(#%s)" stroke-width="1.1" fill="none"/>' % (" ".join(hach), color, cid))
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        for i in range(4):
            (ax, ay), (bx, by) = pts[i], pts[(i + 1) % 4]
            parts.append(self.line(ax, ay, bx, by))
        return "".join(parts)

    def arrow(self, x1, y1, x2, y2, cls="rk", w=1.7):
        s = self.line(x1, y1, x2, y2, cls, w)
        ang = math.atan2(y2 - y1, x2 - x1)
        for da in (0.48, -0.48):
            s += self.line(x2, y2, x2 - 12 * math.cos(ang + da), y2 - 12 * math.sin(ang + da), cls, w)
        return s

    @staticmethod
    def text(x, y, t, cls="sv-hand", size=24, anchor="middle", weight=None):
        wt = ' font-weight="%s"' % weight if weight else ""
        return '<text x="%s" y="%s" class="%s" font-size="%s" text-anchor="%s"%s>%s</text>' % (x, y, cls, size, anchor, wt, esc(t))


def svg(viewbox, body, label):
    return ('<figure class="diagram"><svg viewBox="%s" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">%s</svg></figure>'
            % (viewbox, esc(label), body))


def diagram_arch(prefix):
    r = Rough(7, prefix)
    b = []
    boites = [("Client", "Postman, navigateur", "gray"), ("Contrôleur", "@RestController", "blue"),
              ("Service", "@Service", "green"), ("Repository", "JpaRepository", "violet"), ("Base H2", "jdbc:h2:mem", "orange")]
    roles = ["envoie la requête", "reçoit, valide, répond", "applique les règles", "lit et écrit", "stocke les tables"]
    aller = ["JSON", "DTO", "Entité", "SQL"]
    for i, (titre, sous, c) in enumerate(boites):
        x = 20 + i * 200
        b.append(r.rect(x, 62, 160, 96, c))
        b.append(r.text(x + 80, 104, titre, "sv-hand", 30, weight=700))
        b.append(r.text(x + 80, 134, sous, "sv-mono", 13))
        b.append(r.text(x + 80, 192, roles[i], "sv-ui", 14))
        if i < 4:
            b.append(r.arrow(x + 166, 92, x + 194, 92))
            b.append(r.arrow(x + 194, 132, x + 166, 132, "rk-green"))
            b.append(r.text(x + 180, 50, aller[i], "sv-hand sv-blue", 21))
    b.append(r.text(990, 236, "la réponse fait le chemin inverse, en vert", "sv-hand sv-green", 21, "end"))
    return svg("0 0 1000 250", "".join(b), "Architecture en couches : client, contrôleur, service, repository, base H2")


def diagram_flux(prefix):
    r = Rough(11, prefix)
    b = []
    boites = [
        ("Requête HTTP", "POST /api/etudiants + corps JSON", "gray"),
        ("Thread du pool Tomcat", "NioEndpoint · ThreadPoolExecutor", "gray"),
        ("Coyote lit le HTTP/1.1", "Http11Processor · CoyoteAdapter", "gray"),
        ("Valves de Tomcat", "Engine → Host → Context → Wrapper", "gray"),
        ("Filtres Spring", "CharacterEncoding · ServerHttpObservation · FormContent", "yellow"),
        ("DispatcherServlet", "doDispatch() : trouve le bon contrôleur", "blue"),
        ("EtudiantController.creer()", "@Valid : JSON → EtudiantRequestDTO", "green"),
        ("EtudiantService.creer()", "proxy @Transactional · email unique", "green"),
        ("EtudiantRepository.save()", "implémentation générée par Spring Data", "violet"),
        ("Hibernate → JDBC → H2", "insert into etudiants … · pool HikariCP", "orange"),
    ]
    pas = 84
    for i, (titre, sous, c) in enumerate(boites):
        y = 30 + i * pas
        b.append(r.rect(40, y, 470, 60, c))
        b.append(r.text(60, y + 27, titre, "sv-hand", 25, "start", 700))
        b.append(r.text(60, y + 48, sous, "sv-mono", 12.5, "start"))
        if i < len(boites) - 1:
            b.append(r.arrow(275, y + 62, 275, y + pas - 2))

    def accolade(i0, i1, lignes, cls):
        y0, y1 = 30 + i0 * pas, 30 + i1 * pas + 60
        out = [r.line(530, y0, 548, y0, cls), r.line(548, y0, 548, y1, cls), r.line(530, y1, 548, y1, cls),
               r.line(548, (y0 + y1) / 2, 562, (y0 + y1) / 2, cls)]
        ym = (y0 + y1) / 2 - (len(lignes) - 1) * 13
        for k, t in enumerate(lignes):
            out.append(r.text(572, ym + 8 + k * 27, t, "sv-hand " + cls.replace("rk-", "sv-"), 24, "start"))
        return "".join(out)

    b.append(accolade(1, 5, ["Observé dans notre", "pile d'appels réelle", "(erreur 404, étape 4)"], "rk-blue"))
    b.append(accolade(6, 8, ["Notre code", "(étapes 6 à 13)"], "rk-green"))
    b.append(accolade(9, 9, ["JPA + base"], "rk-orange"))
    b.append(r.text(40, 898, "Retour : ResponseDTO → JSON (Jackson) → 201 Created, par le même chemin.", "sv-hand sv-green", 23, "start"))
    return svg("0 0 900 920", "".join(b), "Trajet complet d'une requête dans Tomcat, Spring et notre code")


def diagram_dto(prefix):
    r = Rough(5, prefix)
    b = []
    cols = [(20, "EtudiantRequestDTO", ["nom, prenom,", "email, age"], "blue", "ce que le client envoie", "sv-blue"),
            (370, "Etudiant  @Entity", ["id, nom, prenom,", "email, age"], "violet", "reste dans le serveur", "sv-violet"),
            (720, "EtudiantResponseDTO", ["id, nomComplet,", "email, age"], "green", "ce que le client reçoit", "sv-green")]
    for x, titre, champs, c, legende, lc in cols:
        b.append(r.rect(x, 70, 260, 116, c))
        b.append(r.text(x + 130, 104, titre, "sv-hand", 27, weight=700))
        for k, ch in enumerate(champs):
            b.append(r.text(x + 130, 132 + k * 21, ch, "sv-mono", 14))
        b.append(r.text(x + 130, 52, legende, "sv-hand " + lc, 23))
    b.append(r.text(500, 178, "demain : mot de passe, notes…", "sv-hand sv-orange", 19))
    b.append(r.arrow(286, 128, 364, 128))
    b.append(r.text(325, 116, "toEntity()", "sv-mono", 13))
    b.append(r.arrow(636, 128, 714, 128))
    b.append(r.text(675, 116, "toDto()", "sv-mono", 13))
    return svg("0 0 1000 210", "".join(b), "Le DTO d'entrée devient une entité, l'entité devient un DTO de sortie")


DIAGRAMS = {"arch": diagram_arch, "flux": diagram_flux, "dto": diagram_dto}


# ---------------------------------------------------------------------------
# Assemblage
# ---------------------------------------------------------------------------
ATTR = re.compile(r'(\w+)="([^"]*)"')


def attrs(s):
    return dict(ATTR.findall(s))


def build(template):
    compteur = {"d": 0}

    def code_repl(m):
        a = attrs(m.group(1))
        chemin = os.path.join(PROJET, *a["path"].split("/"))
        code = io.open(chemin, encoding="utf-8").read()
        return code_block(code, a.get("lang", "java"), a.get("title", a["path"]))

    def snip_repl(m):
        a = attrs(m.group(1))
        code = m.group(2)
        if code.startswith("\n"):
            code = code[1:]
        return code_block(code, a.get("lang", "text"), a.get("title", ""))

    def diag_repl(m):
        compteur["d"] += 1
        return DIAGRAMS[attrs(m.group(1))["name"]]("d%d" % compteur["d"])

    def img_repl(m):
        a = attrs(m.group(1))
        return ('<figure class="shot"><img src="%s" alt="%s" loading="lazy"><figcaption>%s</figcaption></figure>'
                % (a["src"], esc(a.get("alt", "")), esc(a.get("caption", ""))))

    out = re.sub(r"<!--SNIP(.*?)-->([\s\S]*?)<!--/SNIP-->", snip_repl, template)
    out = re.sub(r"<!--CODE(.*?)-->", code_repl, out)
    out = re.sub(r"<!--DIAGRAM(.*?)-->", diag_repl, out)
    out = re.sub(r"<!--IMG(.*?)-->", img_repl, out)

    # Liste des étapes (accueil) et barre latérale, tirées des sections
    etapes = re.findall(r'<section class="step" data-step="(\d+)" data-title="([^"]+)" data-min="([^"]+)"', out)
    cartes, laterale = [], []
    for n, titre, duree in etapes:
        d = (duree + " min") if duree.isdigit() else duree
        cartes.append('<a class="mod" href="#etape-%s" data-n="%s"><span class="num">%s</span>'
                      '<span class="mod-t">%s</span><span class="mod-d">%s</span></a>' % (n, n, n, titre, d))
        laterale.append('<a class="side-item" href="#etape-%s" data-n="%s"><span class="num">%s</span>'
                        '<span class="side-t">%s</span></a>' % (n, n, n, titre))
    out = out.replace("<!--STEPLIST-->", '<div class="mods">%s</div>' % "".join(cartes))
    out = out.replace("<!--SIDEBAR-->", "".join(laterale))
    out = out.replace("<!--NB_ETAPES-->", str(len(etapes)))
    return out


def main():
    template = io.open(os.path.join(ICI, "guide.html"), encoding="utf-8").read()
    page = build(template)

    # captures : la version annotée (cadres, numéros) si elle existe, sinon l'originale
    dst = os.path.join(SITE, "captures")
    os.makedirs(dst, exist_ok=True)
    annotees = os.path.join(CAPTURES_SRC, "annotees")
    for f in os.listdir(CAPTURES_SRC):
        if f.lower().endswith(".jpg"):
            source = os.path.join(annotees, f)
            if not os.path.isfile(source):
                source = os.path.join(CAPTURES_SRC, f)
            shutil.copy2(source, os.path.join(dst, f))

    fin_tete = page.index("</style>") + len("</style>")
    complet = ('<!doctype html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n'
               '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
               + page[:fin_tete] + '\n</head>\n<body>\n' + page[fin_tete:] + '\n</body>\n</html>\n')
    io.open(os.path.join(SITE, "index.html"), "w", encoding="utf-8", newline="\n").write(complet)
    print("index.html écrit (%d Ko)" % (len(complet.encode("utf-8")) // 1024))

    if "--artifact" in sys.argv:
        cible = sys.argv[sys.argv.index("--artifact") + 1]
        io.open(cible, "w", encoding="utf-8", newline="\n").write(page)
        print("version publication écrite :", cible)


if __name__ == "__main__":
    main()
