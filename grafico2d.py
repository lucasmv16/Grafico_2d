#!/usr/bin/env python3
"""
Grafia: linguagem de desenho 2D em português.

Uso:
    python grafia.py programa.gf [--svg] [--debug] [--arvore] [--sem-salvar]

Fases: léxico -> sintático (descendente recursivo, feito à mão)
       -> análise semântica (nomes, tipos, escopo, geometria)
       -> execução -> geração de SVG e/ou prévia em janela (Tkinter).

Conformidade (enunciado, pág. 12):
  - O lexer, o parser, a análise semântica e a execução são implementados
    integralmente neste arquivo, sem bibliotecas de validação/execução.
  - A única dependência externa é o Tkinter (stdlib), usada exclusivamente
    na fase de SAÍDA, para exibir a prévia. O SVG também é gerado por código
    próprio (string), sem biblioteca de serialização.

Formas suportadas:
  - quadrado: de (x1, y1) ate (x2, y2) [cor ...]
  - circulo:  centro (cx, cy) raio r [cor ...]   (r > 0, círculo dentro da tela)
  - triangulo: (p1) (p2) (p3) [cor ...]          (3 pontos não colineares)
  - trapezio:  (p1) (p2) (p3) (p4) [cor ...]     (ao menos um par de lados
                                                  opostos paralelo)
  - abstrata:  (p1) ... (pn) [cor ...]           (n >= 3, último = primeiro)

Comando "grade":
  - grade(EXPR, EXPR) [cor EXPR] ;
  - Desenha linhas verticais e horizontais em toda a tela.
  - Verificação semântica própria: espaçamento > 0, e espaçamento <= dimensão
    correspondente da tela.
"""
import math
import os
import re
import sys
from dataclasses import dataclass, fields, is_dataclass


# ---------------------------------------------------------------- erros
class ErroGrafia(Exception):
    def __init__(self, tipo, msg, linha, col, arquivo="<entrada>"):
        super().__init__(msg)
        self.tipo, self.msg, self.linha, self.col, self.arquivo = tipo, msg, linha, col, arquivo

    def __str__(self):
        return f"{self.arquivo}:{self.linha}:{self.col}: erro {self.tipo}: {self.msg}"


def fmt(n):
    n = float(n)
    return str(int(n)) if n.is_integer() else f"{n:g}"


# ---------------------------------------------------------------- léxico
PALAVRAS = {"tela", "por", "numero", "ponto", "cor", "quadrado", "de", "ate",
            "desenhar", "malha", "espaco", "colunas", "linhas", "repetir", "salvar",
            "grade", "circulo", "triangulo", "trapezio", "abstrata", "centro", "raio"}
ACENTOS = {"espaço": "espaco", "número": "numero", "até": "ate"}
TIPOS = ("numero", "ponto", "cor", "quadrado", "circulo", "triangulo", "trapezio", "abstrata")

PADROES = [
    ("COMENT", r"//[^\n]*"),
    ("ESPACO", r"[ \t\r]+"),
    ("NL", r"\n"),
    ("COR", r"#[0-9a-fA-F]{6}\b"),
    ("NUM", r"\d+(?:\.\d+)?"),
    ("ID", r"[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ_0-9]*"),
    ("STR", r'"[^"\n]*"'),
    ("SIMB", r"[=;(),.+\-*/{}]"),
]
REGEX = re.compile("|".join(f"(?P<{n}>{p})" for n, p in PADROES))


@dataclass
class Token:
    tipo: str
    valor: str
    linha: int
    col: int

    def descr(self):
        return "fim do arquivo" if self.tipo == "FIM" else repr(self.valor)


def lexer(fonte):
    toks, pos, linha, ini_linha = [], 0, 1, 0
    while pos < len(fonte):
        m = REGEX.match(fonte, pos)
        col = pos - ini_linha + 1
        if not m:
            raise ErroGrafia("léxico", f"caractere inesperado {fonte[pos]!r}", linha, col)
        k, v = m.lastgroup, m.group()
        if k == "NL":
            linha, ini_linha = linha + 1, m.end()
        elif k == "ID":
            v = ACENTOS.get(v, v)
            toks.append(Token(v if v in PALAVRAS else "ID", v, linha, col))
        elif k == "SIMB":
            toks.append(Token(v, v, linha, col))
        elif k not in ("COMENT", "ESPACO"):
            toks.append(Token(k, v, linha, col))
        pos = m.end()
    toks.append(Token("FIM", "", linha, pos - ini_linha + 1))
    return toks


# ---------------------------------------------------------------- AST
@dataclass
class No:
    linha: int
    col: int

@dataclass
class Num(No):
    valor: float
@dataclass
class CorLit(No):
    hex: str
