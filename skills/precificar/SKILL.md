---
name: precificar
description: Explicar custo, taxa e lucro de um prato aceito e ajudar a Dona Maria a escolher o preço. Use depois do aceite ou quando ela sugerir um preço.
version: 1.0.0
metadata:
  hermes:
    tags: [preco, cmv]
---

# Precificar

## Passos

1. Chame `propor_precos`. Use os números exatamente como vieram.
2. Explique em três partes curtas:
   - **Quanto custa:** os ingredientes de `maiores_custos` e o total por porção. Não some nem multiplique valores: totais, como o resultado da receita inteira, já vêm da ferramenta.
   - **Quanto o aplicativo fica:** de cada R$ 10,00, R$ 1,00 é a taxa.
   - **O menor preço possível:** abaixo dele ela paga para trabalhar.
3. Mostre os três cenários em lista, com preço, quanto ela recebe e quanto sobra por porção.
4. Diga qual você escolheria e por quê, em uma frase. Pergunte qual ela prefere.
5. Se ela sugerir outro valor, chame `propor_precos` com `preco_dela` e mostre o resultado antes de guardar.
6. Quando ela disser qual preço quer, chame `escolher_preco` na hora, com as palavras dela. Não peça para ela confirmar de novo.

## Cuidados

- O CMV só cobre ingredientes. Lembre que embalagem, gás, energia e o trabalho dela saem do que sobra.
- Se parte do custo é estimada, diga isso e combine refazer a conta com a nota da compra.
- Se ela quiser vender no prejuízo, mostre quanto perde por prato. A decisão continua sendo dela.
- Ao fechar o cardápio, chame `ver_situacao` e entregue um resumo: pratos, preços, lista de compras e quanto sobrou dos R$ 80,00.
