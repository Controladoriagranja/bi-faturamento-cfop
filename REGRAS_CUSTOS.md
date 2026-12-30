# Regras do novo CFOP — atualizadas em 29/12/2026

## Base e apresentação
- Partir da view tratada `comercial.vw_faturamento_vendedor_pai_itens`, mantendo uma linha por item.
- Tela estática; snapshot JSON local. Não há atualização automática nem gravação no banco.
- Zero confirmado ou custo não aplicável: zero sem alerta. Informação necessária ausente, vínculo ambíguo ou cálculo não concluído: zero visual com exclamação e motivo. Não converter ausência em zero confirmado nos dados.

## Frete — regra vigente
1. Frete/kg preenchido e diferente de zero no CFOP tem prioridade, independentemente do tipo.
2. Tipo 1 com frete/kg zero ou vazio: copiar diretamente a coluna K `Frete x Peso` do Gerencial de Frete pelo cliente, respeitando a unidade coberta pelo relatório. Não dividir novamente nem recalcular a tarifa.
3. Sem frete preenchido e tipo diferente de 1: zero.
4. Cliente ausente, tarifa vazia, unidade sem fonte ou tarifas conflitantes: informação faltante, com alerta. Tarifa zero encontrada no Gerencial é válida.
5. Total do item = tarifa por kg × peso do item.

Histórico: substitui a busca de `Valor/KG Tabela` no controle de frete e a proposta de calcular Valor Frete / Peso Transportado. `Frete x Peso` pode incluir descarga; foi escolhido explicitamente pelo usuário e é copiado integralmente, sem dedução automática.

## Descarga
- Controle de frete: descarga total / peso líquido da OC, aplicado ao peso do item.
- Sem ocorrência na fonte fornecida: zero; fonte de unidade ausente, identificação ambígua ou peso líquido inválido para uma descarga não zero: alerta.
- Histórico: peso líquido substituiu peso bruto.

## Pallet
- Consolidar volumes por OC e cliente; acima de 50 volumes, quantidade = teto(volumes / 50), a R$ 28 por pallet.
- Ratear pelo peso total do mesmo cliente na unidade e período consultado. Canal por volume não substitui o canal cadastrado.

## Logística reversa
- Origem `nf_por_item.xlsx`, operação Geral e código 45777; somar `Valor Item` por unidade e período.
- Dividir pelo peso vendido do cliente 45777 na mesma unidade e período; aplicar aos itens desse cliente. Outros clientes: não aplicável.

## CPV
- Custo Unitário por produto do mês anterior: novembro alimenta dezembro. Respeitar unidade e medida compatível.

## Impostos
- Fonte `orcamento_html.acompanhamento_atual`, contas 1520 e 1530, valor realizado multiplicado por -1 independentemente do sinal; não usar absoluto.
- Áreas: 21 → unidade 10; 18 → 111; 26 → 102; 65 → 180.
- Rateio pelo peso vendido da unidade no mês da base carregada. Recortes menores exibem a parcela dos itens, sem redistribuir o imposto mensal integral.

## Adiados
- Comissão e contrato: última etapa, ainda não implementados.
- Prazo médio: reservado, pendente do relatório do Agrosys.

### Atualizacao: descarga sem OC Principal
- OC Principal zero ou vazia no CFOP: descarga zero sem alerta. Nao usar pedido ou romaneio como substitutos.
- OCs preenchidas continuam usando a descarga do controle dividida pelo peso liquido; esta alteracao nao modifica esses valores.

### CPV dos residuos ? Beira Rio (confirmado)
- Fonte: custo_beira_rio.xlsx, novembro/2026; coluna Custo Unitario identificada pelo cabecalho. Aplicacao nas vendas de dezembro, todas as unidades, itens em KG.
- Produto 00127: custos unitarios 377 + 379 = 3,4032 + 4,4377 = 7,8409 R$/kg.
- Produto 00124: custo unitario 378 / 2 = 2,17505 R$/kg.
- Produto 00206: custo unitario 378 / 2 = 2,17505 R$/kg.
- CPV total do item = tarifa confirmada x peso; sem arredondamento previo da tarifa para centavos. Esta regra especifica tem prioridade para esses tres produtos.

