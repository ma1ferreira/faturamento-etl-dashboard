Este projeto foi desenvolvido com o objetivo de revisar os conteúdos da matéria "Bases Computacionais da Ciência", aprofundar meus estudos nos princípios iniciais de estruturação de uma pipeline de dados (ETL) e explorar a biblioteca Streamlit para o desenvolvimento de dashboards para análise de dados com Python.

A aplicação processa um registro de vendas fictício e exibe um dashboard interativo. Nenhuma linha é descartada em silêncio: as que reprogam nas regras de validação ficam em `data/processed/rejeitados.csv` com o motivo, e o dashboard mostra essa auditoria. O código contém anotações que fiz ao longo do desenvolvimento para fixar conceitos novos.

### Modularização

1.  **`paths.py`**: Centraliza todos os caminhos do projeto com `pathlib` para que o sistema rode em qualquer sistema operacional.
2.  **`extract.py`**: Responsável por ler os dados do CSV (com fallback de encoding) e traduzir colunas do inglês para o português, conforme o `config/schema.yaml`.
3.  **`transform.py`**: Realiza a tipagem de dados, padroniza os textos (acentos, caixa e espaços), corrige descontos fora do padrão e cria novas colunas úteis para a análise.
4.  **`validate.py`**: Aplica as 8 regras de qualidade definidas no `config/schema.yaml` (campo vazio, id duplicado, quantidade, valor, outlier de preço, cálculo inconsistente, data suspeita e geografia).
5.  **`load.py`**: Salva os dados processados no formato **Parquet**, grava as linhas rejeitadas em CSV para auditoria e carrega a base no SQLite (schema, carga e views em arquivos `.sql`).
6.  **`pipeline.py`**: Orquestra todas as funções acima na ordem correta para que os dados saiam do estado bruto e chegue pronto ao dashboard, gerando um relatório do processamento. Também roda pelo terminal com `python -m src.etl.pipeline`.
7.  **`db/repository.py`**: Executa as consultas de `sql/queries/*.sql` no SQLite, mantendo o SQL separado do código Python.
8.  **`dashboard/ui.py`**: Reúne as funções compartilhadas pelas páginas do dashboard (CSS, carga dos dados, filtros e relatório do último ETL).

### Funcionalidades do Dashboard

- **KPIs**: Resumo visual de Receita, Lucro, Pedidos faturados e Ticket Médio.
- **Filtros e upload**: Filtros por região, estado, categoria, canal, vendedor e mês; enviar um CSV novo pela barra lateral roda o ETL completo e atualiza todo o dashboard.
- **Análise de Top Vendedores e Produtos**: Tabelas e gráficos para identificação dos maiores geradores de receita (Top 5 produtos e ranking de Top 10 vendedores consultado no SQL).
- **Gráficos de faturamento**: Receita mensal em barras, evolução da receita em linhas e status dos pedidos.
- **Painel de Estatísticas**: Média, Mediana, Desvio Padrão e quartis das vendas (função `describe` do pandas) para entender a distribuição dos dados.
- **Gráficos customizados**: O usuário pode alternar entre gráficos de barras ou linhas e escolher quais eixos (X e Y) deseja visualizar.
- **Página de Qualidade de Dados**: Relatório do último ETL, tabela de rejeições com o motivo e conferência dos dados aprovados.
- **Página de Simulação**: Correlação entre variáveis (tabela ou mapa de calor), regressão linear entre quantidade e receita, simulação de cenários e previsão da receita dos próximos meses.

### Como executar

```bash
pip install -r requirements.txt   # dependências
python -m src.etl.pipeline        # gera o Parquet e o banco SQLite
streamlit run Analises.py         # dashboard em localhost
```

### Tecnologias Utilizadas

- **Python 3.10+**
- **Pandas** e **NumPy**: Manipulação de dados e cálculos das simulações
- **SQLite**: Banco de dados com SQL puro (schema, carga, views e consultas em arquivos `.sql`)
- **Streamlit**: Interface web do dashboard
- **Matplotlib**: Visualizações gráficas da página de Simulação
- **PyYAML**: Leitura do `config/schema.yaml` (contrato dos dados)
- **PyArrow**: Gravação dos arquivos Parquet
- **Pathlib**: Gestão dos caminhos dos arquivos
- **Pytest**: Suíte de 30 testes (unidade e integração)
<br/>
<img width="1875" height="846" alt="sistema-faturamento-gif-3" src="https://github.com/user-attachments/assets/fe94422d-da34-4713-8215-0136616bc445" />
<br/>
<img width="1875" height="846" alt="sistema-faturamento-gif-4" src="https://github.com/user-attachments/assets/753e8d86-4c3d-464e-b3b2-18bd729fab6f" />
<br/>
<img width="1875" height="846" alt="sistema-faturamento-gif-5" src="https://github.com/user-attachments/assets/c14f92c5-758e-4bb4-9d6a-e5c01cbabe92" />