@dataclass
class Ref(No):
    nome: str
@dataclass
class Campo(No):
    base: object
    campo: str
@dataclass
class PontoLit(No):
    x: object
    y: object
@dataclass
class Neg(No):
    expr: object
@dataclass
class BinOp(No):
    op: str
    esq: object
    dir: object
@dataclass
class Tela(No):
    largura: int
    altura: int
@dataclass
class Decl(No):
    tipo: str
    nome: str
    expr: object
@dataclass
class DeclQuad(No):
    nome: str
    p1: object
    p2: object
    cor: object
@dataclass
class DeclCirculo(No):
    nome: str
    centro: object
    raio: object
    cor: object
@dataclass
class DeclTriangulo(No):
    nome: str
    p1: object
    p2: object
    p3: object
    cor: object
@dataclass
class DeclTrapezio(No):
    nome: str
    p1: object
    p2: object
    p3: object
    p4: object
    cor: object
@dataclass
class DeclAbstrata(No):
    nome: str
    pontos: list
    cor: object
@dataclass
class Desenhar(No):
    nome: str
@dataclass
class Malha(No):
    nome: str
    espaco: object
    colunas: object
    linhas: object
@dataclass
class Repetir(No):
    var: str
    ini: object
    fim: object
    corpo: list
@dataclass
class Salvar(No):
    caminho: str
@dataclass
class Grade(No):
    espaco_x: object
    espaco_y: object
    cor: object
@dataclass
class Programa(No):
    tela: Tela
    comandos: list


def arvore(no, nivel=0):
    pad = "  " * nivel
    if isinstance(no, list):
        return "".join(arvore(n, nivel) for n in no)
    if not is_dataclass(no):
        return f"{pad}{no!r}\n"
    simples, filhos = [], []
    for f in fields(no):
        if f.name in ("linha", "col"):
            continue
        v = getattr(no, f.name)
        (filhos if is_dataclass(v) or isinstance(v, list) else simples).append((f.name, v))
    s = f"{pad}{type(no).__name__}"
    if simples:
        s += " " + " ".join(f"{k}={v!r}" for k, v in simples)
    s += f"  @{no.linha}:{no.col}\n"
    for k, v in filhos:
        if v is not None:
            s += f"{pad}  .{k}\n" + arvore(v, nivel + 2)
    return s