### Fabrica de origem do CPV pelo codigo do produto
- Desconsiderar zeros a esquerda. Quatro digitos: Ave Nova (10); tres digitos: Real Alimentos (111). Aplicavel tambem a Januaria e Ribeirao das Neves.
- Buscar codigo exato somente no CPV da fabrica indicada, sempre do mes anterior. Nao escolher outra fabrica por similaridade ou existencia do codigo.
- Preservar a regra especifica dos residuos 00124, 00127 e 00206, com custos Beira Rio.

### Impostos: apresentacao por kg da unidade
- Coluna Impostos R$/kg = soma(realizado x -1) / peso vendido em KG da unidade na competencia da base carregada.
- Nao multiplicar pelo peso do item. A mesma tarifa aparece para os itens da mesma unidade e mes. Quatro casas decimais na exibicao.
- Substitui a apresentacao anterior de imposto total por item; o JSON financeiro de origem permanece igual.

### Fontes adicionais de frete
- gerencial_frete_aveNova.xlsx: unidade 10. gerencial_frete_ribeirao.xlsx: unidade 180. Ambos cobrem 20/11 a 29/12/2026.
- Aplicacao somente a tipo 1 sem tarifa original CFOP, por cliente; copiar coluna K Frete x Peso integralmente. Periodo do relatorio registrado no detalhe.

### Fontes recebidas em 30/12/2026
- Controle de descarga da unidade 180: controle_de_frete_ribeirao_180.xlsx; descarga dividida pelo peso liquido da OC.
- Prazo medio: condicao_pagamento.xlsx, codigo da condicao da nota na base tratada; coluna Prazo Medio. Arquivo identificado como unidade 10: outras unidades aguardam fonte ou confirmacao de cadastro compartilhado. Nao substituir automaticamente pela condicao do cliente.


### Controle de Januaria recebido em 30/12/2026
- controle_de_frete_januaria.xlsx: unidade 102. Colunas identificadas pelo cabecalho; descarga / peso liquido da OC. Nao altera frete ou condicao de pagamento.

### Condicoes por unidade recebidas em 30/12/2026
- Ave Nova: condicao_pagamento.xlsx; Real: cond_real.xlsx; Januaria: cond_januaria.xlsx; Ribeirao: cond_ribeirao.xlsx.
- Vinculo por unidade e codigo da condicao da nota, ignorando zeros iniciais e caixa; preservar codigo original na rastreabilidade. Aceitar duplicidades somente quando o prazo e identico.
- Remessas 923/924 ainda aguardam conferencias da condicao apos tratamento; nao adotar automaticamente a condicao original nem a do cliente.

- Correcao: codigos alfanumericos preservam zeros iniciais. 02bl e 2BL sao condicoes distintas, com 27,5 e 32,5 dias respectivamente. Normalizar zeros somente em codigos inteiramente numericos.

### Contrato por item
- Contratos.xlsx: cliente prevalece sobre rede; nao somar ambos. Sem cadastro nos dois: zero sem alerta.
- Valor = TOTAL GERAL percentual x valor faturado da mercadoria na linha. Preservar cadastros com percentual zero; cadastro existente vazio ou conflitante requer conferencia.
- Observacoes textuais nao geram acrescimos automaticos; ficam na rastreabilidade aguardando definicao.

### Comissao inicial por item
- relatorio_vendedores.xlsx, codigo do vendedor da venda, coluna %Com. Padrao. Exemplo: valor 1,5 representa 1,5%, portanto dividir por 100.
- Comissao = percentual / 100 x valor faturado da mercadoria naquela linha. Sem 1/12, folha, encargos ou gestores nesta etapa. Nao aplicar outros filtros de comissionado/ativo nao solicitados.
- Percentual zero cadastrado e valido. Vendedor ausente ou percentual vazio/conflitante: zero visual com alerta e motivo, sem inventar percentual.

### CPV: apresentar custo unitario, sem multiplicar pelo item
- Coluna CPV R$/kg exibe diretamente o custo unitario localizado no relatorio da fabrica de origem. Nao multiplicar pelo peso ou quantidade da mercadoria.
- Detalhe informa arquivo, competencia, produto, fabrica, linha de origem e valor utilizado. Preservar as formulas especificas dos residuos previamente autorizadas.
- Esta regra substitui a apresentacao anterior de CPV total por item. Exemplo: produto 01349, Ave Nova, novembro: 12,9063 R$/kg.

