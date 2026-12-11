"""Contrato único entre migração, validação e interface. Sem valores do Excel."""
from decimal import Decimal, InvalidOperation
from datetime import date

def field(name,label,kind='text',required=True,key=False,precision=None,signed=False):
    value=dict(name=name,label=label,kind=kind,required=required,key=key)
    if precision is not None:value['precision']=precision
    if signed:value['signed']=True
    return value

def dataset(slug,section,title,fields,calculated=None):
    return dict(slug=slug,section=section,title=title,table='cfop_param_'+slug,
                fields=fields,calculated=calculated or [])

CATALOG=[
 dataset('produto_familia','De-Para','Família por produto',[field('produto','Código do produto',key=True),field('familia','Família')]),
 dataset('condicao_pagamento','Condições de pagamento','Condições de pagamento',[field('codigo','Condição',key=True),field('dias','Prazo médio (dias)','number')]),
 dataset('cidade_regiao','Cidades e regiões','Região por cidade',[field('cidade','Cidade',key=True),field('regiao','Região')]),
 dataset('folha_vendedor','Comissão','Parâmetros de folha por vendedor',[
  field('vendedor','Código do vendedor',key=True),field('nome','Nome'),field('vendedor_pai','Vendedor pai',required=False),
  field('superior_1','Superior 1',required=False),field('superior_2','Superior 2',required=False),field('superior_3','Superior 3',required=False),
  field('salario','Salário fixo (R$)','money'),field('premio','Prêmio (R$)','money'),field('comissao','Comissão (%)','percent'),field('adicional_rca','Adicional RCA (%)','percent'),
  field('adicional_modo','Adicional: DIGITADO ou UM_DOZE',required=False),
  field('percentual_origem','Percentual: FOLHA ou COMISSAO_VENDEDOR',required=False),
  field('dsr_comissao','DSR da comissão (0=não; 1=sim)','integer',False),field('dsr_premio','DSR do prêmio (0=não; 1=sim)','integer',False),field('base_encargos','Calcular encargos (0=não; 1=sim)','integer',False)]),
 dataset('folha_gestor','Comissão','Gestores e rateio da folha',[
  field('codigo','Identificador do gestor',key=True),field('nome','Nome'),field('nivel','Nível de supervisão (1, 2 ou 3)','integer'),
  field('salario','Salário fixo (R$)','money'),field('premio','Prêmio (R$)','money'),field('comissao','Comissão (%)','percent'),field('adicional_rca','Adicional RCA (%)','percent'),
  field('base_manual','Base total manual (R$), somente quando explícita no modelo','money',False),
  field('dsr_comissao','DSR da comissão (0=não; 1=sim)','integer'),field('dsr_premio','DSR do prêmio (0=não; 1=sim)','integer'),field('base_encargos','Calcular encargos (0=não; 1=sim)','integer')],['Custos e rateios são calculados pela equipe vinculada nos superiores dos vendedores. Encargos seguem as fórmulas comprovadas do Excel.']),
 dataset('calendario_folha','Comissão','Calendário mensal da folha',[
  field('competencia','Competência AAAA-MM','month',key=True),field('dias_uteis','Dias úteis calculados (seg-sex)','integer'),field('domingos_feriados','Domingos e feriados calculados','integer'),field('dias_periodo','Dias corridos cobertos','integer'),field('feriados_locais','Feriados locais: AAAA-MM-DD separados por vírgula','longtext',False)],['Dias úteis: segunda a sexta, descontando a referência nacional e os feriados locais cadastrados. Domingos/feriados sem duplicação. Pontos facultativos não são incluídos automaticamente. Conferir o calendário adotado pela empresa.']),
 dataset('estado','Despesas','Despesas por estado',[field('uf','UF',key=True),field('descricao','Descrição'),field('frete_kg','Frete (R$/kg)','number',False),field('comissao','Comissão (%)','percent',False)]),
 dataset('comissao_vendedor','Despesas','Comissão por vendedor',[
  field('vendedor','Código do vendedor',key=True),field('nome','Nome'),field('comissao','Comissão (%)','percent'),field('canal','Canal de venda'),field('vendedor_pai','Vendedor pai')],['Adicional de 1/12: comissão dividida por 12. Não substitui automaticamente a folha.']),
 dataset('comissao_cd','Despesas','Comissão dos CDs',[field('unidade','Código da unidade',key=True),field('descricao','Descrição'),field('comissao','Comissão (%)','percent')],['Adicional de 1/12: comissão dividida por 12.']),
 dataset('contrato','Despesas','Contratos por cliente ou rede',[
  field('alvo_tipo','Tipo: cliente ou rede','target',key=True),field('codigo','Código',key=True),field('nome','Nome'),
  field('financeiro','Financeiro (%)','percent',False),field('logistico','Logístico (%)','percent',False),field('outros','Outros (%)','percent',False),
  field('total_aplicado','Total aplicado (%)','percent'),field('observacoes','Condições e observações','longtext',False)],['Total aplicado é parâmetro explícito: as notas textuais da planilha não serão interpretadas como percentuais. Prioridade entre cliente e rede ainda exige integração com o cálculo.']),
 dataset('pallet_valor','Despesas','Valor do pallet',[field('codigo','Identificador',key=True),field('valor','Valor (R$)','money')]),
 dataset('pallet_cliente','Despesas','Clientes que não devolvem pallet',[field('cliente','Código do cliente',key=True),field('nome','Nome')]),
 dataset('subproduto','Despesas','Classificação de subprodutos e óleos',[field('produto','Código do produto',key=True),field('descricao','Descrição'),field('classificacao','Classificação')]),
 dataset('aliquota','Despesas','Alíquotas',[field('tributo','Tributo',key=True),field('percentual','Alíquota (%)','percent')]),
 dataset('logistica_reversa','Despesas','Logística reversa por unidade, produto e UF',[
  field('unidade','Unidade',key=True),field('produto','Produto',key=True),field('uf','UF',key=True),field('descricao','Descrição'),field('valor_kg','Custo (R$/kg)','number')]),
 dataset('descarga','Despesas','Clientes que cobram descarga',[field('cliente','Código do cliente',key=True),field('nome','Nome'),field('valor_kg','Descarga (R$/kg)','number')]),
 dataset('cpv_produto','CPV','Custo industrial por produto',[
  field('produto','Código do produto',key=True),field('descricao','Descrição'),
  field('valor_kg','CPV (R$/kg)','number',precision=20),field('competencia_origem','Competência de origem','month'),field('origem','Origem / referência','longtext'),
  field('tipo_origem','Tipo industrial: FRANGO ou FARINHA',required=False),
  field('producao_kg','Produção do mês (kg)','number',False,precision=20,signed=True),
  field('materia_prima_total','Matéria-prima total (R$)','number',False,precision=20),
  field('embalagem_total','Custo total de embalagem (R$)','number',False,precision=20),
  field('embalagem_kg','Embalagem por kg (R$/kg)','number',False,precision=20),
  field('transformacao_total','Transformação total (R$)','number',False,precision=20),
  field('estoque_matriz_kg','Estoque matriz (kg)','number',False,precision=20,signed=True),
  field('logistica_mp_total','Farinha: logística MP (R$)','number',False,precision=20),
  field('manutencao_total','Farinha: manutenção transporte (R$)','number',False,precision=20),
  field('depreciacao_total','Farinha: depreciação transporte (R$)','number',False,precision=20)],
  ['CPV/kg alimenta o resultado projetado; as parcelas industriais alimentam os cálculos específicos do Mix. A competência identifica a origem, não filtra o cadastro. Histórico de janeiro–novembro/2026 preservado.']),
 dataset('despesa_fechamento','Despesas','Despesas do fechamento',[
  field('codigo','Tipo: ADMINISTRATIVA, FINANCEIRA, COMERCIAL_SEM_COMISSAO ou LOGISTICA',key=True),
  field('descricao','Descrição'),field('valor','Total mensal (R$)','money'),field('competencia_origem','Competência de origem','month'),field('origem','Origem / referência','longtext')],
  ['Totais oficiais de entrada do fechamento. O código calcula o desconto de pallet e o rateio; não cadastrar resultado final por produto.']),
 dataset('rendimento','Mix','Rendimentos',[
  field('celula','Identificador da entrada no modelo',key=True),field('descricao','Linha / rendimento'),
  field('valor','Coeficiente (0,10 = 10%)','number',precision=20),field('origem','Origem / referência','longtext')],
  ['Somente coeficientes de entrada. Somas e representatividades são calculadas pelo motor.']),
 dataset('formulacao','Mix','Formulações e insumos',[
  field('celula','Identificador da entrada no modelo',key=True),field('descricao','Fórmula / ingrediente / custo'),
  field('valor','Quantidade ou custo na unidade indicada','number',precision=20),field('origem','Origem / referência','longtext')],
  ['Quantidades e custos de entrada da fórmula. Totais e participações percentuais continuam calculados no código.']),
 dataset('mix_cenario','Mix','Cenário de produção',[
  field('codigo','Identificador',key=True),field('aves','Número de aves','integer'),
  field('peso_medio','Peso médio por ave (kg)','number',precision=20),field('origem','Origem / referência','longtext')],
  ['Cenário padrão do Mix. Os filtros de simulação não alteram o cadastro.']),
]
REGISTRY={c['slug']:c for c in CATALOG}

