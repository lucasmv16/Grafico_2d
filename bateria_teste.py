#!/usr/bin/env python3
"""
Bateria de testes da verificacao semantica da Grafico 2D.
Produz a Tabela I do artigo (detectados, escaparam, falsos positivos).

Classificacao por sufixo do nome do arquivo (robusto contra comentarios
ambiguos). Arquivos cujo nome comeca com "controle" vao para a categoria
"controle".
"""
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
COMPILADOR = BASE / "grafico2d.py"
PASTA_BATERIA = BASE / "bateria"

CATEGORIAS = ["tipo", "escopo", "geometrico", "limite", "expressao"]

# Mapa sufixo -> categoria. O sufixo e o nome do arquivo sem o prefixo
# numerico (ex.: "01_ponto_mais_numero.gf" -> "ponto_mais_numero").
MAPA_SUFIXO = {
    # tipo
    "ponto_mais_numero": "tipo",
    "cor_em_aritmetica": "tipo",
    "campo_x_em_numero": "tipo",
    "campo_y_em_cor": "tipo",
    "ponto_vezes_numero": "tipo",
    # escopo
    "nao_declarado": "escopo",
    "redeclaracao": "escopo",
    "salvar_em_laco": "escopo",
    "dois_salvar": "escopo",
    "variavel_fora_do_laco": "escopo",
    # geometrico
    "quadrado_invertido": "geometrico",
    "triangulo_colinear": "geometrico",
    "trapezio_sem_paralelo": "geometrico",
    "abstrata_aberta": "geometrico",
    "raio_negativo": "geometrico",
    "raio_zero": "geometrico",
    # limite
    "forma_fora_da_tela": "limite",
    "malha_nao_cabe": "limite",
    "grade_maior_que_tela": "limite",
    "circulo_fora": "limite",
    # expressao
    "divisao_por_zero": "expressao",
    "soma_texto": "expressao",
    "multiplicacao_cor": "expressao",
    "subtracao_ponto": "expressao",
    "divisao_por_ponto": "expressao",
}


def classificar(caminho: Path):
    """Classifica pelo sufixo do nome. Ex.: '01_ponto_mais_numero.gf' -> 'tipo'."""
    stem = caminho.stem  # sem '.gf'
    # remove prefixo numerico: "01_..." -> "..."
    partes = stem.split("_", 1)
    if len(partes) == 2 and partes[0].isdigit():
        sufixo = partes[1]
    else:
        sufixo = stem
    return MAPA_SUFIXO.get(sufixo, "desconhecido")


def descobrir_arquivos():
    """Varre bateria/ recursivamente e devolve {categoria: [caminhos]}."""
    if not PASTA_BATERIA.exists():
        return {}
    por_cat = {c: [] for c in CATEGORIAS}
    por_cat["controle"] = []
    por_cat["desconhecido"] = []

    for gf in sorted(PASTA_BATERIA.rglob("*.gf")):
        if gf.name.lower().startswith("controle"):
            por_cat["controle"].append(gf)
            continue
        cat = classificar(gf)
        por_cat[cat].append(gf)
    return por_cat


def rodar(arquivo: Path):
    """Roda o compilador com --sem-salvar. Devolve (rejeitou, mensagem)."""
    resultado = subprocess.run(
        [sys.executable, str(COMPILADOR), str(arquivo), "--sem-salvar"],
        capture_output=True,
        text=True,
    )
    rejeitou = resultado.returncode != 0
    mensagem = (resultado.stderr or resultado.stdout).strip()
    return rejeitou, mensagem