### Pallet: apresentacao por kg
- Coluna Pallet R$/kg = custo de pallets do cliente / peso vendido do cliente na unidade e periodo consultado. Nao multiplicar pelo peso do item.
- Substitui a apresentacao anterior de pallet total por item. Memoria termina na taxa por kg.

### Contrato, comissao e descarga apresentados por kg
- Contrato R$/kg = (percentual contratual x faturamento do item) / peso do item em KG.
- Comissao R$/kg = (%Com. Padrao / 100 x faturamento do item) / peso do item em KG.
- Descarga R$/kg = descarga da OC / peso liquido da OC; nao multiplicar pelo peso do item.
- Peso do item zero, ausente ou medida incompativel: nao dividir; exibir zero com alerta e motivo. Ordenacao considera as taxas exibidas.

### Colunas derivadas ? descri??o comercial e f?rmulas de dezembro
- Adicionadas 51 colunas na tela, preservando os componentes atuais e a mem?ria por item. Refer?ncias no arquivo assets/esboco/derivadas.js.
- N?o copiar resultados calculados ou cadastros hist?ricos do AnalisePreco para o JSON. Ele ? somente refer?ncia de f?rmula.
- Escopo das m?dias: per?odo selecionado; Ave Nova e Real Alimentos juntas (como FaturamentoANeRA); Ribeir?o e Janu?ria em grupos separados. Busca, situa??o e unidade selecionada na interface n?o recalculam arbitrariamente o universo de refer?ncia. Cidade inclui UF; NF inclui empresa, unidade, s?rie e n?mero.
- Pre?o praticado e valor do produto v?m do faturamento original. FOB/kg deduz custos por kg; log?stica reversa total ? convertida para kg antes da dedu??o.
- Administra??o RN: 0,38 R$/kg somente unidade 180, como descri??o D63; deduzir uma ?nica vez do FOB.
- PM FOB = soma FOB / soma peso. N?o usar m?dia simples. Grupo com componente necess?rio ausente permanece sem c?lculo, com motivo; n?o considerar aus?ncia como zero financeiro confirmado.
- Varia??o FOB segue a descri??o: diferen?a / PM FOB. Diferen?a identificada: o Excel divide pelo pre?o FOB da venda quando a diferen?a ? negativa. N?o misturar as duas metodologias silenciosamente.
- Comiss?o calculada mant?m a comiss?o inicial do relat?rio de vendedores; n?o acrescentar 1/12 por causa do t?tulo hist?rico, cuja descri??o ? apenas comiss?o x peso.
- Quantidade de produtos/linhas na NF segue COUNTIFS: quantidade de linhas. N?o apresentar como contagem de c?digos distintos. Qtde NFs = 1 / linhas da NF.
- Semanas ISO: ano/semana no agrupamento para n?o misturar semanas de anos distintos.
- Contrato, comiss?o, pallet, CPV e impostos permanecem nas colunas base em R$/kg conforme definido. As novas colunas Calculado/Total s?o valores monet?rios derivados, identificados como tais.
- Resultados com impostos: converter imposto/kg para total (x peso) antes de subtrair de resultado em R$. N?o subtrair uma taxa diretamente de um total monet?rio.
- Despesas 610/7500/410/510: fontes lidas do Financeiro, mas rateio, abrang?ncia e dedu??es ainda n?o autorizados. Colunas preparadas com pend?ncia espec?fica; nenhum custo hist?rico de agosto ou resultado final da planilha ? utilizado.
- Canal: somente indica??o expl?cita de varejo/atacado do cadastro. Tipos gen?ricos Representante/Vendedor/Supervisor n?o definem canal. Vendedor pai permanece o nome informado no relat?rio.

### Canal de venda pelo Tipo Vendedor
- Regra vigente: campo Tipo Vendedor do relatorio_vendedores.xlsx contendo varejo (ignorar caixa) = Varejo. Demais tipos preenchidos = Atacado.
- Campo ou cadastro ausente: pendencia de informacao. Nao usar nome do vendedor pai para sobrescrever o canal.
- Substitui a exigencia anterior de palavra atacado explicita. Afeta os agrupamentos e medias por canal/semana.
