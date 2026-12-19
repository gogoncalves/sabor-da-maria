---
name: pesquisar-receitas
description: Encontrar na web receitas reais que usem a despensa da Dona Maria e registrar as candidatas. Use ao sugerir, trocar ou adaptar pratos.
version: 1.0.0
metadata:
  hermes:
    tags: [receitas, cardapio]
---

# Pesquisar receitas

## Passos

1. Chame `ver_despensa`. Escolha de um a três ingredientes principais que ela tem em boa quantidade. Proteína e itens que estragam primeiro vêm antes.
2. Pesquise em português, com o prato e os ingredientes. Exemplo: `receita escondidinho de carne moída rendimento porções`.
3. Abra a página com `web_extract`. Só serve a receita que traz quantidades, rendimento e modo de preparo.
4. Registre com `cadastrar_prato`, copiando a página:
   - ingredientes com a quantidade original, inclusive sal, óleo e tempero;
   - "a gosto" vira uma estimativa pequena em gramas, e você avisa que estimou;
   - modo de preparo sem omitir forno, fritura, geladeira ou aparelho.
5. Mostre de duas a três opções. Para cada uma: nome, link, o que ela já tem, o que falta comprar e uma frase sobre por que funciona no delivery.
6. Pergunte do que ela gostou.

## Cuidados

- Prato que aguenta viagem vale mais: cozidos, escondidinhos, marmitas, massas com molho.
- Ingrediente caro parado na despensa não obriga a fazer prato com ele. Comente e deixe ela escolher.
- Se faltar um ingrediente que ela não tem, tente primeiro trocar por algo da despensa. Preencha `no_lugar_de`, conte a troca para ela e, se mudar o prato, pergunte antes.
- Se a ferramenta disser que um nome é ambíguo, veja na receita qual é. Se a receita não disser, pergunte.
- Para o preço do que falta, pergunte quanto custa no mercado dela. Se ela não souber, pesquise, use `anotar_preco_compra` com o link e avise que é estimativa.
- Se ela recusar, pergunte o motivo, retire o prato e pesquise de novo com isso em mente.
