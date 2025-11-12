CREATE TABLE eletronicos (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(500),
    imagem VARCHAR(500),
    descricao TEXT
);


CREATE TABLE usuario (
    email VARCHAR(100) PRIMARY KEY,
    senha VARCHAR(100)
)

CREATE TABLE marcas (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(100)
)

CREATE TABLE estoque (
    id SERIAL PRIMARY KEY,
    qtde_entrada INTEGER,
    qtde_saida INTEGER
)

INSERT INTO estoque (eletronico_id, entrada, saida) VALUES (1, 10, 0);


INSERT INTO marcas (nome) VALUES
('Apple'),
('Samsung'),
('Sony'),
('LG'),
('Motorola');

INSERT INTO usuario (email, senha) VALUES
('raul@gmail.com', 'raul123'),
('vitinho@gmail.com', 'vitinho123'),
('moises@gmail.com', 'moises123'),
('nicolas@gmail.com', 'nicolas123'),
('miguel@gmail.com', 'miguel123');

INSERT INTO eletronicos (nome, imagem, descricao) VALUES
('Capinha Iphone 8', 'https://m.media-amazon.com/images/I/71nlKnKaE2L.jpg', 'Capinha protetora verde para Iphone 8.'),
('Carregador Iphone', 'https://cdn.awsli.com.br/600x700/1672/1672232/produto/167169731/2ac0ac63c4.jpg', 'Carregador original para Iphone.'),
('Fone de Ouvido', 'https://down-br.img.susercontent.com/file/br-11134207-7r98o-m3z09t8w9fedc1', 'Fone de ouvido sem fio com tela e cancelamento de ruído.'),
('Smartwatch', 'https://images.tcdn.com.br/img/img_prod/1087072/relogio_smartwatch_x_watch_preto_com_alexa_1460_1_acdfd0a488affed854938b88c640670c.jpg', 'Smartwatch com diversas funcionalidades.'),
('Tablet Samsung', 'https://gazin-images.gazin.com.br/cNBvTxoXDdo6uT5Wqw3FkJ4nzl8=/1920x/filters:format(webp):quality(75)/https://gazin-marketplace.s3.amazonaws.com/midias/imagens/2024/07/tablet-samsung-galaxy-tab-s6-lite-104-64gb-4gb-android-14-sm-p620nzadzto-112407032345.jpg', 'Tablet Samsung Galaxy Tab A 10.1 polegadas.');

DELETE FROM eletronicos;

SELECT * FROM eletronicos;

SELECT nome, descricao FROM eletronicos WHERE id = 1;

DELETE FROM eletronicos WHERE id = 1;

DELETE FROM eletronicos;


CREATE TABLE IF NOT EXISTS estoque (
  id SERIAL PRIMARY KEY,
  eletronico_id INTEGER REFERENCES eletronicos(id),
  qtde_entrada INTEGER DEFAULT 0,
  qtde_saida INTEGER DEFAULT 0,
  data TIMESTAMP DEFAULT now()
);

INSERT INTO estoque (eletronico_id, qtde_entrada, qtde_saida) VALUES (1, 10, 0);
INSERT INTO estoque (eletronico_id, qtde_entrada, qtde_saida) VALUES (1, 0, 2);
INSERT INTO estoque (eletronico_id, qtde_entrada, qtde_saida) VALUES (2, 25, 0);

SELECT e.id, e.nome, COALESCE(SUM(s.qtde_entrada),0) AS entrada, COALESCE(SUM(s.qtde_saida),0) AS saida
FROM eletronicos e
LEFT JOIN estoque s ON s.eletronico_id = e.id
GROUP BY e.id, e.nome
ORDER BY e.id;  
