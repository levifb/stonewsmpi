# -*- coding: utf-8 -*-
"""Gera o deck de apresentação para a Stone (tema escuro + verde Stone)."""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

BG     = RGBColor(0x0B, 0x0B, 0x0D)
PANEL  = RGBColor(0x15, 0x17, 0x1A)
PANEL2 = RGBColor(0x10, 0x2A, 0x1C)
GREEN  = RGBColor(0x1F, 0xD1, 0x6E)
GREEN2 = RGBColor(0x12, 0x8A, 0x4B)
WHITE  = RGBColor(0xF4, 0xF5, 0xF6)
GRAY   = RGBColor(0xA6, 0xAD, 0xB5)
DARK   = RGBColor(0x0B, 0x0B, 0x0D)
RED    = RGBColor(0xE0, 0x73, 0x4D)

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
    r.line.fill.background(); r.shadow.inherit = False
    return s


def box(s, l, t, w, h, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = 0
    return tf


def para(tf, text, size, color=WHITE, bold=False, first=False, align=PP_ALIGN.LEFT,
         space_after=8, bullet=False, italic=False, font=FONT):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align; p.space_after = Pt(space_after); p.space_before = Pt(0)
    if bullet:
        text = "•  " + text
    r = p.add_run(); r.text = text
    f = r.font; f.size = Pt(size); f.bold = bold; f.italic = italic; f.name = font
    f.color.rgb = color
    return p


def accent(s, l=Inches(0.7), t=Inches(1.5), w=Inches(1.15), h=Inches(0.09)):
    bar = s.shapes.add_shape(1, l, t, w, h)
    bar.fill.solid(); bar.fill.fore_color.rgb = GREEN
    bar.line.fill.background(); bar.shadow.inherit = False


def panel(s, l, t, w, h, color=PANEL, line=RGBColor(0x2A, 0x2E, 0x33)):
    p = s.shapes.add_shape(5, l, t, w, h)
    p.fill.solid(); p.fill.fore_color.rgb = color
    p.line.color.rgb = line; p.line.width = Pt(0.75); p.shadow.inherit = False
    return p


def header(s, kicker, title):
    para(box(s, Inches(0.7), Inches(0.5), Inches(12), Inches(0.4)),
         kicker.upper(), 13, GREEN, bold=True, first=True)
    para(box(s, Inches(0.7), Inches(0.8), Inches(12), Inches(0.9)),
         title, 29, WHITE, bold=True, first=True)
    accent(s)


def tag(s, l, t, num, d=Inches(0.8)):
    c = s.shapes.add_shape(9, l, t, d, d)
    c.fill.solid(); c.fill.fore_color.rgb = GREEN
    c.line.fill.background(); c.shadow.inherit = False
    tf = c.text_frame; tf.word_wrap = False; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    para(tf, num, 20, DARK, bold=True, first=True, align=PP_ALIGN.CENTER)


def checkrow(s, l, t, w, titulo, desc):
    panel(s, l, t, w, Inches(0.82))
    para(box(s, l + Inches(0.18), t, Inches(0.5), Inches(0.82), MSO_ANCHOR.MIDDLE),
         "✓", 22, GREEN, bold=True, first=True)
    tf = box(s, l + Inches(0.72), t + Inches(0.08), w - Inches(0.9), Inches(0.7),
             MSO_ANCHOR.MIDDLE)
    para(tf, titulo, 15, WHITE, bold=True, first=True, space_after=2)
    para(tf, desc, 12, GRAY)


# ===================================================== 1. CAPA
s = slide()
panel(s, Inches(0.7), Inches(1.9), Inches(0.14), Inches(3.6), GREEN)
para(box(s, Inches(1.1), Inches(1.95), Inches(11), Inches(0.5)),
     "STONE  ·  WORKSHOP CEMEAI  ·  REDES DE SÓCIOS", 14, GREEN, bold=True, first=True)
tf = box(s, Inches(1.1), Inches(2.45), Inches(11.4), Inches(2.6))
para(tf, "Mapeamento de Grupos Econômicos", 44, WHITE, bold=True, first=True, space_after=2)
para(tf, "a partir da Rede de Sócios", 44, WHITE, bold=True, space_after=16)
para(tf, "Da rede societária pública ao risco consolidado por grupo — "
         "separando vínculo real de ruído.", 19, GRAY)
para(box(s, Inches(1.1), Inches(6.15), Inches(11), Inches(0.6)),
     "5,7M empresas   ·   7,6M pessoas   ·   9,2M vínculos   →   630 mil grupos",
     16, GREEN, bold=True, first=True)

# ===================================================== 2. POR QUE IMPORTA
s = slide(); header(s, "O problema", "Por que mapear grupos econômicos é vital")
itens = [
    ("Risco de Contágio", "A insolvência de uma empresa do grupo pode derrubar as demais — elas estão financeiramente conectadas."),
    ("Concentração de Exposição", "Crédito a vários CNPJs do mesmo dono parece diversificado, mas é exposição a um só tomador."),
    ("Alavancagem Mascarada", "Estruturas opacas escondem o passivo real; só a visão consolidada revela o endividamento do conjunto."),
    ("Fraudes e Garantias", "Reconhecer o grupo barra garantias cruzadas inválidas e empresas saudáveis financiando unidades fraudulentas."),
]
y = Inches(1.95)
for i, (t, d) in enumerate(itens):
    yy = Emu(int(y) + i * int(Inches(1.18)))
    panel(s, Inches(0.7), yy, Inches(11.95), Inches(1.05))
    para(box(s, Inches(1.0), yy + Inches(0.12), Inches(3.4), Inches(0.85), MSO_ANCHOR.MIDDLE),
         t, 17, GREEN, bold=True, first=True)
    para(box(s, Inches(4.5), yy + Inches(0.12), Inches(8.0), Inches(0.85), MSO_ANCHOR.MIDDLE),
         d, 14, WHITE, first=True)

# ===================================================== 3. O DESAFIO
s = slide(); header(s, "O desafio", "Distinguir grupo real de coincidência")
tf = box(s, Inches(0.7), Inches(2.05), Inches(11.9), Inches(1.3))
para(tf, "A ligação societária pública (CNPJ ↔ sócios) é o ponto de partida — mas "
         "sozinha ela engana:", 19, WHITE, first=True, space_after=10)
para(tf, "“Existem ligações fracas — como contadores em comum ou participações "
         "minoritárias passivas — que distorcem a análise de risco.”  — edital Stone",
     17, GRAY, italic=True)
panel(s, Inches(0.7), Inches(3.9), Inches(11.95), Inches(2.5), PANEL2)
tf = box(s, Inches(1.1), Inches(4.2), Inches(11.2), Inches(1.9), MSO_ANCHOR.MIDDLE)
para(tf, "Nossa resposta", 15, GREEN, bold=True, first=True, space_after=8)
para(tf, "Um modelo matemático que pesa cada vínculo pela probabilidade de "
         "controle comum, filtra o ruído (contadores, laranjas, sedes-serviço) e "
         "só então agrupa — em vez de ligar tudo que compartilha um nome.", 19, WHITE)

# ===================================================== 4. VISÃO GERAL
s = slide(); header(s, "Visão geral", "A solução em quatro passos")
passos = [
    ("1", "Grafo", "Empresas e pessoas como nós; sociedade como aresta — incluindo propriedade direta entre empresas."),
    ("2", "Força de vínculo", "Peso não-linear por papel + penalização de ruído (IDF e caps)."),
    ("3", "Agrupamento", "Detecção de comunidades (Louvain ponderado) → grupos econômicos."),
    ("4", "Enriquecer & validar", "Nome, CNAE, endereço, marca (LLM) e validação por sede comum."),
]
w = Inches(2.92); gap = Inches(0.14); left = Inches(0.7); top = Inches(2.2)
for i, (n, t, d) in enumerate(passos):
    x = Emu(int(left) + i * (int(w) + int(gap)))
    panel(s, x, top, w, Inches(3.0))
    tag(s, x + Inches(0.3), top + Inches(0.3), n)
    tf = box(s, x + Inches(0.25), top + Inches(1.3), w - Inches(0.5), Inches(1.6))
    para(tf, t, 18, GREEN, bold=True, first=True, space_after=8)
    para(tf, d, 14, GRAY)
para(box(s, Inches(0.7), Inches(5.5), Inches(11.95), Inches(0.6)),
     "Tudo a partir de dados públicos da Receita Federal — reproduzível, num computador comum.",
     15, WHITE, bold=True, first=True)

# ===================================================== 5. IDEIA CENTRAL
s = slide(); header(s, "A ideia central", "O peso não mede “importância”")
tf = box(s, Inches(0.7), Inches(1.95), Inches(11.9), Inches(1.3))
para(tf, "A pergunta certa não é “quão importante é a pessoa”, e sim:", 19, GRAY,
     first=True, space_after=8)
para(tf, "“O quanto compartilhar este vínculo indica que as duas empresas são do "
         "mesmo grupo?”", 24, WHITE, bold=True)
panel(s, Inches(0.7), Inches(3.6), Inches(5.85), Inches(2.7))
tf = box(s, Inches(1.05), Inches(3.9), Inches(5.2), Inches(2.1), MSO_ANCHOR.MIDDLE)
para(tf, "SÓCIO / FUNDADOR em comum", 18, GREEN, bold=True, first=True, space_after=8)
para(tf, "Quase garante controle comum.", 17, WHITE, space_after=12)
para(tf, "Peso ALTO", 22, GREEN, bold=True)
panel(s, Inches(6.8), Inches(3.6), Inches(5.85), Inches(2.7))
tf = box(s, Inches(7.15), Inches(3.9), Inches(5.2), Inches(2.1), MSO_ANCHOR.MIDDLE)
para(tf, "CONTADOR / PROCURADOR em comum", 18, GRAY, bold=True, first=True, space_after=8)
para(tf, "Não indica quase nada.", 17, WHITE, space_after=12)
para(tf, "Peso ~ ZERO", 22, GRAY, bold=True)
para(box(s, Inches(0.7), Inches(6.5), Inches(11.9), Inches(0.5)),
     "Escala não-linear: a diferença é de 10×–50×, não “5 contra 2”.",
     16, GREEN, bold=True, first=True)

# ===================================================== 6. PASSO 1 - GRAFO
s = slide(); header(s, "Passo 1 · Mapeamento de redes", "O grafo: pessoas, empresas e propriedade direta")
tf = box(s, Inches(0.7), Inches(2.0), Inches(7.0), Inches(4.4))
para(tf, "Dois tipos de vínculo, das mesmas bases públicas:", 18, WHITE, first=True, space_after=14)
para(tf, "Pessoa → empresa", 17, GREEN, bold=True, space_after=3)
para(tf, "Sócio pessoa física (CPF + nome como identidade estável).", 15, GRAY, space_after=14)
para(tf, "Empresa → empresa (propriedade direta)", 17, GREEN, bold=True, space_after=3)
para(tf, "Quando uma PJ é sócia de outra (holding → subsidiária). 246 mil arestas "
         "diretas — o sinal mais forte de grupo, antes ignorado.", 15, GRAY, space_after=14)
para(tf, "O grafo entre EMPRESAS é a projeção desses vínculos.", 15, WHITE, bold=True)
panel(s, Inches(8.0), Inches(2.0), Inches(4.65), Inches(4.3))
tf = box(s, Inches(8.3), Inches(2.3), Inches(4.1), Inches(3.7), MSO_ANCHOR.MIDDLE)
para(tf, "ESCALA (amostra Socios0)", 12, GREEN, bold=True, first=True, space_after=12)
for n, l in [("5,7M", "empresas"), ("7,6M", "pessoas"),
             ("9,2M", "vínculos pessoa–empresa"), ("246 mil", "vínculos empresa–empresa")]:
    para(tf, n, 28, WHITE, bold=True, space_after=0)
    para(tf, l, 14, GRAY, space_after=10)

# ===================================================== 7. PASSO 2 - PESOS
s = slide(); header(s, "Passo 2 · Força de vínculo", "Tabela de pesos por papel (não-linear)")
para(box(s, Inches(0.7), Inches(1.9), Inches(11.9), Inches(0.55)),
     "Cada qualificação de sócio (RFB) vira um peso que aproxima a força do controle:",
     16, GRAY, first=True)
rows = [
    ("1.00", "Propriedade real", "sócio, titular, fundador, beneficiário final, sócio-adm."),
    ("0.60", "Direção / controle", "presidente, diretor, administrador, conselheiro"),
    ("0.40", "Sócio fraco / gestão", "comanditário, sem capital, de indústria, tesoureiro"),
    ("0.20", "Nomeação legal", "liquidante, interventor, inventariante, adm. judicial"),
    ("0.05", "Ruído", "procurador, tabelião, pai/mãe, consórcio, cotas em tesouraria"),
]
top = Inches(2.6); rh = Inches(0.8); left = Inches(0.7); wtot = Inches(11.95)
for i, (w_, cat, ex) in enumerate(rows):
    yy = Emu(int(top) + i * int(rh))
    panel(s, left, yy, wtot, Inches(0.7))
    bdg = s.shapes.add_shape(5, left + Inches(0.12), yy + Inches(0.1), Inches(1.45), Inches(0.5))
    bdg.fill.solid()
    bdg.fill.fore_color.rgb = GREEN if i == 0 else (RGBColor(0x2A,0x2E,0x33) if i == 4 else GREEN2)
    bdg.line.fill.background(); bdg.shadow.inherit = False
    tfb = bdg.text_frame; tfb.vertical_anchor = MSO_ANCHOR.MIDDLE
    para(tfb, w_, 19, DARK if i == 0 else WHITE, bold=True, first=True, align=PP_ALIGN.CENTER)
    para(box(s, left + Inches(1.75), yy, Inches(3.2), Inches(0.7), MSO_ANCHOR.MIDDLE),
         cat, 16, WHITE, bold=True, first=True)
    para(box(s, left + Inches(4.95), yy, Inches(6.8), Inches(0.7), MSO_ANCHOR.MIDDLE),
         ex, 13, GRAY, first=True)

# ===================================================== 8. FORMULA + DIRETA
s = slide(); header(s, "Passo 2 · Força de vínculo", "Como o peso entre empresas é calculado")
panel(s, Inches(0.7), Inches(1.95), Inches(11.95), Inches(1.45), PANEL2)
tf = box(s, Inches(0.9), Inches(1.95), Inches(11.5), Inches(1.45), MSO_ANCHOR.MIDDLE)
para(tf, "peso(A,B) = Σ  w_papel(p,A) · w_papel(p,B) · especificidade(p)   +   "
         "propriedade direta", 21, WHITE, bold=True, first=True, align=PP_ALIGN.CENTER,
     font="Consolas")
para(tf, "somado sobre cada vínculo em comum entre as empresas A e B", 14, GRAY,
     align=PP_ALIGN.CENTER)
panel(s, Inches(0.7), Inches(3.65), Inches(3.85), Inches(2.75))
tf = box(s, Inches(0.95), Inches(3.9), Inches(3.4), Inches(2.3), MSO_ANCHOR.MIDDLE)
para(tf, "w_papel", 18, GREEN, bold=True, first=True, space_after=6)
para(tf, "Força do papel (tabela). Sócio ≫ procurador.", 14, WHITE)
panel(s, Inches(4.75), Inches(3.65), Inches(3.85), Inches(2.75))
tf = box(s, Inches(5.0), Inches(3.9), Inches(3.4), Inches(2.3), MSO_ANCHOR.MIDDLE)
para(tf, "especificidade = 1 / log₂(1+grau)", 15, GREEN, bold=True, first=True, space_after=6)
para(tf, "Termo IDF: pessoa em muitas empresas informa menos. Penaliza hubs.", 14, WHITE)
panel(s, Inches(8.8), Inches(3.65), Inches(3.85), Inches(2.75))
tf = box(s, Inches(9.05), Inches(3.9), Inches(3.4), Inches(2.3), MSO_ANCHOR.MIDDLE)
para(tf, "propriedade direta", 16, GREEN, bold=True, first=True, space_after=6)
para(tf, "PJ sócia de PJ: peso 2,0 × papel. Sem IDF, sem cap — holding é o grupo.", 14, WHITE)

# ===================================================== 9. CUIDADOS / RUIDO
s = slide(); header(s, "Nossos cuidados", "Três fontes de ruído — três defesas")
hubs = [
    ("Ligação fraca", "Contador, procurador, sócio passivo.", "Peso baixo (w_papel) → quase não conta."),
    ("Hub de pessoa", "Despachante/laranja em centenas de empresas (1 pessoa em 1.464!).", "Cap de grau (>25) + IDF → não vira ponte falsa."),
    ("Hub de endereço", "Escritório/contador com milhares de CNPJs (2.361 numa sala da Paulista!).", "Cap de endereço (>20) → não valida como sede comum."),
]
w = Inches(3.9); gap = Inches(0.13); left = Inches(0.7); top = Inches(2.1)
for i, (t, prob, sol) in enumerate(hubs):
    x = Emu(int(left) + i * (int(w) + int(gap)))
    panel(s, x, top, w, Inches(3.7))
    tf = box(s, x + Inches(0.28), top + Inches(0.3), w - Inches(0.56), Inches(3.1))
    para(tf, t, 18, GREEN, bold=True, first=True, space_after=10)
    para(tf, "Problema", 12, GRAY, bold=True, space_after=2)
    para(tf, prob, 14, WHITE, space_after=12)
    para(tf, "Defesa", 12, GRAY, bold=True, space_after=2)
    para(tf, sol, 14, WHITE)
para(box(s, Inches(0.7), Inches(6.05), Inches(11.9), Inches(0.5)),
     "É o que separa “grupo econômico” de “mesmo contador” — o coração do desafio do edital.",
     15, GREEN, bold=True, first=True)

# ===================================================== 10. VIABILIDADE
s = slide(); header(s, "Eficiência", "Roda num laptop: iteramos por pessoa, não por par")
tf = box(s, Inches(0.7), Inches(2.05), Inches(6.4), Inches(4.4))
para(tf, "Comparar todos os pares de empresas seria inviável. O segredo: para cada "
         "pessoa, só ligamos as empresas dela.", 18, WHITE, first=True, space_after=14)
para(tf, "85% das pessoas estão em 1 empresa só → zero pares.", 15, GREEN, bullet=True, space_after=8)
para(tf, "Duas empresas só se comparam se têm alguém em comum.", 15, GREEN, bullet=True, space_after=8)
para(tf, "988 “hubs” (0,013%) concentravam 65% do custo — cortados.", 15, GREEN, bullet=True)
panel(s, Inches(7.35), Inches(2.05), Inches(5.3), Inches(4.3))
tf = box(s, Inches(7.65), Inches(2.45), Inches(4.7), Inches(3.6), MSO_ANCHOR.MIDDLE)
para(tf, "FORÇA BRUTA", 13, GRAY, bold=True, first=True, space_after=2)
para(tf, "16,3 trilhões", 30, GRAY, bold=True, space_after=2)
para(tf, "de pares possíveis", 14, GRAY, space_after=18)
para(tf, "O QUE FIZEMOS", 13, GREEN, bold=True, space_after=2)
para(tf, "2,8 milhões", 32, GREEN, bold=True, space_after=2)
para(tf, "de operações", 14, GRAY, space_after=14)
para(tf, "≈ 5,9 milhões de vezes mais barato", 17, WHITE, bold=True)

# ===================================================== 11. PASSO 3 LOUVAIN
s = slide(); header(s, "Passo 3 · Agrupamento", "Comunidades por Louvain (não componente conexa)")
tf = box(s, Inches(0.7), Inches(2.0), Inches(6.6), Inches(4.4))
para(tf, "Sobre o grafo ponderado de empresas:", 18, WHITE, first=True, space_after=14)
para(tf, "Corte de arestas fracas", 17, GREEN, bold=True, space_after=3)
para(tf, "Remove o ruído residual antes de agrupar.", 15, GRAY, space_after=14)
para(tf, "Louvain (modularidade ponderada)", 17, GREEN, bold=True, space_after=3)
para(tf, "Acha grupos densos por dentro. Os pesos comandam: vínculos fortes puxam, "
         "fracos quase não. Um laço fraco isolado NÃO funde dois grupos — "
         "componente conexa fundiria.", 15, GRAY)
panel(s, Inches(7.6), Inches(2.0), Inches(5.05), Inches(4.3))
tf = box(s, Inches(7.9), Inches(2.4), Inches(4.5), Inches(3.5), MSO_ANCHOR.MIDDLE)
para(tf, "RESULTADO", 13, GREEN, bold=True, first=True, space_after=10)
para(tf, "630.854", 38, WHITE, bold=True, space_after=0)
para(tf, "grupos econômicos", 15, GRAY, space_after=14)
para(tf, "2,05M", 30, WHITE, bold=True, space_after=0)
para(tf, "empresas agrupadas", 15, GRAY)

# ===================================================== 12. PASSO 4 ENRIQUECER
s = slide(); header(s, "Passo 4 · Enriquecer & validar", "Tornar o grupo legível e confirmá-lo")
tf = box(s, Inches(0.7), Inches(2.0), Inches(6.6), Inches(4.4))
para(tf, "Cruzamos com Empresas e Estabelecimentos (RFB):", 18, WHITE, first=True, space_after=12)
para(tf, "Razão social, nome fantasia, natureza, capital, porte", 15, GREEN, bullet=True, space_after=7)
para(tf, "CNAE (atividade) e endereço completo", 15, GREEN, bullet=True, space_after=7)
para(tf, "Cobertura: 99% dos nós com nome; 96% com CNAE/endereço", 15, GREEN, bullet=True, space_after=14)
para(tf, "Validação por sede comum", 17, WHITE, bold=True, space_after=3)
para(tf, "Empresas do grupo no MESMO endereço confirmam operação conjunta "
         "(fonte “Dados Patrimoniais” do edital).", 15, GRAY)
panel(s, Inches(7.6), Inches(2.0), Inches(5.05), Inches(4.3), PANEL2)
tf = box(s, Inches(7.9), Inches(2.4), Inches(4.5), Inches(3.5), MSO_ANCHOR.MIDDLE)
para(tf, "INSIGHT ANALÍTICO", 13, GREEN, bold=True, first=True, space_after=10)
para(tf, "22,5%", 40, WHITE, bold=True, space_after=4)
para(tf, "dos grupos têm ≥2 empresas na mesma sede — validação independente de "
         "que capturamos grupos reais.", 15, GRAY)

# ===================================================== 13. LLM
s = slide(); header(s, "Resultados esperados · LLM", "Padronização de marca + categorização semântica")
tf = box(s, Inches(0.7), Inches(2.0), Inches(6.3), Inches(4.4))
para(tf, "Um LLM (Google Gemini) lê os nomes do grupo e:", 18, WHITE, first=True, space_after=12)
para(tf, "Padroniza a marca", 17, GREEN, bold=True, space_after=3)
para(tf, "Reconhece que nomes diferentes são o mesmo grupo (a marca/família).", 15, GRAY, space_after=14)
para(tf, "Categoriza a atividade real", 17, GREEN, bold=True, space_after=3)
para(tf, "Infere o setor de verdade, indo além do CNAE estático.", 15, GRAY, space_after=14)
para(tf, "Sob demanda + cache; resiliente (retry + fallback).", 14, WHITE, bold=True)
panel(s, Inches(7.3), Inches(2.0), Inches(5.35), Inches(4.3), PANEL2)
tf = box(s, Inches(7.6), Inches(2.35), Inches(4.75), Inches(3.7), MSO_ANCHOR.MIDDLE)
para(tf, "EXEMPLO REAL", 12, GREEN, bold=True, first=True, space_after=8)
para(tf, "“Grupo Sandri”", 22, WHITE, bold=True, space_after=8)
para(tf, "Inferido de “CESAR AUGUSTO SANDRI S.A.” + “AGROPECUARIA IRMÃOS SANDRI” "
         "— família controladora.", 14, GRAY, space_after=10)
para(tf, "Setor: Agronegócio e Indústria Alimentícia, com atuação em Serviços "
         "Financeiros.", 14, WHITE)

# ===================================================== 14. CASO BANCO MASTER
s = slide(); header(s, "Modo de falha & correção", "Caso real: do “blob” ao grupo certo")
para(box(s, Inches(0.7), Inches(1.9), Inches(11.9), Inches(0.6)),
     "Buscamos o CNPJ do Banco Master. Sem cuidado, o rótulo sairia errado:",
     17, GRAY, first=True)
panel(s, Inches(0.7), Inches(2.6), Inches(5.55), Inches(3.0), PANEL, RED)
tf = box(s, Inches(1.0), Inches(2.85), Inches(4.95), Inches(2.5), MSO_ANCHOR.MIDDLE)
para(tf, "INGÊNUO · resolução padrão", 13, RED, bold=True, first=True, space_after=8)
para(tf, "“Grupo Silvio Santos”", 23, WHITE, bold=True, space_after=8)
para(tf, "866 empresas — um blob que fundiu Master + Silvio Santos + outros por "
         "cadeias transitivas.", 15, GRAY)
para(box(s, Inches(6.3), Inches(2.6), Inches(0.75), Inches(3.0), MSO_ANCHOR.MIDDLE),
     "→", 34, GREEN, bold=True, first=True, align=PP_ALIGN.CENTER)
panel(s, Inches(7.1), Inches(2.6), Inches(5.55), Inches(3.0), PANEL2, GREEN)
tf = box(s, Inches(7.4), Inches(2.85), Inches(4.95), Inches(2.5), MSO_ANCHOR.MIDDLE)
para(tf, "REFINO LOCAL · slider", 13, GREEN, bold=True, first=True, space_after=8)
para(tf, "Grupo Master / Will", 23, WHITE, bold=True, space_after=8)
para(tf, "As empresas reais: Master Serviços, Will Holding Financeira, Master "
         "Patrimonial. Silvio Santos fica de fora.", 15, GRAY)
para(box(s, Inches(0.7), Inches(5.85), Inches(11.9), Inches(0.9)),
     "O painel avisa “grupo grande” e o analista ajusta o refino ao vivo — revelando "
     "o sub-grupo verdadeiro. Não é caixa-preta: é transparente e ajustável.",
     16, WHITE, bold=True, first=True)

# ===================================================== 15. PLATAFORMA
s = slide(); header(s, "A plataforma", "Demonstração ao vivo — busque um CNPJ")
panel(s, Inches(0.7), Inches(2.0), Inches(11.95), Inches(4.4))
tf = box(s, Inches(1.1), Inches(2.35), Inches(11.2), Inches(3.7), MSO_ANCHOR.MIDDLE)
para(tf, "“Me dá um CNPJ de cliente…”  →  o grupo econômico inteiro acende.", 22, GREEN,
     bold=True, first=True, space_after=16)
para(tf, "Empresa buscada destacada (★); cor por tipo (holding / Ltda / outras).", 16, WHITE, bullet=True, space_after=8)
para(tf, "Tooltip: razão social, nome fantasia, atividade, capital, porte e endereço.", 16, WHITE, bullet=True, space_after=8)
para(tf, "📍 marca empresas na mesma sede (validação); rótulo de marca/setor via IA.", 16, WHITE, bullet=True, space_after=8)
para(tf, "Slider de refino: ajuste a granularidade do grupo ao vivo (rede completa ↔ núcleo).", 16, WHITE, bullet=True, space_after=8)
para(tf, "Funciona para qualquer empresa do dataset, instantâneo.", 16, WHITE, bullet=True)

# ===================================================== 15. HIPERPARAMETROS
s = slide(); header(s, "Ajustável pela Stone", "Os botões de calibração")
knobs = [
    ("Resolução global (Louvain)", "2.0", "Granularidade base dos grupos."),
    ("Refino local — slider", "1.0", "Granularidade ao vivo do grupo buscado (0 = completo)."),
    ("Corte de peso mínimo", "0.10", "Dureza do filtro de ruído nas arestas."),
    ("Cap de hub (pessoa)", "25", "Tolerância a pessoas em muitas empresas."),
    ("Cap de endereço", "20", "Acima disso, endereço = escritório/serviço (não valida)."),
    ("Prêmio de propriedade direta", "2.0", "Peso da propriedade declarada vs inferida."),
    ("Tabela w_papel", "—", "Régua de força por tipo de vínculo."),
]
top = Inches(1.85); rh = Inches(0.70)
for i, (t, val, d) in enumerate(knobs):
    yy = Emu(int(top) + i * int(rh))
    panel(s, Inches(0.7), yy, Inches(11.95), Inches(0.68))
    para(box(s, Inches(1.0), yy, Inches(3.6), Inches(0.68), MSO_ANCHOR.MIDDLE),
         t, 15, WHITE, bold=True, first=True)
    bd = s.shapes.add_shape(5, Inches(4.7), yy + Inches(0.13), Inches(0.95), Inches(0.42))
    bd.fill.solid(); bd.fill.fore_color.rgb = GREEN2; bd.line.fill.background(); bd.shadow.inherit = False
    tfb = bd.text_frame; tfb.vertical_anchor = MSO_ANCHOR.MIDDLE
    para(tfb, val, 14, WHITE, bold=True, first=True, align=PP_ALIGN.CENTER)
    para(box(s, Inches(5.9), yy, Inches(6.6), Inches(0.68), MSO_ANCHOR.MIDDLE),
         d, 13, GRAY, first=True)
para(box(s, Inches(0.7), Inches(6.85), Inches(11.9), Inches(0.4)),
     "Cada botão é um trade-off explícito: mais sensível vs mais conservador.",
     13, GREEN, bold=True, first=True)

# ===================================================== 16. COBERTURA - PROBLEMA
s = slide(); header(s, "Cobertura do edital", "Objetivos do “Problema” — todos atendidos")
itens = [
    ("Mapeamento de Redes", "Grafo empresa↔indivíduo + propriedade direta empresa↔empresa."),
    ("Definição de Força de Vínculo", "Peso não-linear por papel × especificidade (IDF) + prêmio de propriedade direta."),
    ("Identificação de Agrupamentos", "Louvain ponderado → 630.854 grupos econômicos."),
    ("Enriquecimento de Dados", "Nome/CNAE/endereço + validação por sede comum + marca via LLM."),
]
top = Inches(2.05)
for i, (t, d) in enumerate(itens):
    yy = Emu(int(top) + i * int(Inches(1.12)))
    checkrow(s, Inches(0.7), yy, Inches(11.95), t, d)

# ===================================================== 17. COBERTURA - RESULTADOS
s = slide(); header(s, "Cobertura do edital", "Resultados esperados")
itens = [
    ("Motor de Identificação", "Protótipo que cria e classifica grupos pela força dos vínculos.", True),
    ("Painel de Visualização", "Grafos interativos navegáveis por CNPJ (demo ao vivo).", True),
    ("LLM: padronização + semântica", "Marca do grupo + setor real além do CNAE (Gemini).", True),
    ("Relatório Técnico", "Metodologia matemática documentada (artigo).", True),
    ("Insights Analíticos", "Hubs de risco e concentração setorial já mapeados; relatório em consolidação.", False),
    ("Fontes externas de validação", "Endereço/IPTU ✓ entregue; contratos, NF-e, judicial, web = roadmap.", False),
]
top = Inches(1.95); rh = Inches(0.82)
for i, (t, d, full) in enumerate(itens):
    yy = Emu(int(top) + i * int(rh))
    panel(s, Inches(0.7), yy, Inches(11.95), Inches(0.7))
    mark = "✓" if full else "◑"
    col = GREEN if full else RGBColor(0xE8, 0xA1, 0x3A)
    para(box(s, Inches(0.9), yy, Inches(0.5), Inches(0.7), MSO_ANCHOR.MIDDLE),
         mark, 20, col, bold=True, first=True)
    para(box(s, Inches(1.45), yy, Inches(3.9), Inches(0.7), MSO_ANCHOR.MIDDLE),
         t, 15, WHITE, bold=True, first=True)
    para(box(s, Inches(5.4), yy, Inches(7.1), Inches(0.7), MSO_ANCHOR.MIDDLE),
         d, 13, GRAY, first=True)
para(box(s, Inches(0.7), Inches(6.95), Inches(11.9), Inches(0.4)),
     "✓ entregue   ◑ parcial / roadmap explícito",
     12, GRAY, first=True)

# ===================================================== 18b. INSIGHTS ANALITICOS
s = slide(); header(s, "Resultados esperados", "Insights analíticos: padrões detectados")
cols = [
    ("Hubs de risco", [
        "312 pessoas são sócias de 50+ empresas (a maior em 1.464).",
        "1 endereço concentra 2.410 empresas — escritório/virtual.",
        "4.574 endereços-serviço identificados e neutralizados.",
    ]),
    ("Concentração setorial", [
        "Petróleo & gás: 81% das empresas em grandes grupos.",
        "Hospitalar, energia e construção pesada no topo.",
        "Setores regulados/intensivos → poucos grupos dominam.",
    ]),
    ("Tipologias de fachada", [
        "T1 · sede comum + capital simbólico: 248 grupos.",
        "T2 · holding-pesada / só participações: 699 grupos.",
        "T4 · fragmentação (mesmo CNAE, capital baixo): 807 grupos.",
    ]),
]
w = Inches(3.9); gap = Inches(0.13); left = Inches(0.7); top = Inches(2.1)
for i, (t, bs) in enumerate(cols):
    x = Emu(int(left) + i * (int(w) + int(gap)))
    panel(s, x, top, w, Inches(3.7))
    tf = box(s, x + Inches(0.28), top + Inches(0.3), w - Inches(0.56), Inches(3.1))
    para(tf, t, 18, GREEN, bold=True, first=True, space_after=12)
    for b in bs:
        para(tf, b, 14, WHITE, bullet=True, space_after=10)
para(box(s, Inches(0.7), Inches(6.05), Inches(11.9), Inches(0.5)),
     "Relatório completo (tabelas + figuras) em relatorio_insights.md — "
     "priorização para crédito, antifraude e compliance.", 14, GREEN, bold=True, first=True)

# ===================================================== 18. APLICACAO STONE
s = slide(); header(s, "Aplicação na Stone", "Do grafo à decisão de risco")
usos = [
    ("Exposição consolidada", "Crédito somado por grupo, não por CNPJ — fim da diversificação ilusória."),
    ("Risco de contágio", "Sinais de distress se propagam pelos vínculos fortes do grupo."),
    ("Antifraude no onboarding", "Detecta lojista “reciclado” cujo grupo já foi descredenciado."),
    ("Alavancagem mascarada", "Revela o tamanho real por trás de capital social simbólico."),
]
w = Inches(5.9); gap = Inches(0.15); left = Inches(0.7); top = Inches(2.05)
for i, (t, d) in enumerate(usos):
    x = Emu(int(left) + (i % 2) * (int(w) + int(gap)))
    yy = Emu(int(top) + (i // 2) * int(Inches(1.75)))
    panel(s, x, yy, w, Inches(1.6))
    tf = box(s, x + Inches(0.3), yy + Inches(0.2), w - Inches(0.6), Inches(1.2), MSO_ANCHOR.MIDDLE)
    para(tf, t, 17, GREEN, bold=True, first=True, space_after=6)
    para(tf, d, 14, WHITE)
para(box(s, Inches(0.7), Inches(5.75), Inches(11.9), Inches(0.8)),
     "A camada de relacionamento (dado público) + os dados da Stone (TPV, crédito, "
     "chargeback) = risco e valor consolidados por grupo, num clique.",
     16, WHITE, bold=True, first=True)

# ===================================================== 19. CUIDADOS / LIMITES
s = slide(); header(s, "Transparência", "Cuidados e limitações honestas")
itens = [
    ("Amostra, não nacional", "Resultados sobre Socios0 (~1/10). Método idêntico; basta rodar os 10 arquivos para o número nacional."),
    ("Identidade de pessoas", "CPF mascarado + nome; homônimos raros podem unir nós. Identificador completo refinaria."),
    ("Validação é probabilística", "Pesos são um prior calibrável; sede comum confirma, não prova. Mais fontes = mais confiança."),
    ("Endereço/marca têm ruído", "Tratados com caps e regras conservadoras — preferimos errar para o lado cauteloso."),
]
top = Inches(2.05)
for i, (t, d) in enumerate(itens):
    yy = Emu(int(top) + i * int(Inches(1.12)))
    panel(s, Inches(0.7), yy, Inches(11.95), Inches(1.0))
    para(box(s, Inches(1.0), yy + Inches(0.12), Inches(3.6), Inches(0.8), MSO_ANCHOR.MIDDLE),
         t, 16, GREEN, bold=True, first=True)
    para(box(s, Inches(4.6), yy + Inches(0.12), Inches(7.9), Inches(0.8), MSO_ANCHOR.MIDDLE),
         d, 14, WHITE, first=True)

# ===================================================== 20. FECHO
s = slide()
panel(s, Inches(0.7), Inches(2.5), Inches(0.14), Inches(2.4), GREEN)
tf = box(s, Inches(1.1), Inches(2.6), Inches(11.2), Inches(2.2))
para(tf, "Da rede de sócios aos grupos econômicos.", 34, WHITE, bold=True, first=True, space_after=14)
para(tf, "Pesos por papel + filtragem de ruído + propriedade direta + Louvain + "
         "validação + IA — 630 mil grupos, reproduzível, num laptop.", 19, GREEN, bold=True)
para(box(s, Inches(1.1), Inches(6.3), Inches(11), Inches(0.5)),
     "Obrigado.  ·  Workshop CEMEAI · Stone  ·  Vamos à demonstração.", 15, GRAY, first=True)

prs.save("Apresentacao_Stone_Grupos_Economicos.pptx")
print("OK -> Apresentacao_Stone_Grupos_Economicos.pptx (" +
      str(len(prs.slides._sldIdLst)) + " slides)")
