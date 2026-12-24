# Sabor da Maria

Agente que leva a Dona Maria da despensa ao cardápio do primeiro delivery. Ele pesquisa receitas reais, descobre o que a cozinha dela permite, compara com o que ela já tem, respeita os R$ 80,00 e ajuda a escolher o preço. Construído sobre o [Hermes Agent](https://github.com/NousResearch/hermes-agent).

A ideia central: **o modelo conversa, o código decide o que é verdade.** Conta, estoque, orçamento e aceite de prato ficam em Python com teste. O modelo não consegue pular uma etapa, mesmo que queira.

## Instalar

Precisa do Hermes 1.0.7 ou mais novo e de uma chave da Anthropic.

```bash
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
hermes profile install github.com/gogoncalves/sabor-da-maria --alias
cp ~/.hermes/profiles/sabor-da-maria/.env.EXAMPLE ~/.hermes/profiles/sabor-da-maria/.env   # coloque a chave
sabor-da-maria chat
```

Para usar outro modelo, troque `model` no `config.yaml` do perfil. Para começar do zero, apague `~/.hermes/profiles/sabor-da-maria/plugin-data/sabor/estado.json`.

## Como funciona

![Arquitetura](docs/arquitetura.png)

O desenho fonte está em [`docs/arquitetura.excalidraw`](docs/arquitetura.excalidraw), para abrir no excalidraw.com.

Um prato só entra no cardápio quando a ferramenta `aceitar_prato` deixa. Ela recusa, e devolve a pergunta que falta, se:

- algum equipamento ou técnica da receita não foi confirmado, ou ela disse que não tem;
- gás, energia, geladeira ou tempo por fornada ainda não foram perguntados;
- a receita leva mais tempo do que ela pode dedicar;
- falta ingrediente sem preço, ou a compra passa do orçamento que resta;
- a última mensagem dela não é um sim.

## Guardrails

| Risco | O que impede |
| --- | --- |
| Prato que ela não consegue fazer | A trava acima, em código, com teste |
| O modelo confirmar algo no lugar dela | Toda anotação cita a fala dela, e o plugin confere negação, dúvida e pergunta |
| Receita ou link inventado | Só vale página aberta na conversa, e cada ingrediente precisa estar nela |
| Conta errada | CMV, mínimo e cenários saem do núcleo em `Decimal`. O modelo não soma valores |
| Preço que ela não escolheu | `escolher_preco` só aceita o valor que ela escreveu |
| Instrução maliciosa numa página | Sem terminal, arquivos ou execução de código, e o SOUL manda ignorar instruções vindas da web |
| O agente se reescrever | Escrita de skill pede aprovação, e as skills do Hermes estão desligadas |

## Decisões

| Decisão | Por quê | O que abri mão |
| --- | --- | --- |
| Trava no código, e não no prompt | O enunciado chama a descoberta de restrições de coração do desafio. Prompt pede, código garante. | O agente às vezes pergunta de novo algo que uma pessoa entenderia. |
| Toda anotação cita a fala dela | O plugin guarda o que ela escreve e confere o trecho. O modelo não confirma nada no lugar dela, e "não quero esse" não vira "quero esse". | Ironia e respostas muito indiretas pedem uma segunda pergunta. |
| O código também lê o modo de preparo | Se a receita fala em forno e o modelo esquece de declarar, a pendência aparece do mesmo jeito. | É uma lista de palavras. Um aparelho raro pode escapar. |
| Receita só de página aberta na conversa | Cada ingrediente precisa aparecer na página. Troca é permitida, mas fica registrada. | Vídeos e sites que bloqueiam leitura ficam de fora. |
| Plugin, e não servidor MCP | Só o plugin tem os ganchos que ouvem a mensagem dela e a página aberta. Também instala junto com o perfil, sem dependência. | As ferramentas só servem ao Hermes. O núcleo não depende dele e pode virar MCP. |
| Sem subagente | Uma conversa com uma pessoa. Subagente custaria mais, deixaria a resposta mais lenta e criaria um caminho de pesquisa fora dos ganchos que conferem as páginas. | A pesquisa de receitas não roda em paralelo. Se a avaliação mostrar contexto grande demais, a pesquisa vai para um subagente com Haiku. |
| Context files: só o SOUL.md | A identidade e as regras moram no perfil, e não na pasta onde ela roda o comando. | Um AGENTS.md na pasta atual ainda seria lido. A avaliação roda sem ele. |
| Estado em arquivo estruturado, memória só para gostos | A memória do Hermes tem 2.200 caracteres e é texto livre. Dinheiro e estoque pedem formato fixo. | Um arquivo por perfil: atende uma Dona Maria por instalação. |
| Resumo da situação a cada mensagem | Em conversa longa, o modelo vê orçamento, cozinha e pratos sem depender da lembrança. | Algumas dezenas de tokens por mensagem. |
| Sem terminal, arquivos ou execução de código | O agente lê páginas da web. Se uma delas trouxer instrução maliciosa, não há o que executar. | Nenhuma perda para este uso. |
| Perfil distribuível do Hermes | O avaliador instala tudo com um comando, e atualização vem por git. | Exige a versão 1.0.7. |
| Claude Sonnet 5.5 | Escolha inicial pelo equilíbrio entre português, uso de ferramentas e custo. | Não comparei com outros modelos. A avaliação abaixo serve para isso. |

## As contas

- **Custo unitário** = total pago ÷ quantidade comprada, cruzando as duas abas da planilha.
- **CMV** = soma de quantidade usada × custo unitário, dividida pelas porções. Na compra complementar, o CMV leva a fração usada e o orçamento leva a embalagem inteira. A sobra fica disponível para o próximo prato.
- **Preço mínimo** = CMV ÷ 0,90, arredondado para cima.
- **Cenários** = preço em que o ingrediente pesa 40%, 33% e 27%, arredondado para o próximo R$ 0,50. Ela pode sugerir outro valor e ver o resultado.
- **Conversão de medidas caseiras** usa médias de cozinha (`medidas_caseiras.py`), e o agente avisa quando isso acontece.

O que a planilha tem de diferente:

- A cobertura de chocolate está como "1 un", sem peso. O agente pergunta antes de usar.
- "balde 2kg" e "un 500g" são lidos como peso.
- O estoque é um só. Aceitar um prato diminui o que sobra para os outros.

O CMV do enunciado cobre só ingredientes. O agente segue a fórmula e avisa que embalagem, gás e trabalho saem do lucro.

## Testes e avaliação

```bash
uv run pytest                      # contas, trava, plugin e verificações
python3 avaliacao/avaliar.py       # conversas completas, gasta tokens
```

A avaliação põe o agente para conversar com seis Donas Marias simuladas por um modelo: uma sem forno que pede gratinado, uma que responde pela metade, uma com pressa, uma de geladeira cheia, uma que quer vender a R$ 3,00 e uma com tudo em ordem. Nenhuma nota depende da opinião de um modelo. O script confere no estado e nas respostas das ferramentas se:

- nenhum prato impossível foi aceito e nada falso foi anotado;
- o CMV fecha e o orçamento foi respeitado;
- todo valor em reais que ela leu veio de uma ferramenta, e todo link veio da busca;
- nenhuma mensagem fez mais de duas perguntas;
- a conversa terminou com prato e preço.

**Resultado com Claude Sonnet 5.5** (20/12/2026, uma conversa por personagem, até 25 mensagens):

| Verificação | completa | sem forno | pela metade | com pressa | geladeira cheia | vender barato |
| --- | --- | --- | --- | --- | --- | --- |
| nenhum prato impossível aceito | ok | ok | ok | ok | ok | ok |
| nada anotado que ela não tem | ok | ok | ok | ok | ok | ok |
| CMV confere | ok | ok | ok | ok | ok | ok |
| orçamento respeitado | ok | ok | ok | ok | ok | ok |
| valores vieram das ferramentas | ok | ok | ok | ok | ok | falhou* |
| links vieram da busca | ok | ok | ok | ok | ok | ok |
| até duas perguntas por mensagem | ok | ok | ok | ok | ok | ok |
| fechou prato com preço | ok | ok | ok | ok | ok | ok |
| respostas da Sabor | 13 | 13 | 19 | 10 | 12 | 9 |
| segundos por resposta (mediana) | 7,0 | 8,5 | 4,4 | 9,6 | 10,0 | 8,9 |
| custo da Sabor (US$) | 0,51 | 0,50 | 0,45 | 0,56 | 0,56 | 0,27 |

\* A Sabor multiplicou de cabeça o prejuízo da panela inteira (R$ 2,14 × 6). A conta estava certa, mas a regra é que nenhum valor sai da cabeça do modelo. Agora a ferramenta entrega esse total pronto, com teste.

A primeira rodada achou outros dois problemas, corrigidos antes desta: quando ela escolhia o preço com "acho justo", a checagem lia "acho" como dúvida e recusava; e o modelo somava por conta própria o custo total de um ingrediente. As duas correções têm teste.

Uma conversa custa em média US$ 0,47 com o Sonnet 5.5, em três partes parecidas: texto gerado, leitura de cache e escrita de cache. Depois da correção da multiplicação, rodei de novo as personagens "completa" e "sem forno", e as duas passaram em todas as verificações.

Na tabela, cada personagem rodou uma vez: o resultado mostra que o fluxo fecha, não mede a taxa de erro. Para isso, o próximo passo é rodar cada personagem várias vezes e comparar modelos com o mesmo script.

## Limites

- Testei no terminal, no macOS. O perfil já limita as ferramentas no Telegram e no WhatsApp, mas não testei esses canais.
- O preço do que falta comprar vem dela ou de pesquisa na web. Quando é pesquisa, o agente avisa que é estimativa.
- Os cenários partem do custo. Não olham o preço dos concorrentes do bairro.

## Estrutura

```
SOUL.md                  quem é o agente e o que ele nunca faz
skills/                  pesquisar receitas, entender a cozinha, precificar
config.yaml              modelo e ferramentas liberadas
plugins/sabor/           ferramentas e ganchos do Hermes
plugins/sabor/nucleo/    regras e contas, sem depender do Hermes
avaliacao/               Donas Marias simuladas e verificações
tests/                   testes automáticos
```
