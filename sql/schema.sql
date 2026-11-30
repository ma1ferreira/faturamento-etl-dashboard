-- modelo de dados do faturamento
-- tabela fato única e desnormalizada: o dataset de entrada já vem pronto
--

CREATE TABLE IF NOT EXISTS fact_vendas (
  id_venda        TEXT    PRIMARY KEY,
  data_venda      DATE    NOT NULL,
  ano_mes         TEXT    NOT NULL,
  produto         TEXT    NOT NULL,
  categoria       TEXT,
  regiao          TEXT,
  estado          TEXT,
  cidade          TEXT,
  vendedor        TEXT,
  quantidade      INTEGER NOT NULL CHECK (quantidade > 0),
  preco_unitario  REAL    NOT NULL CHECK (preco_unitario > 0),
  desconto_pct    REAL    CHECK (desconto_pct >= 0 AND desconto_pct <= 1),
  valor_bruto     REAL    NOT NULL CHECK (valor_bruto >= 0),
  valor_desconto  REAL    NOT NULL CHECK (valor_desconto >= 0),
  valor_total     REAL    NOT NULL CHECK (valor_total >= 0),
  custo_total     REAL,
  lucro           REAL,
  canal_venda     TEXT,
  forma_pagamento TEXT,
  status_venda    TEXT,
  avaliacao       INTEGER,                   -- pode ser nulo (126 vendas sem avaliação)
  faturado        INTEGER NOT NULL CHECK (faturado IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_vendas_data      ON fact_vendas(data_venda);
CREATE INDEX IF NOT EXISTS idx_vendas_ano_mes   ON fact_vendas(ano_mes);
CREATE INDEX IF NOT EXISTS idx_vendas_vendedor  ON fact_vendas(vendedor);
CREATE INDEX IF NOT EXISTS idx_vendas_categoria ON fact_vendas(categoria);
CREATE INDEX IF NOT EXISTS idx_vendas_regiao    ON fact_vendas(regiao);
CREATE INDEX IF NOT EXISTS idx_vendas_status    ON fact_vendas(status_venda);
