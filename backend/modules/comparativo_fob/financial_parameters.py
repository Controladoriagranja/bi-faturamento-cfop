"""Parâmetros oficiais atuais de fechamento e Mix; histórico permanece mensal."""
from copy import deepcopy
from datetime import date
from pathlib import Path
import json

TABLES=('cpv_produto','despesa_fechamento','rendimento','formulacao','mix_cenario')

def read_current(conn):
    names=['comercial.cfop_param_'+name for name in TABLES]
    existing=conn.execute('SELECT name,to_regclass(name)::text objeto FROM unnest(%s::text[]) name',[names]).fetchall()
    present={r['name'] for r in existing if r['objeto']}
    return {kind:conn.execute('SELECT * FROM comercial.cfop_param_'+kind+' WHERE vigencia_fim IS NULL ORDER BY chave,id').fetchall()
            if 'comercial.cfop_param_'+kind in present else [] for kind in TABLES}

def extend_months(conn,start,end,months):
    if end<date(2026,12,1):return months
    data=read_current(conn)
    if not any(data.values()):return months
    expenses={r['codigo']:str(r['valor']) for r in data['despesa_fechamento']}
    required={'ADMINISTRATIVA','FINANCEIRA','COMERCIAL_SEM_COMISSAO','LOGISTICA'}
    if not required<=expenses.keys():return months  # Não inventar um fechamento incompleto.
    cpv={str(r['produto']).lstrip('0') or '0':dict(cpv_kg=str(r['valor_kg']),descricao=r['descricao'],
        origem='comercial.cfop_param_cpv_produto / '+r['origem'],registro=str(r['id']),versao=r['versao']) for r in data['cpv_produto']}
    cells={}
    for kind in ('rendimento','formulacao'):
        for row in data[kind]:
            sheet,ref=row['celula'].split('!',1) if '!' in row['celula'] else ('RendimentosXFormulacoes',row['celula'])
            cells.setdefault(sheet,{})[ref]=str(row['valor'])
    scenario=next((r for r in data['mix_cenario'] if r['codigo']=='PADRAO'),None)
    if scenario:cells.setdefault('AnaliseMix',{}).update(C4=str(scenario['aves']),C5=str(scenario['peso_medio']))
    components={}
    common={'G':'producao_kg','K':'materia_prima_total','M':'embalagem_total','N':'embalagem_kg'}
    for row in data['cpv_produto']:
        kind=row.get('tipo_origem')
        if kind not in ('FRANGO','FARINHA'):continue
        sheet='CPV-Frango' if kind=='FRANGO' else 'CPV-Farinha'
        fields={**common,**({'AG':'transformacao_total','CZ':'estoque_matriz_kg'} if kind=='FRANGO' else
                {'AK':'transformacao_total','W':'logistica_mp_total','X':'manutencao_total','Y':'depreciacao_total'})}
        components.setdefault(sheet,{})[str(row['produto']).lstrip('0') or '0']={col:str(row[field]) for col,field in fields.items() if row.get(field) is not None}
    rules=json.loads(Path(__file__).with_name('financial_rules.json').read_text(encoding='utf-8'))
    current=max(start.replace(day=1),date(2026,12,1))
    result=deepcopy(months)
    while current<=end:
        stamp=current.strftime('%Y-%m')
        content=dict(competencia=stamp,cpv=cpv,despesas=dict(despesa_administrativa=expenses['ADMINISTRATIVA'],
            despesa_financeira=expenses['FINANCEIRA'],comercial_sem_comissao=expenses['COMERCIAL_SEM_COMISSAO'],logistica_total=expenses['LOGISTICA']),
            regra=rules,origem_cpv=dict(arquivo='comercial.cfop_param_cpv_produto'),
            origem_despesas=dict(arquivo='comercial.cfop_param_despesa_fechamento'),
            mix=dict(cells=cells,cpv_components=components,estado='PARAMETROS_ATUAIS',origem='comercial.cfop_param_rendimento + cfop_param_formulacao + cfop_param_mix_cenario + cfop_param_cpv_produto',bloqueios={}))
        result[stamp]=dict(competencia=current,conteudo=content,versao=max([r['versao'] for group in data.values() for r in group],default=1),lote=None,
            modo='parametros_atuais',origens=[dict(tabela='cfop_param_'+kind,id=str(r['id']),versao=r['versao'],origem=r.get('origem')) for kind,group in data.items() for r in group])
        current=date(current.year+(current.month==12),current.month%12+1,1)
    return result