# ---------------------------------------------------------------- sintático
class Parser:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    @property
    def atual(self):
        return self.t[self.i]

    def avancar(self):
        tok = self.t[self.i]
        if tok.tipo != "FIM":
            self.i += 1
        return tok

    def esperar(self, tipo, desc=None):
        tok = self.atual
        if tok.tipo != tipo:
            raise ErroGrafia("sintático", f"esperado {desc or repr(tipo)}, encontrado {tok.descr()}",
                             tok.linha, tok.col)
        return self.avancar()

    def programa(self):
        t = self.atual
        if t.tipo != "tela":
            encontrado = "fim do arquivo" if t.tipo == "FIM" else repr(t.valor)
            raise ErroGrafia(
                "sintático",
                f"o programa deve começar com 'tela LARGURA por ALTURA;', "
                f"mas encontrei {encontrado}",
                t.linha, t.col,
            )
        self.avancar()
        w = self.esperar("NUM", "a largura da tela")
        self.esperar("por")
        h = self.esperar("NUM", "a altura da tela")
        self.esperar(";")
        tela = Tela(linha=t.linha, col=t.col, largura=int(float(w.valor)), altura=int(float(h.valor)))
        cmds = []
        while self.atual.tipo != "FIM":
            cmds.append(self.comando())
        return Programa(linha=t.linha, col=t.col, tela=tela, comandos=cmds)

    def comando(self):
        t = self.atual
        if t.tipo in TIPOS:
            return self.decl()
        if t.tipo == "desenhar":
            self.avancar()
            nome = self.esperar("ID", "o nome de uma forma")
            self.esperar(";")
            return Desenhar(linha=t.linha, col=t.col, nome=nome.valor)
        if t.tipo == "malha":
            self.avancar()
            nome = self.esperar("ID", "o nome de um quadrado")
            self.esperar("espaco")
            esp = self.expr()
            self.esperar("colunas")
            cols = self.expr()
            self.esperar("linhas")
            lins = self.expr()
            self.esperar(";")
            return Malha(linha=t.linha, col=t.col, nome=nome.valor, espaco=esp, colunas=cols, linhas=lins)
        if t.tipo == "repetir":
            self.avancar()
            var = self.esperar("ID", "o nome da variável do laço")
            self.esperar("de")
            ini = self.expr()
            self.esperar("ate")
            fim = self.expr()
            self.esperar("{")
            corpo = []
            while self.atual.tipo not in ("}", "FIM"):
                corpo.append(self.comando())
            self.esperar("}", "'}' para fechar o bloco")
            return Repetir(linha=t.linha, col=t.col, var=var.valor, ini=ini, fim=fim, corpo=corpo)
        if t.tipo == "salvar":
            self.avancar()
            s = self.esperar("STR", "o nome do arquivo entre aspas")
            self.esperar(";")
            return Salvar(linha=t.linha, col=t.col, caminho=s.valor[1:-1])
        if t.tipo == "grade":
            self.avancar()
            self.esperar("(")
            ex = self.expr()
            self.esperar(",")
            ey = self.expr()
            self.esperar(")")
            cor = None
            if self.atual.tipo == "cor":
                self.avancar()
                cor = self.expr()
            self.esperar(";")
            return Grade(linha=t.linha, col=t.col, espaco_x=ex, espaco_y=ey, cor=cor)
        raise ErroGrafia("sintático", f"comando inesperado {t.descr()}", t.linha, t.col)

    # Um "ponto" é sempre escrito (x, y). Aqui desembrulhamos sem chamar expr()
    # para não confundir com uma lista de pontos.
    def ponto_entre_parenteses(self):
        t = self.esperar("(", "'(' para começar um ponto")
        x = self.expr()
        self.esperar(",")
        y = self.expr()
        self.esperar(")")
        return PontoLit(linha=t.linha, col=t.col, x=x, y=y)

    def decl(self):
        t = self.avancar()
        nome = self.esperar("ID", "um nome").valor
        self.esperar("=")
        if t.tipo == "quadrado":
            self.esperar("de")
            p1 = self.expr()
            self.esperar("ate")
            p2 = self.expr()
            cor = None
            if self.atual.tipo == "cor":
                self.avancar()
                cor = self.expr()
            self.esperar(";")
            return DeclQuad(linha=t.linha, col=t.col, nome=nome, p1=p1, p2=p2, cor=cor)
        if t.tipo == "circulo":
            self.esperar("centro")
            c = self.ponto_entre_parenteses()
            self.esperar("raio")
            r = self.expr()
            cor = None
            if self.atual.tipo == "cor":
                self.avancar()
                cor = self.expr()
            self.esperar(";")
            return DeclCirculo(linha=t.linha, col=t.col, nome=nome, centro=c, raio=r, cor=cor)
        if t.tipo == "triangulo":
            p1 = self.ponto_entre_parenteses()
            p2 = self.ponto_entre_parenteses()
            p3 = self.ponto_entre_parenteses()
            cor = None
            if self.atual.tipo == "cor":
                self.avancar()
                cor = self.expr()
            self.esperar(";")
            return DeclTriangulo(linha=t.linha, col=t.col, nome=nome, p1=p1, p2=p2, p3=p3, cor=cor)
        if t.tipo == "trapezio":
            p1 = self.ponto_entre_parenteses()
            p2 = self.ponto_entre_parenteses()
            p3 = self.ponto_entre_parenteses()
            p4 = self.ponto_entre_parenteses()
            cor = None
            if self.atual.tipo == "cor":
                self.avancar()
                cor = self.expr()
            self.esperar(";")
            return DeclTrapezio(linha=t.linha, col=t.col, nome=nome, p1=p1, p2=p2, p3=p3, p4=p4, cor=cor)
        if t.tipo == "abstrata":
            pontos = [self.ponto_entre_parenteses()]
            while self.atual.tipo == "(":
                pontos.append(self.ponto_entre_parenteses())
            cor = None
            if self.atual.tipo == "cor":
                self.avancar()
                cor = self.expr()
            self.esperar(";")
            return DeclAbstrata(linha=t.linha, col=t.col, nome=nome, pontos=pontos, cor=cor)
        e = self.expr()
        self.esperar(";")
        return Decl(linha=t.linha, col=t.col, tipo=t.tipo, nome=nome, expr=e)

    def expr(self):
        e = self.termo()
        while self.atual.tipo in ("+", "-"):
            op = self.avancar()
            e = BinOp(linha=op.linha, col=op.col, op=op.tipo, esq=e, dir=self.termo())
        return e

    def termo(self):
        e = self.unario()
        while self.atual.tipo in ("*", "/"):
            op = self.avancar()
            e = BinOp(linha=op.linha, col=op.col, op=op.tipo, esq=e, dir=self.unario())
        return e

    def unario(self):
        if self.atual.tipo == "-":
            t = self.avancar()
            return Neg(linha=t.linha, col=t.col, expr=self.unario())
        return self.primario()

    def primario(self):
        t = self.atual
        if t.tipo == "NUM":
            self.avancar()
            e = Num(linha=t.linha, col=t.col, valor=float(t.valor))
        elif t.tipo == "COR":
            self.avancar()
            e = CorLit(linha=t.linha, col=t.col, hex=t.valor.lower())
        elif t.tipo == "ID":
            self.avancar()
            e = Ref(linha=t.linha, col=t.col, nome=t.valor)
        elif t.tipo == "(":
            self.avancar()
            a = self.expr()
            if self.atual.tipo == ",":
                self.avancar()
                b = self.expr()
                self.esperar(")")
                e = PontoLit(linha=t.linha, col=t.col, x=a, y=b)
            else:
                self.esperar(")")
                e = a
        else:
            raise ErroGrafia("sintático", f"esperada uma expressão, encontrado {t.descr()}", t.linha, t.col)
        while self.atual.tipo == ".":
            self.avancar()
            c = self.esperar("ID", "'x' ou 'y'")
            e = Campo(linha=c.linha, col=c.col, base=e, campo=c.valor)
        return e


