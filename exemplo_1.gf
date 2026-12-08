// Dois quadrados e uso de pontos e cores
tela 400 por 400;

ponto a = (50, 50);
ponto b = (a.x + 100, a.y + 100);

quadrado q1 = de a ate b cor azul;
desenhar q1;

quadrado q2 = de (200, 200) ate (b.x * 2 + 50, 350) cor #e63946;
desenhar q2;

salvar "exemplo_1.svg";