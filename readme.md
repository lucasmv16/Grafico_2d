# Grafia

Linguagem de desenho 2D em português. Você declara uma tela, declara formas geométricas e manda desenhá-las. O compilador valida o programa (tipos, escopo e **geometria**) e produz uma imagem SVG ou uma prévia numa janela.

A Grafia é pensada para **ensinar desenho geométrico com programação**, sem a sobrecarga de uma biblioteca gráfica completa. Em vez de `pygame.draw.polygon(tela, cor, [(x1,y1), ...])`, você escreve `triangulo t = (10, 10) (100, 10) (55, 80) cor azul; desenhar t;`.

---

## Índice

- [Requisitos](#requisitos)
- [Como executar](#como-executar)
- [Referência da linguagem](#referência-da-linguagem)
  - [`tela`](#tela)
  - [`numero`, `ponto`, `cor`](#numero-ponto-cor)
  - [`quadrado`](#quadrado)
  - [`circulo`](#circulo)
  - [`triangulo`](#triangulo)
  - [`trapezio`](#trapezio)
  - [`abstrata`](#abstrata)
  - [`desenhar`](#desenhar)
  - [`malha`](#malha)
  - [`grade`](#grade)
  - [`repetir`](#repetir)
  - [`salvar`](#salvar)
- [Exemplos completos](#exemplos-completos)
  - [Exemplo 1 — Dois quadrados](#exemplo-1--dois-quadrados)
  - [Exemplo 2 — Formas geométricas](#exemplo-2--formas-geométricas)
  - [Exemplo 3 — Triângulo retângulo de quadrados](#exemplo-3--triângulo-retângulo-de-quadrados)
- [Debug, SVG ou os dois](#debug-svg-ou-os-dois)
- [Erros comuns](#erros-comuns)
- [Estrutura do projeto](#estrutura-do-projeto)

---

## Requisitos

- Python 3.9 ou superior
- Tkinter (já vem com o Python na maioria das instalações; necessário **apenas** para a prévia em janela)
- Nenhuma dependência externa. Tudo o que o compilador usa está na biblioteca padrão.

Para conferir se o Tkinter está disponível:

```bash
python -c "import tkinter; print('ok')"
```

Se der erro, você ainda consegue gerar SVG normalmente; só não vai conseguir abrir a janela de prévia.

---

## Como executar

O compilador é um único arquivo, `grafico2d.py`. A invocação é:

```bash
python grafico2d.py <arquivo.gf> [opções]
```

| Opção | Efeito |
|---|---|
| *(nenhuma)* | Valida o programa e grava o SVG no mesmo diretório do `.gf` |
| `--svg` | Igual a não passar nada: grava o SVG |
| `--debug` | Abre uma janela com a prévia do desenho |
| `--debug --svg` | Abre a janela **e** grava o SVG |
| `--arvore` | Imprime a árvore sintática no terminal antes de executar |
| `--sem-salvar` | Só valida (útil para rodar os casos negativos dos testes) |

Exemplo rápido:

```bash
python grafico2d.py exemplo_1.gf
# ok: /caminho/para/exemplo_1.svg
```

---

## Referência da linguagem

Todo programa Grafia começa com uma declaração de `tela` e termina com um `salvar`. O resto dos comandos fica no meio, na ordem em que você quer desenhar.

Comentários usam `//` e vão até o fim da linha.

### `tela`

Define o tamanho da área de desenho. É obrigatório e precisa ser o primeiro comando.

```gf
tela 400 por 300;
```

A origem `(0, 0)` fica no **canto superior esquerdo**; o eixo X cresce para a direita e o eixo Y cresce para baixo (igual ao SVG e ao canvas do Tkinter).

---

### `numero`, `ponto`, `cor`

Três tipos de valor que você pode guardar em nomes.

```gf
numero lado = 80;
ponto a = (50, 50);
ponto b = (a.x + lado, a.y + lado);
cor destaque = azul;
```

- `numero`: qualquer valor numérico (inteiro ou decimal). Aceita `+ - * /`.
- `ponto`: par ordenado `(x, y)`. Acesse as coordenadas com `.x` e `.y`.
- `cor`: ou um nome (`preto`, `branco`, `vermelho`, `verde`, `azul`, `amarelo`, `laranja`, `roxo`, `cinza`), ou um hexadecimal `#rrggbb`.

---

### `quadrado`

Um retângulo definido por dois cantos opostos. Na Grafia, todo quadrado é alinhado aos eixos, então o primeiro canto precisa estar acima e à esquerda do segundo.

```gf
quadrado q = de (50, 50) ate (150, 150) cor azul;
desenhar q;
```

A cor é opcional; sem ela, o quadrado é preto.

---

### `circulo`

Um círculo definido por centro e raio.

```gf
circulo c = centro (200, 200) raio 60 cor verde;
desenhar c;
```

O raio precisa ser maior que zero, e o círculo inteiro precisa caber na tela (o compilador verifica isso antes de desenhar).

---

### `triangulo`

Um triângulo definido por três vértices, na ordem que você quiser.

```gf
triangulo t = (100, 50) (200, 50) (150, 150) cor laranja;
desenhar t;
```

Os três pontos **não podem ser colineares**. Se estiverem, o programa é rejeitado na fase semântica.

---

### `trapezio`

Um trapézio definido por quatro vértices. A única condição é que **ao menos um par de lados opostos seja paralelo** — senão é um quadrilátero qualquer e o compilador recusa.

```gf
trapezio tp = (50, 300) (200, 300) (160, 400) (80, 400) cor roxo;
desenhar tp;
```

A ordem dos vértices importa: o primeiro par `(1,2)` é oposto ao par `(3,4)`, e o segundo par `(2,3)` é oposto ao par `(4,1)`.

---

### `abstrata`

Um polígono livre com qualquer número de vértices. **A última coordenada precisa ser igual à primeira**, para fechar a figura. Essa é a regra explícita da forma: o fechamento é responsabilidade de quem escreve, não do compilador.

```gf
abstrata estrela = (200, 50) (230, 150) (330, 150) (250, 210)
                   (280, 310) (200, 250) (120, 310) (150, 210)
                   (70, 150) (170, 150) (200, 50) cor amarelo;
desenhar estrela;
```

Se o último ponto não for igual ao primeiro, o compilador rejeita:

```
erro semântico: forma abstrata 'estrela': o último ponto (...) precisa ser igual ao primeiro (...)
```

---

### `desenhar`

Manda uma forma já declarada para a saída. É o comando que efetivamente desenha; declarar sem desenhar não produz nada.

```gf
quadrado q = de (10, 10) ate (100, 100) cor azul;
desenhar q;
```

---

### `malha`

Repete um quadrado como uma grade de cópias, com espaço entre elas. A forma original vira o molde.

```gf
quadrado q = de (20, 20) ate (70, 70) cor verde;
malha q espaco 10 colunas 5 linhas 5;
```

O compilador verifica que a malha inteira cabe na tela antes de desenhar. Se não couber, o programa é recusado com a posição exata em que o excesso começa.

---

### `grade`

Desenha uma malha quadriculada **de fundo**, cobrindo a tela inteira. Diferente de `malha`, `grade` não depende de nenhuma forma declarada — ela é um pano de fundo. Os dois números são o espaçamento horizontal e o vertical, em pixels.

```gf
grade(20, 20) cor cinza;
```

Também aceita cor nomeada (`cinza`, `azul`, …) ou hexadecimal. A cor é opcional; sem ela, a grade é preta.

Uma restrição importante: **o espaçamento precisa ser maior que zero e menor ou igual à dimensão correspondente da tela**. `grade(0, 10)` é sintaticamente válido, mas gera erro semântico (nenhuma linha seria desenhada).

---

### `repetir`

Laço com contador. `repetir i de 0 ate 6 { ... }` executa o corpo para `i = 0, 1, 2, …, 6`. A variável do laço existe **apenas dentro do bloco** e é do tipo `numero`.

```gf
repetir i de 0 ate 3 {
  numero x = 50 + i * 80;
  quadrado q = de (x, 50) ate (x + 60, 110) cor azul;
  desenhar q;
}
```

Os limites do `repetir` precisam ser inteiros. Não é permitido `salvar` dentro de um `repetir` (o compilador rejeita). Laços podem ser **aninhados** — o corpo de um `repetir` pode conter outro `repetir`.

---

### `salvar`

Grava o resultado num arquivo SVG. É obrigatório: todo programa Grafia precisa ter exatamente um `salvar`, e ele não pode estar dentro de um laço.

```gf
salvar "meu_desenho.svg";
```

O caminho é relativo ao diretório do arquivo `.gf` de entrada.

---

## Exemplos completos

Os três exemplos abaixo cobrem, juntos, todas as construções da linguagem.

### Exemplo 1 — Dois quadrados

**`exemplo_1.gf`**

```gf
// Dois quadrados e uso de pontos e cores
tela 400 por 400;

ponto a = (50, 50);
ponto b = (a.x + 100, a.y + 100);

quadrado q1 = de a ate b cor azul;
desenhar q1;

quadrado q2 = de (200, 200) ate (b.x * 2 + 50, 350) cor #e63946;
desenhar q2;

salvar "exemplo_1.svg";
```

**O que ele ensina:** declaração de `ponto`, uso de `.x` / `.y`, declaração de `quadrado` a partir de pontos nomeados ou literais, e cor nomeada vs. cor hexadecimal.

**Para executar:**

```bash
python grafico2d.py exemplo_1.gf
```

Saída esperada: arquivo `exemplo_1.svg` com dois quadrados, um azul e outro vermelho.

---

### Exemplo 2 — Formas geométricas

**`exemplo_2.gf`**

```gf
// As formas não retangulares da linguagem
tela 600 por 600;

grade(50, 50) cor cinza;

circulo c = centro (120, 120) raio 60 cor azul;
desenhar c;

triangulo t = (280, 40) (450, 40) (365, 200) cor verde;
desenhar t;

trapezio tp = (40, 320) (220, 320) (180, 480) (80, 480) cor laranja;
desenhar tp;

abstrata pentagono = (400, 320) (540, 320) (580, 440) (470, 520) (360, 440) (400, 320) cor roxo;
desenhar pentagono;

salvar "exemplo_2.svg";
```

**O que ele ensina:** `grade` de fundo, `circulo`, `triangulo`, `trapezio` e `abstrata` (com o fechamento explícito repetindo o primeiro ponto no fim).

**Para executar:**

```bash
python grafico2d.py exemplo_2.gf
```

Saída esperada: arquivo `exemplo_2.svg` com uma grade cinza ao fundo e quatro formas coloridas por cima.

**Variante para debug:** `python grafico2d.py exemplo_2.gf --debug`

---

### Exemplo 3 — Triângulo retângulo de quadrados

**`exemplo_3.gf`**

```gf
// Triângulo retângulo de quadrados: ponta em cima, base embaixo
tela 500 por 500;

numero passo   = 60;   // distância entre colunas e entre linhas
numero lado    = 50;   // tamanho do quadrado
numero margem  = 20;   // distância da borda esquerda e do topo
numero andares = 6;    // número de linhas (1 quadrado na primeira, 6 na última)

repetir i de 0 ate andares - 1 {
  numero y     = margem + i * passo;
  numero n     = i + 1;               // quantos quadrados nesta linha
  numero x_ini = margem;              // todas as linhas começam na mesma coluna

  repetir j de 0 ate n - 1 {
    numero x = x_ini + j * passo;
    quadrado q = de (x, y) ate (x + lado, y + lado) cor azul;
    desenhar q;
  }
}

salvar "exemplo_3.svg";
```

**O que ele ensina:** dois `repetir` **aninhados** — o externo percorre os andares (de cima para baixo) e o interno percorre as colunas daquele andar. A quantidade de quadrados em cada linha é calculada a partir do andar (`n = i + 1`), o que produz o triângulo retângulo. Cada iteração dos dois laços abre um escopo novo, então `q`, `x`, `y` e `n` são redeclarados a cada passo — o que seria erro em escopo único, mas aqui é válido.

**Para executar:**

```bash
python grafico2d.py exemplo_3.gf
```

Saída esperada: arquivo `exemplo_3.svg` com 21 quadrados azuis (1 + 2 + 3 + 4 + 5 + 6) formando um triângulo retângulo com a ponta em cima e a base embaixo.

**Variante para debug:** `python grafico2d.py exemplo_3.gf --debug --svg`

---

## Debug, SVG ou os dois

A Grafia tem dois modos de saída, que podem ser combinados.

### Só SVG (padrão)

```bash
python grafico2d.py exemplo_1.gf
```

O compilador valida o programa e grava o SVG no mesmo diretório do `.gf`, com o nome que estiver no `salvar`. O terminal mostra:

```
ok: /caminho/para/exemplo_1.svg
```

### Só debug (janela)

```bash
python grafico2d.py exemplo_1.gf --debug
```

Abre uma janela com:

- a prévia do desenho, com uma borda escura em volta marcando os limites da tela;
- dois botões: **Salvar SVG…** (abre uma caixa de diálogo para escolher onde salvar) e **Fechar**.

Nesse modo, **nada é gravado automaticamente**: o SVG só existe se você clicar em "Salvar SVG…".

### Debug e SVG juntos

```bash
python grafico2d.py exemplo_1.gf --debug --svg
```

Faz as duas coisas: abre a janela **e** grava o SVG no caminho do `salvar`. O terminal mostra o caminho do arquivo gerado, e a janela fica aberta até você clicar em "Fechar".

### Só validar (sem saída nenhuma)

```bash
python grafico2d.py canto_invertido.gf --sem-salvar
```

Útil para rodar programas que **devem** falhar e confirmar que o compilador os rejeita sem gerar arquivo. A saída é o erro no `stderr`:

```
canto_invertido.gf:4:15: erro semântico: quadrado 'q' inválido: o canto superior esquerdo (150, 150) precisa estar acima e à esquerda do canto inferior direito (100, 100)
```

### Ver a árvore sintática

```bash
python grafico2d.py exemplo_1.gf --arvore
```

Imprime a AST formatada antes de executar. Bom para inspecionar o parser durante o desenvolvimento.

---

## Erros comuns

| Mensagem (resumida) | Causa |
|---|---|
| `o programa deve começar com 'tela LARGURA por ALTURA;'` | Falta a declaração de `tela`, ou o arquivo está vazio. |
| `caractere inesperado` | Caractere fora do alfabeto da linguagem. |
| `nome 'x' não foi declarado` | Uso de variável antes da declaração, ou fora do escopo. |
| `'.x' só existe em ponto, mas o valor é numero` | Tentativa de acessar coordenada em algo que não é ponto. |
| `operador '+' exige dois numeros` | Soma de ponto com número, por exemplo. |
| `quadrado 'q' inválido: o canto superior esquerdo ... precisa estar acima e à esquerda` | Os dois cantos do quadrado estão invertidos. |
| `triângulo 't' inválido: os três vértices são colineares` | Os três pontos do triângulo estão na mesma reta. |
| `trapézio 'tp' inválido: nenhum par de lados opostos é paralelo` | O quadrilátero não é trapézio de verdade. |
| `forma abstrata 'a': o último ponto (...) precisa ser igual ao primeiro (...)` | Falta repetir o primeiro ponto no fim da forma. |
| `o raio do círculo 'c' deve ser maior que zero` | Raio zero ou negativo. |
| `o círculo 'c' ocupa de (...) até (...), mas a tela é ...` | A forma não cabe na tela. |
| `o espaçamento da grade deve ser maior que zero` | `grade(0, ...)` ou negativo. |
| `o espaço da malha não pode ser negativo` | Espaçamento negativo na `malha`. |
| `'salvar' não pode ficar dentro de 'repetir'` | Mover o `salvar` para fora do laço. |
| `só pode haver um 'salvar' por programa` | Remover o `salvar` duplicado. |
| `o programa não tem 'salvar "arquivo.svg";'` | Adicionar um `salvar` no fim. |

Todas as mensagens têm o formato `arquivo:linha:coluna: erro <fase>: <descrição>`, o que permite localizar o problema exato no `.gf`.

---

## Estrutura do projeto

```
.
├── grafico2d.py              # o compilador (lexer, parser, semântica, executor, saída)
├── README.md                 # este arquivo
├── exemplo_1.gf              # exemplos didáticos
├── exemplo_2.gf
├── exemplo_3.gf
└── docs/
    └── especificacao.md      # especificação formal da linguagem
```

O compilador é um único arquivo, organizado em seções separadas por comentários: `léxico`, `AST`, `sintático`, `semântico`, `execução`, `saída: SVG`, `saída: prévia` e `driver`. Cada seção corresponde a uma fase do pipeline.

---

**Para reproduzir tudo:**

```bash
# 1. os três exemplos geram SVG
python grafico2d.py exemplo_1.gf
python grafico2d.py exemplo_2.gf
python grafico2d.py exemplo_3.gf

# 2. um exemplo com a janela de prévia
python grafico2d.py exemplo_2.gf --debug

# 3. dois exemplos que devem ser rejeitados
python grafico2d.py canto_invertido.gf --sem-salvar   # quadrado invertido
python grafico2d.py tipos.gf --sem-salvar             # soma de ponto com numero
```