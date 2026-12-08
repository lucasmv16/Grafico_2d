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