def natural_key(spec, data):
    import hashlib, json
    parts=[str(data[f['name']]).strip().casefold() for f in spec['fields'] if f['key']]
    return hashlib.sha256(json.dumps(parts,ensure_ascii=False).encode('utf-8')).hexdigest()

def validate(slug,data):
    spec=REGISTRY[slug]
    if not isinstance(data,dict) or set(data)-{f['name'] for f in spec['fields']}:raise ValueError('Campos desconhecidos no cadastro.')
    if slug=='calendario_folha':
        from .calendario import calendar_counts
        try:
            y,m=map(int,str(data.get('competencia')).split('-'));cal=calendar_counts(y,m,data.get('feriados_locais'))
        except (ValueError,TypeError):raise ValueError('Competência ou feriados locais inválidos.') from None
        data={**data,'dias_uteis':cal['dias_uteis'],'domingos_feriados':cal['domingos_feriados']}
    out={}
    for f in spec['fields']:
        v=data.get(f['name']);kind=f['kind']
        if v is None or v=='':
            if f['required']:raise ValueError('Preencha '+f['label']+'.')
            out[f['name']]=None;continue
        if kind in ('number','money','percent','integer'):
            if isinstance(v,(bool,float)) or not isinstance(v,(str,int,Decimal)):raise ValueError('Informe decimal como texto em '+f['label']+'.')
            try:n=Decimal(v)
            except InvalidOperation:raise ValueError('Número inválido em '+f['label']+'.') from None
            scale=0 if kind=='integer' else 2 if kind=='money' else f.get('precision',10)
            if not n.is_finite() or (n<0 and not f.get('signed')) or abs(n)>=Decimal('1000000000000000000') or n.normalize().as_tuple().exponent < -scale:raise ValueError('Valor ou precisão inválida em '+f['label']+'.')
            if kind=='percent' and n>100:raise ValueError('Percentual deve ficar entre 0 e 100.')
            out[f['name']]=n
        else:
            if not isinstance(v,str):raise ValueError('Texto inválido em '+f['label']+'.')
            v=v.strip()
            if not v or len(v)>(2000 if kind=='longtext' else 200):raise ValueError('Texto vazio ou longo em '+f['label']+'.')
            if kind=='target' and v not in ('cliente','rede'):raise ValueError('Tipo deve ser cliente ou rede.')
            if kind=='month':
                try:date.fromisoformat(v+'-01')
                except ValueError:raise ValueError('Competência inválida; use AAAA-MM.') from None
            if f['name']=='uf':
                v=v.upper()
                if v not in 'AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split():raise ValueError('UF inválida.')
            out[f['name']]=v
    if slug=='calendario_folha':
        import calendar
        y,m=map(int,out['competencia'].split('-'));days=calendar.monthrange(y,m)[1]
        if any(out[k]>days for k in ('dias_uteis','domingos_feriados','dias_periodo')) or out['dias_periodo']<1:raise ValueError('Dias incompatíveis com a competência.')
    if slug in ('folha_vendedor','folha_gestor'):
        for key in ('dsr_comissao','dsr_premio','base_encargos'):
            if out.get(key) is not None and out[key] not in (0,1):raise ValueError('Use 0 ou 1 em '+key+'.')
        if slug=='folha_vendedor' and out.get('adicional_modo') not in (None,'DIGITADO','UM_DOZE'):raise ValueError('Adicional deve ser DIGITADO ou UM_DOZE.')
        if slug=='folha_vendedor' and out.get('percentual_origem') not in (None,'FOLHA','COMISSAO_VENDEDOR'):raise ValueError('Origem do percentual deve ser FOLHA ou COMISSAO_VENDEDOR.')
        if slug=='folha_gestor' and out['nivel'] not in (1,2,3):raise ValueError('Nível do gestor deve ser 1, 2 ou 3.')
    if slug=='despesa_fechamento' and out['codigo'] not in ('ADMINISTRATIVA','FINANCEIRA','COMERCIAL_SEM_COMISSAO','LOGISTICA'):
        raise ValueError('Tipo de despesa de fechamento inválido.')
    if slug=='cpv_produto' and out.get('tipo_origem') not in (None,'FRANGO','FARINHA'):raise ValueError('Tipo industrial inválido.')
    if slug in ('rendimento','formulacao'):
        import re
        mix_ref=slug=='formulacao' and re.fullmatch(r'AnaliseMix![DEFIJ][1-9][0-9]?',out['celula'])
        if not mix_ref and not re.fullmatch(r'[CGKO][1-9][0-9]?',out['celula']):raise ValueError('Identificador de entrada inválido para o modelo.')
        if slug=='rendimento' and not out['celula'].startswith('C'):raise ValueError('Rendimento deve identificar um coeficiente da coluna C.')
        if slug=='formulacao' and out['celula'].startswith('C'):raise ValueError('Formulação deve identificar entrada G, K, O ou AnaliseMix!.')
    if slug=='mix_cenario' and (out['codigo']!='PADRAO' or out['aves']<1 or out['peso_medio']<=0):
        raise ValueError('Use cenário PADRAO, aves e peso médio positivos.')
    return out