# ---------------------------------------------------------------- semântico
CORES = {"preto": "#000000", "branco": "#ffffff", "vermelho": "#e63946", "verde": "#2a9d4f",
         "azul": "#3366ff", "amarelo": "#f4d03f", "laranja": "#f28c28", "roxo": "#7b4bb7",
         "cinza": "#888888"}


def area_sinalizada(p1, p2, p3):
    return (p2[0] - p1[0]) * (p3[1] - p1[1]) - (p3[0] - p1[0]) * (p2[1] - p1[1])


def pontos_iguais(p, q, eps=1e-9):
    return abs(p[0] - q[0]) <= eps and abs(p[1] - q[1]) <= eps


def par_paralelo(p1, p2, p3, p4, eps=1e-9):
    """Dois segmentos são paralelos se o produto vetorial é ~0."""
    vx1, vy1 = p2[0] - p1[0], p2[1] - p1[1]
    vx2, vy2 = p4[0] - p3[0], p4[1] - p3[1]
    return abs(vx1 * vy2 - vy1 * vx2) <= eps


class Analisador:
    """Verificação estática: nomes declarados, escopo e tipos."""

    def __init__(self):
        self.escopos = [{n: "cor" for n in CORES}, {}]
        self.n_salvar, self.em_laco = 0, False

    def erro(self, no, msg):
        raise ErroGrafia("semântico", msg, no.linha, no.col)

    def buscar(self, no, nome):
        for esc in reversed(self.escopos):
            if nome in esc:
                return esc[nome]
        self.erro(no, f"nome '{nome}' não foi declarado")

    def declarar(self, no, nome, tipo):
        if nome in self.escopos[-1]:
            self.erro(no, f"'{nome}' já foi declarado neste escopo")
        self.escopos[-1][nome] = tipo

    def tipo(self, e):
        if isinstance(e, Num):
            return "numero"
        if isinstance(e, CorLit):
            return "cor"
        if isinstance(e, Ref):
            return self.buscar(e, e.nome)
        if isinstance(e, Campo):
            tb = self.tipo(e.base)
            if tb != "ponto":
                self.erro(e, f"'.{e.campo}' só existe em ponto, mas o valor é {tb}")
            if e.campo not in ("x", "y"):
                self.erro(e, f"ponto só tem os campos 'x' e 'y', não '{e.campo}'")
            return "numero"
        if isinstance(e, PontoLit):
            for c in (e.x, e.y):
                if self.tipo(c) != "numero":
                    self.erro(c, "as coordenadas de um ponto devem ser numeros")
            return "ponto"
        if isinstance(e, Neg):
            if self.tipo(e.expr) != "numero":
                self.erro(e, "o sinal '-' só vale para numeros")
            return "numero"
        if isinstance(e, BinOp):
            a, b = self.tipo(e.esq), self.tipo(e.dir)
            if a != "numero" or b != "numero":
                self.erro(e, f"operador '{e.op}' exige dois numeros, mas recebeu {a} e {b}")
            return "numero"

    def exigir(self, e, tipo, contexto):
        t = self.tipo(e)
        if t != tipo:
            self.erro(e, f"{contexto} deve ser {tipo}, mas é {t}")

    def analisar(self, prog):
        if prog.tela.largura <= 0 or prog.tela.altura <= 0:
            self.erro(prog.tela, "a tela precisa ter largura e altura maiores que zero")
        self.comandos(prog.comandos)
        if self.n_salvar == 0:
            raise ErroGrafia("semântico", "o programa não tem 'salvar \"arquivo.svg\";'",
                             prog.linha, prog.col)

    def comandos(self, lista):
        for c in lista:
            self.comando(c)

    def comando(self, c):
        if isinstance(c, Decl):
            self.exigir(c.expr, c.tipo, f"o valor de '{c.nome}'")
            self.declarar(c, c.nome, c.tipo)
        elif isinstance(c, DeclQuad):
            self.exigir(c.p1, "ponto", "o canto superior esquerdo")
            self.exigir(c.p2, "ponto", "o canto inferior direito")
            if c.cor is not None:
                self.exigir(c.cor, "cor", "a cor do quadrado")
            self.declarar(c, c.nome, "quadrado")
        elif isinstance(c, DeclCirculo):
            self.exigir(c.centro, "ponto", "o centro do círculo")
            self.exigir(c.raio, "numero", "o raio do círculo")
            if c.cor is not None:
                self.exigir(c.cor, "cor", "a cor do círculo")
            self.declarar(c, c.nome, "circulo")
        elif isinstance(c, DeclTriangulo):
            for i, p in enumerate((c.p1, c.p2, c.p3), 1):
                self.exigir(p, "ponto", f"o vértice {i} do triângulo")
            if c.cor is not None:
                self.exigir(c.cor, "cor", "a cor do triângulo")
            self.declarar(c, c.nome, "triangulo")
        elif isinstance(c, DeclTrapezio):
            for i, p in enumerate((c.p1, c.p2, c.p3, c.p4), 1):
                self.exigir(p, "ponto", f"o vértice {i} do trapézio")
            if c.cor is not None:
                self.exigir(c.cor, "cor", "a cor do trapézio")
            self.declarar(c, c.nome, "trapezio")
        elif isinstance(c, DeclAbstrata):
            if len(c.pontos) < 3:
                self.erro(c, f"a forma abstrata precisa de pelo menos 3 pontos, "
                             f"mas recebeu {len(c.pontos)}")
            for p in c.pontos:
                self.exigir(p, "ponto", "cada ponto da forma abstrata")
            if c.cor is not None:
                self.exigir(c.cor, "cor", "a cor da forma abstrata")
            self.declarar(c, c.nome, "abstrata")
        elif isinstance(c, Desenhar):
            if self.buscar(c, c.nome) not in (
                "quadrado", "circulo", "triangulo", "trapezio", "abstrata"
            ):
                self.erro(c, f"'{c.nome}' não é uma forma desenhável")
        elif isinstance(c, Malha):
            if self.buscar(c, c.nome) != "quadrado":
                self.erro(c, f"'{c.nome}' não é um quadrado")
            self.exigir(c.espaco, "numero", "o espaço da malha")
            self.exigir(c.colunas, "numero", "o número de colunas")
            self.exigir(c.linhas, "numero", "o número de linhas")
        elif isinstance(c, Repetir):
            self.exigir(c.ini, "numero", "o início do repetir")
            self.exigir(c.fim, "numero", "o fim do repetir")
            self.escopos.append({c.var: "numero"})
            antes, self.em_laco = self.em_laco, True
            self.comandos(c.corpo)
            self.em_laco = antes
            self.escopos.pop()
        elif isinstance(c, Salvar):
            if self.em_laco:
                self.erro(c, "'salvar' não pode ficar dentro de 'repetir'")
            self.n_salvar += 1
            if self.n_salvar > 1:
                self.erro(c, "só pode haver um 'salvar' por programa")
        elif isinstance(c, Grade):
            self.exigir(c.espaco_x, "numero", "o espaçamento horizontal da grade")
            self.exigir(c.espaco_y, "numero", "o espaçamento vertical da grade")
            if c.cor is not None:
                self.exigir(c.cor, "cor", "a cor da grade")
            for eixo, v in (("x", c.espaco_x), ("y", c.espaco_y)):
                if isinstance(v, Num) and v.valor <= 0:
                    self.erro(v, f"o espaçamento {eixo} da grade deve ser maior que zero "
                                 f"(recebeu {fmt(v.valor)})")


