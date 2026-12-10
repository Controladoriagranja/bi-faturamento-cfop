// Metadados do catalogo oficial.
window.CFOP_PARAM_CATALOG = [
  {
    "slug": "produto_familia",
    "section": "De-Para",
    "title": "Família por produto",
    "table": "cfop_param_produto_familia",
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
    "table": "cfop_param_condicao_pagamento",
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
    "table": "cfop_param_cidade_regiao",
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
    "table": "cfop_param_folha_vendedor",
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
    "table": "cfop_param_folha_gestor",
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
    "table": "cfop_param_calendario_folha",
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
    "table": "cfop_param_estado",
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
    "table": "cfop_param_comissao_vendedor",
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
    "table": "cfop_param_comissao_cd",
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
    "table": "cfop_param_contrato",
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
    "table": "cfop_param_pallet_valor",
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
    "table": "cfop_param_pallet_cliente",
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
    "table": "cfop_param_subproduto",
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
    "table": "cfop_param_aliquota",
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
    "table": "cfop_param_logistica_reversa",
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
    "table": "cfop_param_descarga",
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
