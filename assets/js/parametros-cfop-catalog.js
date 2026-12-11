// Metadados oficiais; valores somente do PostgreSQL.
window.CFOP_PARAM_CATALOG = [
  {
    "slug": "produto_familia",
    "section": "De-Para",
    "title": "Família por produto",
    "fields": [
      {
        "name": "produto",
        "label": "Código do produto",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "familia",
        "label": "Família",
        "kind": "text",
        "required": true,
        "key": false
      }
    ],
    "calculated": []
  },
  {
    "slug": "condicao_pagamento",
    "section": "Condições de pagamento",
    "title": "Condições de pagamento",
    "fields": [
      {
        "name": "codigo",
        "label": "Condição",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "dias",
        "label": "Prazo médio (dias)",
        "kind": "number",
        "required": true,
        "key": false
      }
    ],
    "calculated": []
  },
  {
    "slug": "cidade_regiao",
    "section": "Cidades e regiões",
    "title": "Região por cidade",
    "fields": [
      {
        "name": "cidade",
        "label": "Cidade",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "regiao",
        "label": "Região",
        "kind": "text",
        "required": true,
        "key": false
      }
    ],
    "calculated": []
  },
  {
    "slug": "folha_vendedor",
    "section": "Comissão",
    "title": "Parâmetros de folha por vendedor",
    "fields": [
      {
        "name": "vendedor",
        "label": "Código do vendedor",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "nome",
        "label": "Nome",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "vendedor_pai",
        "label": "Vendedor pai",
        "kind": "text",
        "required": false,
        "key": false
      },
      {
        "name": "superior_1",
        "label": "Superior 1",
        "kind": "text",
        "required": false,
        "key": false
      },
      {
        "name": "superior_2",
        "label": "Superior 2",
        "kind": "text",
        "required": false,
        "key": false
      },
      {
        "name": "superior_3",
        "label": "Superior 3",
        "kind": "text",
        "required": false,
        "key": false
      },
      {
        "name": "salario",
        "label": "Salário fixo (R$)",
        "kind": "money",
        "required": true,
        "key": false
      },
      {
        "name": "premio",
        "label": "Prêmio (R$)",
        "kind": "money",
        "required": true,
        "key": false
      },
      {
        "name": "comissao",
        "label": "Comissão (%)",
        "kind": "percent",
        "required": true,
        "key": false
      },
      {
        "name": "adicional_rca",
        "label": "Adicional RCA (%)",
        "kind": "percent",
        "required": true,
        "key": false
      },
      {
        "name": "adicional_modo",
        "label": "Adicional: DIGITADO ou UM_DOZE",
        "kind": "text",
        "required": false,
        "key": false
      },
      {
        "name": "percentual_origem",
        "label": "Percentual: FOLHA ou COMISSAO_VENDEDOR",
        "kind": "text",
        "required": false,
        "key": false
      },
      {
        "name": "dsr_comissao",
        "label": "DSR da comissão (0=não; 1=sim)",
        "kind": "integer",
        "required": false,
        "key": false
      },
      {
        "name": "dsr_premio",
        "label": "DSR do prêmio (0=não; 1=sim)",
        "kind": "integer",
        "required": false,
        "key": false
      },
      {
        "name": "base_encargos",
        "label": "Calcular encargos (0=não; 1=sim)",
        "kind": "integer",
        "required": false,
        "key": false
      }
    ],
    "calculated": []
  },
  {
    "slug": "folha_gestor",
    "section": "Comissão",
    "title": "Gestores e rateio da folha",
    "fields": [
      {
        "name": "codigo",
        "label": "Identificador do gestor",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "nome",
        "label": "Nome",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "nivel",
        "label": "Nível de supervisão (1, 2 ou 3)",
        "kind": "integer",
        "required": true,
        "key": false
      },
      {
        "name": "salario",
        "label": "Salário fixo (R$)",
        "kind": "money",
        "required": true,
        "key": false
      },
      {
        "name": "premio",
        "label": "Prêmio (R$)",
        "kind": "money",
        "required": true,
        "key": false
      },
      {
        "name": "comissao",
        "label": "Comissão (%)",
        "kind": "percent",
        "required": true,
        "key": false
      },
      {
        "name": "adicional_rca",
        "label": "Adicional RCA (%)",
        "kind": "percent",
        "required": true,
        "key": false
      },
      {
        "name": "base_manual",
        "label": "Base total manual (R$), somente quando explícita no modelo",
        "kind": "money",
        "required": false,
        "key": false
      },
      {
        "name": "dsr_comissao",
        "label": "DSR da comissão (0=não; 1=sim)",
        "kind": "integer",
        "required": true,
        "key": false
      },
      {
        "name": "dsr_premio",
        "label": "DSR do prêmio (0=não; 1=sim)",
        "kind": "integer",
        "required": true,
        "key": false
      },
      {
        "name": "base_encargos",
        "label": "Calcular encargos (0=não; 1=sim)",
        "kind": "integer",
        "required": true,
        "key": false
      }
    ],
    "calculated": [
      "Custos e rateios são calculados pela equipe vinculada nos superiores dos vendedores. Encargos seguem as fórmulas comprovadas do Excel."
    ]
  },
  {
    "slug": "calendario_folha",
    "section": "Comissão",
    "title": "Calendário mensal da folha",
    "fields": [
      {
        "name": "competencia",
        "label": "Competência AAAA-MM",
        "kind": "month",
        "required": true,
        "key": true
      },
      {
        "name": "dias_uteis",
        "label": "Dias úteis calculados (seg-sex)",
        "kind": "integer",
        "required": true,
        "key": false
      },
      {
        "name": "domingos_feriados",
        "label": "Domingos e feriados calculados",
        "kind": "integer",
        "required": true,
        "key": false
      },
      {
        "name": "dias_periodo",
        "label": "Dias corridos cobertos",
        "kind": "integer",
        "required": true,
        "key": false
      },
      {
        "name": "feriados_locais",
        "label": "Feriados locais: AAAA-MM-DD separados por vírgula",
        "kind": "longtext",
        "required": false,
        "key": false
      }
    ],
    "calculated": [
      "Dias úteis: segunda a sexta, descontando a referência nacional e os feriados locais cadastrados. Domingos/feriados sem duplicação. Pontos facultativos não são incluídos automaticamente. Conferir o calendário adotado pela empresa."
    ]
  },
  {
    "slug": "estado",
    "section": "Despesas",
    "title": "Despesas por estado",
    "fields": [
      {
        "name": "uf",
        "label": "UF",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "descricao",
        "label": "Descrição",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "frete_kg",
        "label": "Frete (R$/kg)",
        "kind": "number",
        "required": false,
        "key": false
      },
      {
        "name": "comissao",
        "label": "Comissão (%)",
        "kind": "percent",
        "required": false,
        "key": false
      }
    ],
    "calculated": []
  },
  {
    "slug": "comissao_vendedor",
    "section": "Despesas",
    "title": "Comissão por vendedor",
    "fields": [
      {
        "name": "vendedor",
        "label": "Código do vendedor",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "nome",
        "label": "Nome",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "comissao",
        "label": "Comissão (%)",
        "kind": "percent",
        "required": true,
        "key": false
      },
      {
        "name": "canal",
        "label": "Canal de venda",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "vendedor_pai",
        "label": "Vendedor pai",
        "kind": "text",
        "required": true,
        "key": false
      }
    ],
    "calculated": [
      "Adicional de 1/12: comissão dividida por 12. Não substitui automaticamente a folha."
    ]
  },
  {
    "slug": "comissao_cd",
    "section": "Despesas",
    "title": "Comissão dos CDs",
    "fields": [
      {
        "name": "unidade",
        "label": "Código da unidade",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "descricao",
        "label": "Descrição",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "comissao",
        "label": "Comissão (%)",
        "kind": "percent",
        "required": true,
        "key": false
      }
    ],
    "calculated": [
      "Adicional de 1/12: comissão dividida por 12."
    ]
  },
  {
    "slug": "contrato",
    "section": "Despesas",
    "title": "Contratos por cliente ou rede",
    "fields": [
      {
        "name": "alvo_tipo",
        "label": "Tipo: cliente ou rede",
        "kind": "target",
        "required": true,
        "key": true
      },
      {
        "name": "codigo",
        "label": "Código",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "nome",
        "label": "Nome",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "financeiro",
        "label": "Financeiro (%)",
        "kind": "percent",
        "required": false,
        "key": false
      },
      {
        "name": "logistico",
        "label": "Logístico (%)",
        "kind": "percent",
        "required": false,
        "key": false
      },
      {
        "name": "outros",
        "label": "Outros (%)",
        "kind": "percent",
        "required": false,
        "key": false
      },
      {
        "name": "total_aplicado",
        "label": "Total aplicado (%)",
        "kind": "percent",
        "required": true,
        "key": false
      },
      {
        "name": "observacoes",
        "label": "Condições e observações",
        "kind": "longtext",
        "required": false,
        "key": false
      }
    ],
    "calculated": [
      "Total aplicado é parâmetro explícito: as notas textuais da planilha não serão interpretadas como percentuais. Prioridade entre cliente e rede ainda exige integração com o cálculo."
    ]
  },
  {
    "slug": "pallet_valor",
    "section": "Despesas",
    "title": "Valor do pallet",
    "fields": [
      {
        "name": "codigo",
        "label": "Identificador",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "valor",
        "label": "Valor (R$)",
        "kind": "money",
        "required": true,
        "key": false
      }
    ],
    "calculated": []
  },
  {
    "slug": "pallet_cliente",
    "section": "Despesas",
    "title": "Clientes que não devolvem pallet",
    "fields": [
      {
        "name": "cliente",
        "label": "Código do cliente",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "nome",
        "label": "Nome",
        "kind": "text",
        "required": true,
        "key": false
      }
    ],
    "calculated": []
  },
  {
    "slug": "subproduto",
    "section": "Despesas",
    "title": "Classificação de subprodutos e óleos",
    "fields": [
      {
        "name": "produto",
        "label": "Código do produto",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "descricao",
        "label": "Descrição",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "classificacao",
        "label": "Classificação",
        "kind": "text",
        "required": true,
        "key": false
      }
    ],
    "calculated": []
  },
  {
    "slug": "aliquota",
    "section": "Despesas",
    "title": "Alíquotas",
    "fields": [
      {
        "name": "tributo",
        "label": "Tributo",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "percentual",
        "label": "Alíquota (%)",
        "kind": "percent",
        "required": true,
        "key": false
      }
    ],
    "calculated": []
  },
  {
    "slug": "logistica_reversa",
    "section": "Despesas",
    "title": "Logística reversa por unidade, produto e UF",
    "fields": [
      {
        "name": "unidade",
        "label": "Unidade",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "produto",
        "label": "Produto",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "uf",
        "label": "UF",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "descricao",
        "label": "Descrição",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "valor_kg",
        "label": "Custo (R$/kg)",
        "kind": "number",
        "required": true,
        "key": false
      }
    ],
    "calculated": []
  },
  {
    "slug": "descarga",
    "section": "Despesas",
    "title": "Clientes que cobram descarga",
    "fields": [
      {
        "name": "cliente",
        "label": "Código do cliente",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "nome",
        "label": "Nome",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "valor_kg",
        "label": "Descarga (R$/kg)",
        "kind": "number",
        "required": true,
        "key": false
      }
    ],
    "calculated": []
  },
  {
    "slug": "cpv_produto",
    "section": "CPV",
    "title": "Custo industrial por produto",
    "fields": [
      {
        "name": "produto",
        "label": "Código do produto",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "descricao",
        "label": "Descrição",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "valor_kg",
        "label": "CPV (R$/kg)",
        "kind": "number",
        "required": true,
        "key": false,
        "precision": 20
      },
      {
        "name": "competencia_origem",
        "label": "Competência de origem",
        "kind": "month",
        "required": true,
        "key": false
      },
      {
        "name": "origem",
        "label": "Origem / referência",
        "kind": "longtext",
        "required": true,
        "key": false
      },
      {
        "name": "tipo_origem",
        "label": "Tipo industrial: FRANGO ou FARINHA",
        "kind": "text",
        "required": false,
        "key": false
      },
      {
        "name": "producao_kg",
        "label": "Produção do mês (kg)",
        "kind": "number",
        "required": false,
        "key": false,
        "precision": 20,
        "signed": true
      },
      {
        "name": "materia_prima_total",
        "label": "Matéria-prima total (R$)",
        "kind": "number",
        "required": false,
        "key": false,
        "precision": 20
      },
      {
        "name": "embalagem_total",
        "label": "Custo total de embalagem (R$)",
        "kind": "number",
        "required": false,
        "key": false,
        "precision": 20
      },
      {
        "name": "embalagem_kg",
        "label": "Embalagem por kg (R$/kg)",
        "kind": "number",
        "required": false,
        "key": false,
        "precision": 20
      },
      {
        "name": "transformacao_total",
        "label": "Transformação total (R$)",
        "kind": "number",
        "required": false,
        "key": false,
        "precision": 20
      },
      {
        "name": "estoque_matriz_kg",
        "label": "Estoque matriz (kg)",
        "kind": "number",
        "required": false,
        "key": false,
        "precision": 20,
        "signed": true
      },
      {
        "name": "logistica_mp_total",
        "label": "Farinha: logística MP (R$)",
        "kind": "number",
        "required": false,
        "key": false,
        "precision": 20
      },
      {
        "name": "manutencao_total",
        "label": "Farinha: manutenção transporte (R$)",
        "kind": "number",
        "required": false,
        "key": false,
        "precision": 20
      },
      {
        "name": "depreciacao_total",
        "label": "Farinha: depreciação transporte (R$)",
        "kind": "number",
        "required": false,
        "key": false,
        "precision": 20
      }
    ],
    "calculated": [
      "CPV/kg alimenta o resultado projetado; as parcelas industriais alimentam os cálculos específicos do Mix. A competência identifica a origem, não filtra o cadastro. Histórico de janeiro–novembro/2026 preservado."
    ]
  },
  {
    "slug": "despesa_fechamento",
    "section": "Despesas",
    "title": "Despesas do fechamento",
    "fields": [
      {
        "name": "codigo",
        "label": "Tipo: ADMINISTRATIVA, FINANCEIRA, COMERCIAL_SEM_COMISSAO ou LOGISTICA",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "descricao",
        "label": "Descrição",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "valor",
        "label": "Total mensal (R$)",
        "kind": "money",
        "required": true,
        "key": false
      },
      {
        "name": "competencia_origem",
        "label": "Competência de origem",
        "kind": "month",
        "required": true,
        "key": false
      },
      {
        "name": "origem",
        "label": "Origem / referência",
        "kind": "longtext",
        "required": true,
        "key": false
      }
    ],
    "calculated": [
      "Totais oficiais de entrada do fechamento. O código calcula o desconto de pallet e o rateio; não cadastrar resultado final por produto."
    ]
  },
  {
    "slug": "rendimento",
    "section": "Mix",
    "title": "Rendimentos",
    "fields": [
      {
        "name": "celula",
        "label": "Identificador da entrada no modelo",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "descricao",
        "label": "Linha / rendimento",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "valor",
        "label": "Coeficiente (0,10 = 10%)",
        "kind": "number",
        "required": true,
        "key": false,
        "precision": 20
      },
      {
        "name": "origem",
        "label": "Origem / referência",
        "kind": "longtext",
        "required": true,
        "key": false
      }
    ],
    "calculated": [
      "Somente coeficientes de entrada. Somas e representatividades são calculadas pelo motor."
    ]
  },
  {
    "slug": "formulacao",
    "section": "Mix",
    "title": "Formulações e insumos",
    "fields": [
      {
        "name": "celula",
        "label": "Identificador da entrada no modelo",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "descricao",
        "label": "Fórmula / ingrediente / custo",
        "kind": "text",
        "required": true,
        "key": false
      },
      {
        "name": "valor",
        "label": "Quantidade ou custo na unidade indicada",
        "kind": "number",
        "required": true,
        "key": false,
        "precision": 20
      },
      {
        "name": "origem",
        "label": "Origem / referência",
        "kind": "longtext",
        "required": true,
        "key": false
      }
    ],
    "calculated": [
      "Quantidades e custos de entrada da fórmula. Totais e participações percentuais continuam calculados no código."
    ]
  },
  {
    "slug": "mix_cenario",
    "section": "Mix",
    "title": "Cenário de produção",
    "fields": [
      {
        "name": "codigo",
        "label": "Identificador",
        "kind": "text",
        "required": true,
        "key": true
      },
      {
        "name": "aves",
        "label": "Número de aves",
        "kind": "integer",
        "required": true,
        "key": false
      },
      {
        "name": "peso_medio",
        "label": "Peso médio por ave (kg)",
        "kind": "number",
        "required": true,
        "key": false,
        "precision": 20
      },
      {
        "name": "origem",
        "label": "Origem / referência",
        "kind": "longtext",
        "required": true,
        "key": false
      }
    ],
    "calculated": [
      "Cenário padrão do Mix. Os filtros de simulação não alteram o cadastro."
    ]
  }
];