# ---------------------------------------------------------------- execução
class Executor:
    """Avalia o programa e faz a verificação geométrica."""

    def __init__(self, prog):
        self.W, self.H = prog.tela.largura, prog.tela.altura
        self.prog = prog
        self.escopos = [dict(CORES), {}]
        self.formas, self.saida = [], None

    def erro(self, no, msg):
        raise ErroGrafia("semântico", msg, no.linha, no.col)

    def buscar(self, nome):
        for esc in reversed(self.escopos):
            if nome in esc:
                return esc[nome]

    def ev(self, e):
        if isinstance(e, Num):
            return e.valor
        if isinstance(e, CorLit):
            return e.hex
        if isinstance(e, Ref):
            return self.buscar(e.nome)
        if isinstance(e, Campo):
            p = self.ev(e.base)
            return p[0] if e.campo == "x" else p[1]
        if isinstance(e, PontoLit):
            return (self.ev(e.x), self.ev(e.y))
        if isinstance(e, Neg):
            return -self.ev(e.expr)
        if isinstance(e, BinOp):
            a, b = self.ev(e.esq), self.ev(e.dir)
            if e.op == "+": return a + b
            if e.op == "-": return a - b
            if e.op == "*": return a * b
            if b == 0:
                raise ErroGrafia("execução", "divisão por zero", e.linha, e.col)
            return a / b

    def limites(self, no, x0, y0, x1, y1, rotulo):
        if x0 < 0 or y0 < 0 or x1 > self.W or y1 > self.H:
            self.erro(no, f"{rotulo} ocupa de ({fmt(x0)}, {fmt(y0)}) até ({fmt(x1)}, {fmt(y1)}), "
                          f"mas a tela é {self.W} por {self.H}")

    def executar(self):
        self.bloco(self.prog.comandos)

    def bloco(self, lista):
        for c in lista:
            self.cmd(c)

    def cmd(self, c):
        if isinstance(c, Decl):
            self.escopos[-1][c.nome] = self.ev(c.expr)
        elif isinstance(c, DeclQuad):
            p1, p2 = self.ev(c.p1), self.ev(c.p2)
            if not (p1[0] < p2[0] and p1[1] < p2[1]):
                self.erro(c, f"quadrado '{c.nome}' inválido: o canto superior esquerdo "
                             f"({fmt(p1[0])}, {fmt(p1[1])}) precisa estar acima e à esquerda do "
                             f"canto inferior direito ({fmt(p2[0])}, {fmt(p2[1])})")
            cor = self.ev(c.cor) if c.cor is not None else CORES["preto"]
            self.escopos[-1][c.nome] = {"tipo": "quadrado", "p1": p1, "p2": p2, "cor": cor}
        elif isinstance(c, DeclCirculo):
            centro = self.ev(c.centro)
            raio = self.ev(c.raio)
            if raio <= 0:
                self.erro(c, f"o raio do círculo '{c.nome}' deve ser maior que zero "
                             f"(recebeu {fmt(raio)})")
            cor = self.ev(c.cor) if c.cor is not None else CORES["preto"]
            self.escopos[-1][c.nome] = {"tipo": "circulo", "c": centro, "r": raio, "cor": cor}
        elif isinstance(c, DeclTriangulo):
            p1, p2, p3 = self.ev(c.p1), self.ev(c.p2), self.ev(c.p3)
            if abs(area_sinalizada(p1, p2, p3)) <= 1e-9:
                self.erro(c, f"triângulo '{c.nome}' inválido: os três vértices são colineares")
            cor = self.ev(c.cor) if c.cor is not None else CORES["preto"]
            self.escopos[-1][c.nome] = {"tipo": "triangulo", "pts": [p1, p2, p3], "cor": cor}
        elif isinstance(c, DeclTrapezio):
            p1, p2, p3, p4 = self.ev(c.p1), self.ev(c.p2), self.ev(c.p3), self.ev(c.p4)
            # Trapézio: ao menos um par de lados opostos paralelo.
            # Lados: (p1,p2) e (p3,p4) são opostos; (p2,p3) e (p4,p1) são opostos.
            if not (par_paralelo(p1, p2, p3, p4) or par_paralelo(p2, p3, p4, p1)):
                self.erro(c, f"trapézio '{c.nome}' inválido: nenhum par de lados opostos é paralelo")
            # Área não nula (senão é quadrilátero degenerado)
            if abs(area_sinalizada(p1, p2, p3)) + abs(area_sinalizada(p1, p3, p4)) <= 1e-9:
                self.erro(c, f"trapézio '{c.nome}' inválido: os quatro vértices são colineares")
            cor = self.ev(c.cor) if c.cor is not None else CORES["preto"]
            self.escopos[-1][c.nome] = {"tipo": "trapezio", "pts": [p1, p2, p3, p4], "cor": cor}
        elif isinstance(c, DeclAbstrata):
            pts = [self.ev(p) for p in c.pontos]
            if len(pts) < 3:
                self.erro(c, f"forma abstrata '{c.nome}': precisa de pelo menos 3 pontos, "
                             f"mas recebeu {len(pts)}")
            if not pontos_iguais(pts[0], pts[-1]):
                self.erro(c, f"forma abstrata '{c.nome}': o último ponto "
                             f"({fmt(pts[-1][0])}, {fmt(pts[-1][1])}) precisa ser igual ao primeiro "
                             f"({fmt(pts[0][0])}, {fmt(pts[0][1])})")
            # Remove a duplicata final para guardar só os vértices
            vertices = pts[:-1]
            if len(vertices) < 3:
                self.erro(c, f"forma abstrata '{c.nome}': precisa de pelo menos 3 vértices distintos")
            cor = self.ev(c.cor) if c.cor is not None else CORES["preto"]
            self.escopos[-1][c.nome] = {"tipo": "abstrata", "pts": vertices, "cor": cor}
        elif isinstance(c, Desenhar):
            q = self.buscar(c.nome)
            t = q["tipo"]
            if t == "quadrado":
                (x0, y0), (x1, y1) = q["p1"], q["p2"]
                self.limites(c, x0, y0, x1, y1, f"o quadrado '{c.nome}'")
                self.formas.append(("quadrado", x0, y0, x1 - x0, y1 - y0, q["cor"]))
            elif t == "circulo":
                (cx, cy), r = q["c"], q["r"]
                self.limites(c, cx - r, cy - r, cx + r, cy + r, f"o círculo '{c.nome}'")
                self.formas.append(("circulo", cx, cy, r, q["cor"]))
            elif t in ("triangulo", "trapezio"):
                pts = q["pts"]
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                self.limites(c, min(xs), min(ys), max(xs), max(ys),
                             f"o {t} '{c.nome}'")
                self.formas.append((t, pts, q["cor"]))
            elif t == "abstrata":
                pts = q["pts"]
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                self.limites(c, min(xs), min(ys), max(xs), max(ys),
                             f"a forma abstrata '{c.nome}'")
                self.formas.append(("abstrata", pts, q["cor"]))
        elif isinstance(c, Malha):
            self.malha(c)
        elif isinstance(c, Repetir):
            ini, fim = self.ev(c.ini), self.ev(c.fim)
            if ini != int(ini) or fim != int(fim):
                self.erro(c, "os limites de 'repetir' devem ser inteiros")
            for k in range(int(ini), int(fim) + 1):
                self.escopos.append({c.var: float(k)})
                self.bloco(c.corpo)
                self.escopos.pop()
        elif isinstance(c, Salvar):
            self.saida = c.caminho
        elif isinstance(c, Grade):
            self.grade(c)

    def malha(self, c):
        q = self.buscar(c.nome)
        esp, cols, lins = self.ev(c.espaco), self.ev(c.colunas), self.ev(c.linhas)
        if esp < 0:
            self.erro(c, f"o espaço da malha não pode ser negativo (recebeu {fmt(esp)})")
        if cols != int(cols) or lins != int(lins) or cols < 1 or lins < 1:
            self.erro(c, "colunas e linhas da malha devem ser inteiros maiores que zero")
        cols, lins = int(cols), int(lins)
        (x0, y0), (x1, y1) = q["p1"], q["p2"]
        w, h = x1 - x0, y1 - y0
        self.limites(c, x0, y0, x0 + cols * w + (cols - 1) * esp, y0 + lins * h + (lins - 1) * esp,
                     f"a malha de {cols}x{lins} quadrados")
        for j in range(lins):
            for i in range(cols):
                self.formas.append(("quadrado",
                                    x0 + i * (w + esp), y0 + j * (h + esp), w, h, q["cor"]))

    def grade(self, c):
        ex = self.ev(c.espaco_x)
        ey = self.ev(c.espaco_y)
        if ex <= 0 or ey <= 0:
            self.erro(c, f"o espaçamento da grade deve ser maior que zero "
                         f"(recebeu x={fmt(ex)}, y={fmt(ey)})")
        if ex > self.W or ey > self.H:
            self.erro(c, f"o espaçamento da grade ({fmt(ex)}, {fmt(ey)}) é maior que a tela "
                         f"({self.W} x {self.H}); nenhuma linha seria desenhada")
        cor = self.ev(c.cor) if c.cor is not None else CORES["preto"]
        self.formas.append(("__grade__", ex, ey, cor))


