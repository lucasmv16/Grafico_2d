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