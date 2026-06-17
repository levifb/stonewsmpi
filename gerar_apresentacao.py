# -*- coding: utf-8 -*-
"""Gera o PowerPoint da apresentacao para a Stone (tema escuro + verde Stone)."""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

# ---- paleta ----
BG     = RGBColor(0x0B, 0x0B, 0x0D)   # quase preto
PANEL  = RGBColor(0x15, 0x17, 0x1A)   # painel
GREEN  = RGBColor(0x1F, 0xD1, 0x6E)   # verde Stone
GREEN2 = RGBColor(0x12, 0x8A, 0x4B)
WHITE  = RGBColor(0xF4, 0xF5, 0xF6)
GRAY   = RGBColor(0xA6, 0xAD, 0xB5)
DARKTX = RGBColor(0x0B, 0x0B, 0x0D)

FONT = "Segoe UI"
EMUW, EMUH = Inches(13.333), Inches(7.5)

prs = Presentation()
prs.slide_width = EMUW
prs.slide_height = EMUH
BLANK = prs.slide_layouts[6]


def slide(bg=BG):
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(1, 0, 0, EMUW, EMUH)
    r.fill.solid(); r.fill.fore_color.rgb = bg
    r.line.fill.background()
    r.shadow.inherit = False
    return s


def box(s, l, t, w, h, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = 0
    return tf


def para(tf, text, size, color=WHITE, bold=False, first=False, align=PP_ALIGN.LEFT,
         space_after=8, bullet=False, italic=False, font=FONT):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_after = Pt(space_after)
    p.space_before = Pt(0)
    if bullet:
        text = "•  " + text
    r = p.add_run(); r.text = text
    f = r.font
    f.size = Pt(size); f.bold = bold; f.italic = italic; f.name = font
    f.color.rgb = color
    return p


def accent(s, l=Inches(0.7), t=Inches(1.55), w=Inches(1.15), h=Inches(0.09)):
    bar = s.shapes.add_shape(1, l, t, w, h)
    bar.fill.solid(); bar.fill.fore_color.rgb = GREEN
    bar.line.fill.background(); bar.shadow.inherit = False
    return bar


def panel(s, l, t, w, h, color=PANEL):
    p = s.shapes.add_shape(5, l, t, w, h)  # rounded rect
    p.fill.solid(); p.fill.fore_color.rgb = color
    p.line.color.rgb = RGBColor(0x2A, 0x2E, 0x33); p.line.width = Pt(0.75)
    p.shadow.inherit = False
    return p


def header(s, kicker, title):
    para(box(s, Inches(0.7), Inches(0.55), Inches(12), Inches(0.4)),
         kicker.upper(), 13, GREEN, bold=True, first=True)
    para(box(s, Inches(0.7), Inches(0.85), Inches(12), Inches(0.9)),
         title, 30, WHITE, bold=True, first=True)
    accent(s)


def tag(s, l, t, w, h, num):
    c = s.shapes.add_shape(9, l, t, w, h)  # oval
    c.fill.solid(); c.fill.fore_color.rgb = GREEN
    c.line.fill.background(); c.shadow.inherit = False
    tf = c.text_frame; tf.word_wrap = False
    para(tf, num, 18, DARKTX, bold=True, first=True, align=PP_ALIGN.CENTER)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    return c


# ============================================================ 1. CAPA
s = slide()
panel(s, Inches(0.7), Inches(2.0), Inches(0.14), Inches(3.5), GREEN)
para(box(s, Inches(1.1), Inches(2.05), Inches(11.4), Inches(0.5)),
     "STONE  •  16 JUN 2026", 14, GREEN, bold=True, first=True)
tf = box(s, Inches(1.1), Inches(2.5), Inches(11.4), Inches(2.6))
para(tf, "Mapeamento de Grupos Econômicos", 46, WHITE, bold=True, first=True, space_after=2)
para(tf, "via Grafo Societário", 46, WHITE, bold=True, space_after=18)
para(tf, "Detecção de comunidades sobre os dados públicos de CNPJ "
         "da Receita Federal", 20, GRAY)
para(box(s, Inches(1.1), Inches(6.2), Inches(11), Inches(0.6)),
     "5,7M empresas   ·   7,6M pessoas   ·   9,2M vínculos societários",
     16, GREEN, bold=True, first=True)

# ============================================================ 2. PROBLEMA
s = slide(); header(s, "O problema", "Quais empresas pertencem ao mesmo grupo?")
tf = box(s, Inches(0.7), Inches(1.95), Inches(7.0), Inches(4.8))
para(tf, "A única pista pública é quem são os sócios. Mas montar grupos "
         "econômicos a partir disso tem duas armadilhas:", 19, WHITE, first=True,
     space_after=18)
para(tf, "Nem toda relação vale o mesmo", 20, GREEN, bold=True, space_after=4)
para(tf, "Um fundador amarra a empresa ao grupo; uma contadora ou um "
         "procurador, não. Tratar todos igual gera grupos errados.", 17, GRAY,
     space_after=16)
para(tf, "Pontes falsas (ruído)", 20, GREEN, bold=True, space_after=4)
para(tf, "Despachantes e laranjas aparecem em centenas de empresas sem "
         "relação entre si — e fundiriam tudo num bloco só.", 17, GRAY)

panel(s, Inches(8.2), Inches(2.1), Inches(4.45), Inches(3.9))
tf = box(s, Inches(8.55), Inches(2.45), Inches(3.8), Inches(3.3), MSO_ANCHOR.MIDDLE)
para(tf, "OBJETIVO", 14, GREEN, bold=True, first=True, space_after=10)
para(tf, "Agrupar automaticamente as empresas em", 18, WHITE, space_after=10)
para(tf, "grupos econômicos", 26, GREEN, bold=True, space_after=10)
para(tf, "usando só a rede de sócios — separando vínculo real de ruído.",
     18, WHITE)

# ============================================================ 3. A SACADA
s = slide(); header(s, "A ideia central", "O peso não mede importância")
tf = box(s, Inches(0.7), Inches(2.0), Inches(11.9), Inches(1.4))
para(tf, "A pergunta certa não é “quão importante é a pessoa”, e sim:",
     20, GRAY, first=True, space_after=10)
para(tf, "“O quanto compartilhar esta pessoa indica que as duas empresas "
         "são do mesmo grupo?”", 26, WHITE, bold=True)

panel(s, Inches(0.7), Inches(3.7), Inches(5.8), Inches(2.7))
tf = box(s, Inches(1.05), Inches(4.0), Inches(5.1), Inches(2.1), MSO_ANCHOR.MIDDLE)
para(tf, "SÓCIO compartilhado", 20, GREEN, bold=True, first=True, space_after=8)
para(tf, "Quase garante grupo comum.", 18, WHITE, space_after=14)
para(tf, "Peso ALTO", 22, GREEN, bold=True)

panel(s, Inches(6.85), Inches(3.7), Inches(5.8), Inches(2.7))
tf = box(s, Inches(7.2), Inches(4.0), Inches(5.1), Inches(2.1), MSO_ANCHOR.MIDDLE)
para(tf, "PROCURADOR compartilhado", 20, GRAY, bold=True, first=True, space_after=8)
para(tf, "Não indica quase nada.", 18, WHITE, space_after=14)
para(tf, "Peso ~ ZERO", 22, GRAY, bold=True)

para(box(s, Inches(0.7), Inches(6.65), Inches(11.9), Inches(0.6)),
     "Por isso a escala é não-linear: a diferença é de 10×–50×, não “5 contra 2”.",
     17, GREEN, bold=True, first=True)

# ============================================================ 4. PASSO 1
s = slide(); header(s, "Passo 1", "Grafo bipartido  pessoa ↔ empresa")
tag(s, Inches(11.7), Inches(0.6), Inches(0.9), Inches(0.9), "1")
tf = box(s, Inches(0.7), Inches(2.0), Inches(6.6), Inches(4.6))
para(tf, "A partir do arquivo de Sócios da RFB, montamos um grafo com dois "
         "tipos de nó:", 19, WHITE, first=True, space_after=16)
para(tf, "Empresa  —  pelo CNPJ básico (8 dígitos)", 18, bullet=True,
     space_after=10, color=GREEN)
para(tf, "Pessoa  —  identidade estável = CPF mascarado + nome", 18,
     bullet=True, space_after=16, color=GREEN)
para(tf, "Cada aresta é um vínculo societário, e já carrega o peso do papel "
         "da pessoa naquela empresa.", 17, GRAY)

panel(s, Inches(7.7), Inches(2.0), Inches(4.95), Inches(4.4))
tf = box(s, Inches(8.0), Inches(2.3), Inches(4.4), Inches(3.9), MSO_ANCHOR.MIDDLE)
para(tf, "ESCALA DOS DADOS", 13, GREEN, bold=True, first=True, space_after=14)
for n, lbl in [("5,7M", "empresas"), ("7,6M", "pessoas"),
               ("9,2M", "vínculos pessoa–empresa")]:
    para(tf, n, 34, WHITE, bold=True, space_after=0)
    para(tf, lbl, 16, GRAY, space_after=14)

# ============================================================ 5. PASSO 2 (pesos)
s = slide(); header(s, "Passo 2", "Tabela de pesos por papel  (não-linear)")
tag(s, Inches(11.7), Inches(0.6), Inches(0.9), Inches(0.9), "2")
para(box(s, Inches(0.7), Inches(1.95), Inches(11.9), Inches(0.6)),
     "Cada qualificação de sócio (tabela da RFB) vira um peso que aproxima a "
     "força do vínculo de controle:", 18, GRAY, first=True)

rows = [
    ("1.00", "Propriedade real", "sócio, titular, fundador, beneficiário final, sócio-adm."),
    ("0.60", "Direção / controle", "presidente, diretor, administrador, conselheiro"),
    ("0.40", "Sócio fraco / gestão", "comanditário, sem capital, de indústria, tesoureiro"),
    ("0.20", "Nomeação legal", "liquidante, interventor, inventariante, adm. judicial"),
    ("0.05", "Ruído", "procurador, tabelião, pai/mãe, cônsul, síndico…"),
]
top = Inches(2.7); rh = Inches(0.82); left = Inches(0.7); wtot = Inches(11.95)
for i, (w, cat, ex) in enumerate(rows):
    y = Emu(int(top) + i * int(rh))
    pn = panel(s, left, y, wtot, Inches(0.72))
    # peso badge
    bw = Inches(1.5)
    bdg = s.shapes.add_shape(5, left + Inches(0.12), y + Inches(0.11), bw, Inches(0.5))
    bdg.fill.solid()
    bdg.fill.fore_color.rgb = GREEN if i == 0 else (RGBColor(0x2A,0x2E,0x33) if i == 4 else GREEN2)
    bdg.line.fill.background(); bdg.shadow.inherit = False
    tfb = bdg.text_frame; tfb.vertical_anchor = MSO_ANCHOR.MIDDLE
    para(tfb, w, 20, DARKTX if i == 0 else WHITE, bold=True, first=True, align=PP_ALIGN.CENTER)
    tf = box(s, left + Inches(1.8), y, Inches(3.3), Inches(0.72), MSO_ANCHOR.MIDDLE)
    para(tf, cat, 18, WHITE, bold=True, first=True)
    tf = box(s, left + Inches(5.0), y, Inches(6.8), Inches(0.72), MSO_ANCHOR.MIDDLE)
    para(tf, ex, 15, GRAY, first=True)

# ============================================================ 6. PASSO 3 (formula)
s = slide(); header(s, "Passo 3", "Projeção  empresa ↔ empresa")
tag(s, Inches(11.7), Inches(0.6), Inches(0.9), Inches(0.9), "3")
para(box(s, Inches(0.7), Inches(1.95), Inches(11.9), Inches(0.5)),
     "Eliminamos a pessoa: duas empresas se ligam se compartilham alguém. "
     "O peso da ligação é:", 18, GRAY, first=True)

panel(s, Inches(0.7), Inches(2.7), Inches(11.95), Inches(1.5), RGBColor(0x10,0x2A,0x1C))
tf = box(s, Inches(0.9), Inches(2.7), Inches(11.5), Inches(1.5), MSO_ANCHOR.MIDDLE)
para(tf, "peso(A, B)  =  Σ  w_papel(p,A) · w_papel(p,B) · especificidade(p)",
     26, WHITE, bold=True, first=True, align=PP_ALIGN.CENTER, font="Consolas")
para(tf, "somado sobre cada pessoa p em comum às empresas A e B", 15, GRAY,
     align=PP_ALIGN.CENTER)

panel(s, Inches(0.7), Inches(4.5), Inches(5.85), Inches(2.3))
tf = box(s, Inches(1.0), Inches(4.75), Inches(5.3), Inches(1.9), MSO_ANCHOR.MIDDLE)
para(tf, "w_papel  —  força do vínculo", 19, GREEN, bold=True, first=True, space_after=8)
para(tf, "Sócio pesa muito; procurador, quase nada (Passo 2).", 17, WHITE)

panel(s, Inches(6.8), Inches(4.5), Inches(5.85), Inches(2.3))
tf = box(s, Inches(7.1), Inches(4.75), Inches(5.3), Inches(1.9), MSO_ANCHOR.MIDDLE)
para(tf, "especificidade  =  1 / log₂(1 + grau)", 18, GREEN, bold=True, first=True, space_after=8)
para(tf, "Termo “IDF”: quanto mais empresas a pessoa tem, menos a "
         "ligação dela informa. Penaliza hubs.", 16, WHITE)

# ============================================================ 7. HUB / IDF + CAP
s = slide(); header(s, "Controle de ruído", "Hubs: penalizar e cortar")
tf = box(s, Inches(0.7), Inches(2.0), Inches(6.4), Inches(4.6))
para(tf, "Despachantes e laranjas criam pontes falsas. Dois mecanismos os "
         "neutralizam:", 19, WHITE, first=True, space_after=16)
para(tf, "IDF", 19, GREEN, bold=True, space_after=4)
para(tf, "Pessoa em muitas empresas → cada ligação dela vale menos.", 17, GRAY,
     space_after=14)
para(tf, "Cap de hub  (grau > 25)", 19, GREEN, bold=True, space_after=4)
para(tf, "Acima de 25 empresas, a pessoa nem gera ligações: é quase sempre "
         "profissional/laranja, não dono de um grupo.", 17, GRAY)

panel(s, Inches(7.4), Inches(2.0), Inches(5.25), Inches(4.5))
tf = box(s, Inches(7.7), Inches(2.35), Inches(4.7), Inches(3.9), MSO_ANCHOR.MIDDLE)
para(tf, "A CAUDA QUE PESA", 13, GREEN, bold=True, first=True, space_after=12)
para(tf, "988", 40, WHITE, bold=True, space_after=0)
para(tf, "pessoas (0,013%) com grau ≥ 25…", 16, GRAY, space_after=14)
para(tf, "65%", 40, GREEN, bold=True, space_after=0)
para(tf, "…concentram 65% de todo o custo de cálculo.", 16, GRAY, space_after=14)
para(tf, "A maior: 1 pessoa em 1.464 empresas.", 16, WHITE, bold=True)

# ============================================================ 8. VIABILIDADE
s = slide(); header(s, "Por que roda num laptop", "Esparsidade: iteramos por pessoa")
tf = box(s, Inches(0.7), Inches(2.0), Inches(6.3), Inches(4.6))
para(tf, "Comparar todos os pares de empresas seria inviável. O segredo: para "
         "cada pessoa, só ligamos as empresas dela.", 19, WHITE, first=True, space_after=16)
para(tf, "85,3% das pessoas estão em 1 empresa só → geram zero ligações.",
     17, bullet=True, space_after=10, color=GREEN)
para(tf, "Duas empresas só se comparam se têm alguém em comum.", 17,
     bullet=True, space_after=10, color=GREEN)
para(tf, "Pares de empresas sem relação nunca são tocados.", 17,
     bullet=True, color=GREEN)

panel(s, Inches(7.3), Inches(2.0), Inches(5.35), Inches(4.5))
tf = box(s, Inches(7.6), Inches(2.4), Inches(4.8), Inches(3.8), MSO_ANCHOR.MIDDLE)
para(tf, "ABORDAGEM INGÊNUA", 13, GRAY, bold=True, first=True, space_after=2)
para(tf, "16,3 trilhões", 32, GRAY, bold=True, space_after=4)
para(tf, "de pares (C de 5,7M, 2)", 15, GRAY, space_after=18)
para(tf, "O QUE FIZEMOS", 13, GREEN, bold=True, space_after=2)
para(tf, "2,8 milhões", 34, GREEN, bold=True, space_after=4)
para(tf, "de operações", 15, GRAY, space_after=16)
para(tf, "≈ 5,9 milhões de vezes mais barato", 18, WHITE, bold=True)

# ============================================================ 9. PASSO 4 (louvain)
s = slide(); header(s, "Passo 4", "Clusters por comunidade (Louvain)")
tag(s, Inches(11.7), Inches(0.6), Inches(0.9), Inches(0.9), "4")
tf = box(s, Inches(0.7), Inches(2.0), Inches(6.5), Inches(4.6))
para(tf, "Sobre o grafo de empresas ponderado:", 19, WHITE, first=True, space_after=16)
para(tf, "Corte de arestas fracas", 19, GREEN, bold=True, space_after=4)
para(tf, "Remove o ruído residual (peso < 0,10) antes de agrupar.", 17, GRAY,
     space_after=14)
para(tf, "Louvain  (detecção de comunidades)", 19, GREEN, bold=True, space_after=4)
para(tf, "Acha grupos densos por dentro, otimizando modularidade. NÃO é "
         "componente conexa — um laço fraco não funde dois grupos.", 17, GRAY)

panel(s, Inches(7.6), Inches(2.0), Inches(5.05), Inches(4.4))
tf = box(s, Inches(7.9), Inches(2.35), Inches(4.5), Inches(3.8), MSO_ANCHOR.MIDDLE)
para(tf, "POR QUE NÃO COMPONENTE CONEXA?", 12, GREEN, bold=True, first=True, space_after=12)
para(tf, "Uma única aresta fraca ligaria dois grupos distintos num só.",
     17, WHITE, space_after=12)
para(tf, "Louvain pondera a densidade interna e separa onde a ligação é "
         "fraca relativa ao resto.", 17, GRAY)

# ============================================================ 10. RESULTADOS
s = slide(); header(s, "Resultados", "O que saiu do pipeline")
cards = [
    ("625.971", "grupos econômicos\n(clusters)"),
    ("1,9M", "empresas com vínculo\nde sócio em comum"),
    ("2,15M", "ligações empresa–empresa\n(após corte de ruído)"),
    ("907", "hubs cortados\n(de 7,6M pessoas)"),
]
cw = Inches(2.92); gap = Inches(0.14); left = Inches(0.7); top = Inches(2.1)
for i, (n, lbl) in enumerate(cards):
    x = Emu(int(left) + i * (int(cw) + int(gap)))
    panel(s, x, top, cw, Inches(2.1))
    tf = box(s, x, top, cw, Inches(2.1), MSO_ANCHOR.MIDDLE)
    para(tf, n, 38, GREEN, bold=True, first=True, align=PP_ALIGN.CENTER, space_after=8)
    for j, line in enumerate(lbl.split("\n")):
        para(tf, line, 15, GRAY, align=PP_ALIGN.CENTER, space_after=0)

panel(s, Inches(0.7), Inches(4.55), Inches(11.95), Inches(2.0))
tf = box(s, Inches(1.0), Inches(4.8), Inches(11.4), Inches(1.6), MSO_ANCHOR.MIDDLE)
para(tf, "Leitura honesta", 16, GREEN, bold=True, first=True, space_after=8)
para(tf, "Das 5,7M empresas, ~3,8M ficaram isoladas (sócio único) — esperado. "
         "O maior cluster (21 mil empresas) não é erro de identidade: é "
         "encadeamento real de participações que o Louvain ainda pode refinar "
         "com o parâmetro de resolução.", 17, WHITE)

# ============================================================ 11. CALIBRACAO
s = slide(); header(s, "Calibração", "Quatro botões de ajuste")
knobs = [
    ("Resolução do Louvain", "Quebra ou funde comunidades. Use para refinar blobs grandes.", "1"),
    ("Corte de peso mínimo", "Dureza do filtro de ruído nas ligações empresa–empresa.", "2"),
    ("Cap de hub", "Tolerância a pessoas em muitas empresas (grau máximo).", "3"),
    ("Tabela w_papel", "A régua de força por tipo de vínculo societário.", "4"),
]
top = Inches(2.05); rh = Inches(1.12)
for i, (t, d, num) in enumerate(knobs):
    y = Emu(int(top) + i * int(rh))
    panel(s, Inches(0.7), y, Inches(11.95), Inches(1.0))
    tag(s, Inches(0.95), y + Inches(0.22), Inches(0.56), Inches(0.56), num)
    tf = box(s, Inches(1.85), y, Inches(10.5), Inches(1.0), MSO_ANCHOR.MIDDLE)
    para(tf, t, 19, WHITE, bold=True, first=True, space_after=3)
    para(tf, d, 16, GRAY)

# ============================================================ 12. PROXIMOS PASSOS
s = slide(); header(s, "Próximos passos", "Validar e aplicar")
tf = box(s, Inches(0.7), Inches(2.1), Inches(11.9), Inches(4.6))
para(tf, "Validar com grupos conhecidos", 21, GREEN, bold=True, first=True, space_after=4)
para(tf, "Conferir se conglomerados reais caem no mesmo cluster e calibrar os "
         "4 botões a partir disso.", 18, GRAY, space_after=16)
para(tf, "Refinar o maior cluster", 21, GREEN, bold=True, space_after=4)
para(tf, "Subir a resolução do Louvain para separar sub-grupos dentro do "
         "bloco de 21 mil empresas.", 18, GRAY, space_after=16)
para(tf, "Enriquecer o sinal", 21, GREEN, bold=True, space_after=4)
para(tf, "Cruzar com endereço, capital social e natureza jurídica para "
         "confirmar (ou contestar) cada grupo.", 18, GRAY, space_after=16)
para(tf, "Aplicar na Stone", 21, GREEN, bold=True, space_after=4)
para(tf, "Risco de crédito por grupo, prevenção a fraude e visão de "
         "exposição consolidada por grupo econômico.", 18, GRAY)

# ============================================================ 13. FECHO
s = slide()
panel(s, Inches(0.7), Inches(2.6), Inches(0.14), Inches(2.3), GREEN)
tf = box(s, Inches(1.1), Inches(2.7), Inches(11.2), Inches(2.2))
para(tf, "Da rede de sócios aos grupos econômicos.", 36, WHITE, bold=True,
     first=True, space_after=14)
para(tf, "Pesos por papel  +  penalização de hubs  +  Louvain  →  "
         "626 mil grupos, num laptop.", 20, GREEN, bold=True)
para(box(s, Inches(1.1), Inches(6.4), Inches(11), Inches(0.5)),
     "Obrigado.  ·  Stone  ·  16 jun 2026", 15, GRAY, first=True)

prs.save("Stone_Grupos_Economicos.pptx")
print("OK -> Stone_Grupos_Economicos.pptx  (" + str(len(prs.slides.__iter__.__self__._sldIdLst)) + " slides)")