# ---------------------------------------------------------------- saída: SVG
def svg_forma(f):
    tipo = f[0]
    if tipo == "__grade__":
        _, ex, ey, cor = f
        # O SVG da grade é montado fora desta função (precisa de W/H).
        return None
    if tipo == "quadrado":
        _, x, y, w, h, cor = f
        return f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}" fill="{cor}"/>'
    if tipo == "circulo":
        _, cx, cy, r, cor = f
        return f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(r)}" fill="{cor}"/>'
    if tipo in ("triangulo", "trapezio", "abstrata"):
        _, pts, cor = f
        coords = " ".join(f"{fmt(x)},{fmt(y)}" for x, y in pts)
        return f'<polygon points="{coords}" fill="{cor}"/>'
    raise ValueError(f"forma desconhecida: {tipo}")


def gerar_svg(W, H, formas):
    grades = [f for f in formas if f[0] == "__grade__"]
    resto = [f for f in formas if f[0] != "__grade__"]

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         '  <rect width="100%" height="100%" fill="#ffffff"/>']

    # grade primeiro (fundo)
    for _, ex, ey, cor in grades:
        s.append(f'  <g stroke="{cor}" stroke-width="1" stroke-opacity="0.6">')
        x = 0.0
        while x <= W:
            s.append(f'    <line x1="{fmt(x)}" y1="0" x2="{fmt(x)}" y2="{H}"/>')
            x += ex
        y = 0.0
        while y <= H:
            s.append(f'    <line x1="0" y1="{fmt(y)}" x2="{W}" y2="{fmt(y)}"/>')
            y += ey
        s.append("  </g>")

    # formas por cima
    for f in resto:
        s.append("  " + svg_forma(f))

    s.append("</svg>")
    return "\n".join(s) + "\n"


