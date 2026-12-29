# DataPilot

Painel de vendas em Python que também conversa: você pergunta em português e um agente de IA responde com as métricas calculadas pelo código.

**O Python calcula, a IA só explica.** O modelo escolhe qual função chamar e recebe o resultado pronto.

## O que faz

- **Painel:** receita total, pedidos, ticket médio, clientes únicos, unidades vendidas, taxa de cancelamento, receita por mês e top 5 cidades por receita, com filtro por categoria.
- **Conversa:** perguntas em português, com a indicação das ferramentas usadas em cada resposta.

## Demonstração

### Painel
![Painel de vendas sem filtro](docs/painel.png)

### Filtro por categoria
![Painel filtrado por Móveis](docs/painel-moveis.png)

### Receita por mês
![Gráfico de receita mensal](docs/receita-mensal.png)

### Conversa com os dados
![Resumo das vendas respondido pelo agente](docs/conversa.png)

### Top 5 cidades
![Top 5 cidades por receita](docs/top-cidades.png)

## Dados

`data/sales.csv` tem 225 pedidos de 2025. É uma base **sintética, criada para estudo**: 30 registros reproduzem o exemplo do curso e 195 foram gerados por código. Ela contém, de propósito, status sem padrão e datas inválidas.

`src/preprocess.py` limpa os dados e grava `data_processed/sales_clean.csv`.

Regras adotadas:

- As métricas consideram só pedidos concluídos. A taxa de cancelamento usa todos os pedidos.
- Pedidos sem data válida entram na receita total, mas não no gráfico mensal. O painel avisa quando isso acontece.

## Como rodar

O projeto usa o [uv](https://docs.astral.sh/uv/), que cria o ambiente e instala as dependências do `pyproject.toml`:

```bash
uv sync
```

Copie `.env.example` para `.env` (`copy` no Windows, `cp` no Linux ou macOS) e preencha com os dados da sua conta na HashIA:

```
LLM_BASE_URL=endereco_da_api
LLM_API_KEY=sua_chave
LLM_MODEL=nome_do_modelo
```

O endereço vai sem `/chat/completions` no final. O provedor precisa aceitar o formato de API da OpenAI, e o modelo precisa suportar chamada de ferramentas.

> **Dica: dá para usar modelos gratuitos.** Crie uma chave no [OpenRouter](https://openrouter.ai) e troque só o `.env`, sem mexer no código:
>
> ```
> LLM_BASE_URL=https://openrouter.ai/api/v1
> LLM_API_KEY=sua_chave_do_openrouter
> LLM_MODEL=openrouter/free
> ```
>
> Os modelos gratuitos têm limite de uso e podem falhar às vezes.

Depois, na raiz do projeto:

```bash
uv run python src/preprocess.py
uv run streamlit run main.py
```

Testes: `uv run pytest`

O painel funciona sem a chave; só a conversa precisa dela.

## Ferramentas do modelo

| Ferramenta | O que responde |
|---|---|
| `receita_total` | Receita dos pedidos concluídos |
| `total_pedidos` | Quantidade de pedidos concluídos |
| `ticket_medio` | Valor médio por pedido |
| `clientes_unicos` | Clientes distintos |
| `produtos_vendidos` | Unidades vendidas |
| `taxa_cancelamento` | Percentual de pedidos cancelados |
| `receita_mensal` | Receita de cada mês |
| `ranking_receita` | Ranking por produto, categoria, cidade ou canal |

Todas aceitam os filtros opcionais `categoria` e `mes` (AAAA-MM).

## Melhoria escolhida

O ranking de receita, em dois lugares:

- **No painel:** o gráfico "Top 5 cidades por receita", que acompanha o filtro de categoria.
- **Na conversa:** a ferramenta `ranking_receita`, que responde perguntas como "qual produto mais vendeu em Móveis?" ou "qual cidade gera mais receita?".

## Estrutura

```
data/sales.csv                   dado bruto
data_processed/sales_clean.csv   dado limpo
src/preprocess.py                limpeza dos dados
src/metrics.py                   uma função por métrica
src/tools.py                     ferramentas descritas para o modelo
src/llm.py                       conversa com o provedor de IA
src/app.py                       telas do painel e da conversa
docs/                            prints do app
tests/                           testes das métricas e do agente
main.py                          entrada do app
.env.example                     modelo de configuração da chave
pyproject.toml                   dependências do projeto
uv.lock                          versões exatas, gerado pelo uv
```