def sanidade(por_cat):
    erros = []
    if not COMPILADOR.exists():
        erros.append(f"compilador nao encontrado em {COMPILADOR}")
    if not PASTA_BATERIA.exists():
        erros.append(f"pasta da bateria ausente: {PASTA_BATERIA}")
    for cat in CATEGORIAS + ["controle"]:
        if not por_cat.get(cat):
            erros.append(f"nenhum .gf classificado como '{cat}'")
    if por_cat.get("desconhecido"):
        erros.append(
            f"{len(por_cat['desconhecido'])} arquivo(s) nao classificados: "
            + ", ".join(p.name for p in por_cat["desconhecido"][:5])
            + (" ..." if len(por_cat["desconhecido"]) > 5 else "")
        )
    if erros:
        print("ERRO DE CONFIGURACAO:", file=sys.stderr)
        for e in erros:
            print(f"  - {e}", file=sys.stderr)
        return False
    return True


def main():
    por_cat = descobrir_arquivos()
    if not sanidade(por_cat):
        return 2

    print(f"Compilador: {COMPILADOR}")
    print(f"Bateria:    {PASTA_BATERIA}")
    print()

    # 1. Programas com erro
    print("=" * 78)
    print("PROGRAMAS COM ERRO (esperado: REJEITAR)")
    print("=" * 78)
    print(f"{'Categoria':<14} {'Arquivo':<40} {'Resultado':<12} {'OK?'}")
    print("-" * 78)

    stats = {}
    for cat in CATEGORIAS:
        arquivos = por_cat[cat]
        detectados = escaparam = 0
        for arq in arquivos:
            rejeitou, msg = rodar(arq)
            if rejeitou:
                detectados += 1
                status, ok = "REJEITOU", "OK"
            else:
                escaparam += 1
                status, ok = "ACEITOU", "FALHA"
            print(f"{cat:<14} {arq.name:<40} {status:<12} {ok}")
            if not rejeitou:
                print(f"{'':<14}   ^^^ ESCAPOU: {msg[:60]}")
        stats[cat] = {"total": len(arquivos), "detectados": detectados, "escaparam": escaparam}

    # 2. Programas de controle
    print()
    print("=" * 78)
    print("PROGRAMAS DE CONTROLE (esperado: ACEITAR)")
    print("=" * 78)
    print(f"{'Arquivo':<40} {'Resultado':<12} {'OK?'}")
    print("-" * 78)

    arquivos_ctrl = por_cat["controle"]
    falsos_positivos = 0
    for arq in arquivos_ctrl:
        rejeitou, msg = rodar(arq)
        if rejeitou:
            falsos_positivos += 1
            status, ok = "REJEITOU", "FALHA"
        else:
            status, ok = "ACEITOU", "OK"
        print(f"{arq.name:<40} {status:<12} {ok}")
        if rejeitou:
            print(f"  ^^^ FALSO POSITIVO: {msg[:60]}")

    # 3. Tabela I
    print()
    print("=" * 78)
    print("TABELA I — RESUMO (cole isso no artigo)")
    print("=" * 78)
    print(f"| {'Categoria':<12} | {'Prog.':<5} | {'Detect.':<7} | {'Escap.':<6} |")
    print(f"|{'-'*14}|{'-'*7}|{'-'*9}|{'-'*8}|")

    total_prog = total_det = total_esc = 0
    for cat in CATEGORIAS:
        d = stats[cat]
        print(f"| {cat.capitalize():<12} | {d['total']:<5} | {d['detectados']:<7} | {d['escaparam']:<6} |")
        total_prog += d["total"]
        total_det += d["detectados"]
        total_esc += d["escaparam"]

    print(f"|{'-'*14}|{'-'*7}|{'-'*9}|{'-'*8}|")
    print(f"| {'Total':<12} | {total_prog:<5} | {total_det:<7} | {total_esc:<6} |")
    print()
    print(f"Falsos positivos (de {len(arquivos_ctrl)} controles): {falsos_positivos}")
    print()

    if total_esc == 0 and falsos_positivos == 0:
        print("VEREDITO: 100% dos erros detectados, 0 falsos positivos.")
        return 0
    print(f"VEREDITO: {total_esc} erro(s) escapou/escaparam, "
          f"{falsos_positivos} falso(s) positivo(s).")
    return 1


if __name__ == "__main__":
    sys.exit(main())