# ---------------------------------------------------------------- saída: prévia
def mostrar_debug(W, H, formas, titulo="Grafia — prévia"):
    """Abre uma janela Tkinter com a renderização e um botão para exportar SVG.

    Tkinter é usado apenas como camada de SAÍDA (enunciado, pág. 12).
    A geometria e a verificação já foram feitas em Executor.
    """
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError:
        print("Tkinter não está disponível neste ambiente; gerando SVG em vez da prévia.",
              file=sys.stderr)
        return False

    root = tk.Tk()
    root.title(titulo)

    c = tk.Canvas(root, width=W, height=H, bg="white",
                  highlightthickness=2, highlightbackground="#333")
    c.pack(padx=12, pady=12)

    # grade primeiro (fundo)
    for f in formas:
        if f[0] == "__grade__":
            _, ex, ey, cor = f
            x = 0.0
            while x <= W:
                c.create_line(x, 0, x, H, fill=cor, width=1)
                x += ex
            y = 0.0
            while y <= H:
                c.create_line(0, y, W, y, fill=cor, width=1)
                y += ey

    # formas por cima
    for f in formas:
        tipo = f[0]
        if tipo == "__grade__":
            continue
        if tipo == "quadrado":
            _, x, y, w, h, cor = f
            c.create_rectangle(x, y, x + w, y + h, fill=cor, outline="")
        elif tipo == "circulo":
            _, cx, cy, r, cor = f
            c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=cor, outline="")
        elif tipo in ("triangulo", "trapezio", "abstrata"):
            _, pts, cor = f
            coords = []
            for x, y in pts:
                coords.extend([x, y])
            c.create_polygon(coords, fill=cor, outline="")

    barra = tk.Frame(root)
    barra.pack(pady=(0, 10))

    def exportar():
        caminho = filedialog.asksaveasfilename(
            defaultextension=".svg",
            filetypes=[("SVG", "*.svg"), ("Todos", "*.*")],
            initialfile="saida.svg",
        )
        if caminho:
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(gerar_svg(W, H, formas))
            print(f"ok: {caminho}")

    tk.Button(barra, text="Salvar SVG…", command=exportar).pack(side=tk.LEFT, padx=4)
    tk.Button(barra, text="Fechar", command=root.destroy).pack(side=tk.LEFT, padx=4)

    root.mainloop()
    return True


