// Gerado a partir de backend/parametros_cfop/catalog.py; somente metadados.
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
      }
    ],
    "calculated": []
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
        "label": "Dias úteis",
        "kind": "integer",
        "required": true,
        "key": false
      },
      {
        "name": "domingos_feriados",
        "label": "Domingos e feriados",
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
      }
    ],
    "calculated": [
      "Dias do mês: calculados pela competência. Encargos e rateios não são campos de resultado editáveis."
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
  }
];