def ddl():
    lines=['-- Proposta: executar somente após revisão e backup. Não altera tabelas atuais.',
           '-- Vigências usam intervalo [início, fim): o fim não pertence ao período.',
           'BEGIN;', '''CREATE FUNCTION comercial.cfop_param_validar_vigencia() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE conflito boolean;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended(TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME || ':' || NEW.chave, 0));
 EXECUTE format($query$SELECT EXISTS (SELECT 1 FROM %I.%I WHERE chave=$1 AND id<>$2 AND daterange(vigencia_inicio,vigencia_fim,'[)') && daterange($3,$4,'[)'))$query$, TG_TABLE_SCHEMA, TG_TABLE_NAME)
 INTO conflito USING NEW.chave, NEW.id, NEW.vigencia_inicio, NEW.vigencia_fim;
 IF conflito THEN RAISE EXCEPTION 'Vigências conflitantes para a mesma chave' USING ERRCODE='23505'; END IF;
 RETURN NEW;
END; $$;''']
    for c in CATALOG:
        cols=[]
        for f in c['fields']:
            typ=('numeric(38,20)' if f.get('precision')==20 else 'numeric(28,10)') if f['kind'] in ('money','number','percent','integer') else 'text'
            constraints=(' NOT NULL' if f['required'] else '')
            if typ.startswith('numeric') and not f.get('signed'):constraints+=' CHECK ('+f['name']+' >= 0)'
            if f['kind']=='percent':constraints+=' CHECK ('+f['name']+' <= 100)'
            if f['kind']=='integer':constraints+=' CHECK ('+f['name']+' = trunc('+f['name']+'))'
            cols.append(f['name']+' '+typ+constraints)
        lines.append('CREATE TABLE comercial.'+c['table']+' (\n id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),\n vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),\n motivo text NOT NULL, '+',\n '.join(cols)+',\n CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)\n);')
        lines.append('CREATE INDEX ON comercial.'+c['table']+' (chave,vigencia_inicio);')
        lines.append('CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.'+c['table']+' FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();')
    lines.append('CREATE TABLE comercial.cfop_param_evento (id bigserial PRIMARY KEY, cadastro text NOT NULL, registro_id uuid NOT NULL, usuario_id bigint NOT NULL, ocorrido_em timestamptz NOT NULL DEFAULT clock_timestamp(), motivo text NOT NULL, antes jsonb, depois jsonb NOT NULL);')
    lines.append('COMMIT;')
    return '\n\n'.join(lines)+'\n'