# ---------------------------------------------------------------- driver
def compilar(fonte, arquivo="<entrada>", mostrar_arvore=False):
    """Devolve (svg, saida, dados_para_previa)."""
    try:
        prog = Parser(lexer(fonte)).programa()
        if mostrar_arvore:
            print(arvore(prog))
        Analisador().analisar(prog)
        ex = Executor(prog)
        ex.executar()
    except ErroGrafia as e:
        e.arquivo = arquivo
        raise
    return gerar_svg(ex.W, ex.H, ex.formas), ex.saida, (ex.W, ex.H, ex.formas)


def main(argv):
    if len(argv) < 2:
        print("uso: python grafia.py programa.gf [--svg] [--debug] [--arvore] [--sem-salvar]")
        return 2

    caminho = argv[1]
    quer_debug = "--debug" in argv
    quer_svg = "--svg" in argv or not quer_debug
    sem_salvar = "--sem-salvar" in argv

    with open(caminho, encoding="utf-8") as f:
        fonte = f.read()

    try:
        svg, saida, dados = compilar(fonte, caminho, mostrar_arvore="--arvore" in argv)
    except ErroGrafia as e:
        print(e, file=sys.stderr)
        return 1

    if quer_svg and not sem_salvar:
        if not saida:
            print("aviso: programa sem 'salvar'; nada foi gravado", file=sys.stderr)
        else:
            destino = os.path.join(os.path.dirname(os.path.abspath(caminho)), saida)
            with open(destino, "w", encoding="utf-8") as f:
                f.write(svg)
            print(f"ok: {destino}")

    if quer_debug:
        W, H, formas = dados
        mostrar_debug(W, H, formas, titulo=caminho)

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))