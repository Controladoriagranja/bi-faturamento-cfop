"""Carga inicial explicita e idempotente, sem sobrescrever edicoes do Portal.

Nao e um robo recorrente: usa um arquivo aprovado para iniciar os cadastros.
O Excel e lido sem modificacao; nao importa faturamento nem resultados FOB.
"""
import argparse
import hashlib
import json
from pathlib import Path
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date
from uuid import uuid4
import os
from .catalog import CATALOG, REGISTRY, validate, natural_key
from fob.workbook import extract
from alimentacao_fob.configuracao import load_config, connect, safe_error
from psycopg.types.json import Jsonb


def serial(value):
    if isinstance(value,dict):return {k:serial(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [serial(v) for v in value]
    if value is None or isinstance(value,(str,int,bool)):return value
    return str(value)


def prepare(source):
    sheets=extract(source,['De-Para','CondPagamento','CidadesComVendaANeRA','Comiss','Despesas'],1500)
    candidates=[];pending=[]
    def add(slug,sheet,row,mapping,static=None):
        cells=sheets[sheet]['rows'][str(row)];data=dict(static or {});origin={}
        try:
            for f in REGISTRY[slug]['fields']:
                if f['name'] in data:continue
                col=mapping[f['name']];cell=cells.get(col,{})
                origin[f['name']]=dict(celula=col+str(row),**cell)
                v=cell.get('v')
                if cell.get('t')=='e':raise ValueError('Celula com erro: '+col+str(row))
                if f['kind'] in ('number','money','percent','integer') and v is not None:
                    try:
                        n=Decimal(v)
                    except InvalidOperation:
                        if slug=='contrato' and not f['required']:
                            data[f['name']]=None;continue
                        raise ValueError('Texto em campo numerico: '+col+str(row)) from None
                    if f['kind']=='percent':n*=100
                    scale=0 if f['kind']=='integer' else 2 if f['kind']=='money' else 10
                    v=format(n.quantize(Decimal(1).scaleb(-scale),rounding=ROUND_HALF_UP),'f')
                data[f['name']]=v
            if slug=='contrato':
                notes=[col+str(row)+': '+str(cells[col]['v']) for col in mapping.values() if col in cells and cells[col].get('t') in ('s','str') and col not in (mapping['codigo'],mapping['nome'])]
                data['observacoes']='; '.join(notes) or None
            clean=validate(slug,data)
            candidates.append(dict(cadastro=slug,dados=serial(clean),origem=dict(aba=sheet,linha=row,campos=origin)))
        except (ValueError,InvalidOperation) as exc:
            pending.append(dict(cadastro=slug,aba=sheet,linha=row,motivo=str(exc),dados=serial(data)))
    for name,info in sheets.items():
        for r,cells in info['rows'].items():
            row=int(r)
            if name=='De-Para' and row>=3 and cells.get('B',{}).get('v') is not None:add('produto_familia',name,row,dict(produto='B',familia='C'))
            if name=='CondPagamento' and row>=5 and cells.get('B',{}).get('v') is not None:add('condicao_pagamento',name,row,dict(codigo='B',dias='C'))
            if name=='CidadesComVendaANeRA' and row>=3 and cells.get('B',{}).get('v') is not None:add('cidade_regiao',name,row,dict(cidade='B',regiao='C'))
            if name.startswith('Comiss') and row>=5 and cells.get('E',{}).get('v') is not None:
                if str(cells['E']['v']).isdigit():add('folha_vendedor',name,row,dict(vendedor='E',nome='F',vendedor_pai='G',superior_1='B',superior_2='C',superior_3='D',salario='H',premio='I',comissao='J',adicional_rca='K'))
            if name!='Despesas' or row<4:continue
            groups=[('estado','B',dict(uf='B',descricao='C',frete_kg='D',comissao='E')),
                    ('comissao_vendedor','G',dict(vendedor='G',nome='H',comissao='I',canal='K',vendedor_pai='L')),
                    ('comissao_cd','N',dict(unidade='N',descricao='O',comissao='P')),
                    ('pallet_cliente','AG',dict(cliente='AG',nome='AH')),
                    ('subproduto','AL',dict(produto='AL',descricao='AM',classificacao='AN')),
                    ('aliquota','AP',dict(tributo='AP',percentual='AQ')),
                    ('descarga','BG',dict(cliente='BG',nome='BH',valor_kg='BI')),
                    ('logistica_reversa','AT',dict(unidade='AT',produto='AU',descricao='AV',uf='AW',valor_kg='AX')),
                    ('logistica_reversa','BA',dict(unidade='BA',produto='BB',descricao='BC',uf='BD',valor_kg='BE'))]
            for slug,key,mapping in groups:
                if cells.get(key,{}).get('v') is not None:add(slug,name,row,mapping)
            for target,cols in [('rede',['S','T','U','V','W','X']),('cliente',['Z','AA','AB','AC','AD','AE'])]:
                if cells.get(cols[0],{}).get('v') is not None:
                    mapping=dict(zip(['codigo','nome','financeiro','logistico','outros','total_aplicado'],cols));mapping['observacoes']=cols[0]
                    add('contrato',name,row,mapping,dict(alvo_tipo=target))
    # Valor global do pallet e calendario: referencias explicitas, sem adivinhar periodo.
    add('pallet_valor','Despesas',3,dict(valor='AI'),dict(codigo='PADRAO'))
    commission=next(n for n in sheets if n.startswith('Comiss'))
    add('calendario_folha',commission,2,dict(dias_uteis='H'),dict(competencia='2026-12',domingos_feriados=sheets[commission]['rows']['3']['H']['v'],dias_periodo=sheets[commission]['rows']['3']['K']['v']))
    groups={}
    for item in candidates:
        key=(item['cadastro'],natural_key(REGISTRY[item['cadastro']],item['dados']))
        groups.setdefault(key,[]).append(item)
    accepted=[]
    for (slug,key),items in groups.items():
        if any(item['dados']!=items[0]['dados'] for item in items):
            pending.append(dict(cadastro=slug,motivo='Chave duplicada com valores diferentes no Excel',origens=items));continue
        first=items[0];first['chave']=key;first['origens']=[i['origem'] for i in items];accepted.append(first)
    return dict(arquivo=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),registros=accepted,pendencias=pending,
                fora_do_catalogo=['Valores de superiores sem codigo na aba Comissao e aliquotas de encargos R3:AB3 nao fazem parte das 15 tabelas atuais.'])


def run(source, output, apply=False):
    output.mkdir(parents=True,exist_ok=True)
    preview=prepare(source)
    (output/'previa.json').write_text(json.dumps(preview,ensure_ascii=False,indent=2),encoding='utf-8')
    load_config()
    with connect() as c:
        backup={spec['slug']:c.execute('SELECT * FROM comercial.'+spec['table']+' ORDER BY chave,versao').fetchall() for spec in CATALOG}
        backup['eventos']=c.execute('SELECT * FROM comercial.cfop_param_evento ORDER BY id').fetchall()
    target=output/'backup-banco-antes.json'
    if not target.exists():target.write_text(json.dumps(serial(backup),ensure_ascii=False,indent=2),encoding='utf-8')
    stats=dict(prontos=len(preview['registros']),pendentes=len(preview['pendencias']),importados=0,ja_existentes=0,conflitos_banco=0)
    for item in preview['registros']:
        existing=[r for r in backup[item['cadastro']] if r['chave']==item['chave'] and r['vigencia_fim'] is None]
        if existing:
            stats['ja_existentes']+=1
            if any(str(existing[0].get(k))!=str(v) for k,v in item['dados'].items() if v is not None):
                # Comparacao canonica, respeitando escala decimal do banco.
                current=validate(item['cadastro'],{f['name']:existing[0][f['name']] for f in REGISTRY[item['cadastro']]['fields']})
                proposed=validate(item['cadastro'],item['dados'])
                if current!=proposed:stats['conflitos_banco']+=1
    if apply:
        actor=int(os.environ.get('FOB_ROBOT_ACTOR_ID','0'))
        if actor!=900000000006:raise ValueError('Ator tecnico de carga nao confirmado.')
        with connect(env='FOB_PG_WRITE_DSN',write=True) as c:
            with c.transaction():
                for item in preview['registros']:
                    spec=REGISTRY[item['cadastro']];table='comercial.'+spec['table'];key=item['chave']
                    c.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',[table+':'+key])
                    if c.execute(f'SELECT id FROM {table} WHERE chave=%s AND vigencia_fim IS NULL',[key]).fetchone():continue
                    version=c.execute(f'SELECT COALESCE(max(versao),0)+1 AS n FROM {table} WHERE chave=%s',[key]).fetchone()['n']
                    cols=['id','chave','versao','vigencia_inicio','criado_por','motivo']+[f['name'] for f in spec['fields']]
                    reason='Carga inicial autorizada: '+source.name+' | '+item['origem']['aba']+' linha '+str(item['origem']['linha'])+' | sha256 '+preview['sha256']
                    values=[uuid4(),key,version,date.today(),actor,reason]+[item['dados'][f['name']] for f in spec['fields']]
                    row=c.execute(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join(['%s']*len(cols))}) RETURNING *",values).fetchone()
                    logged=serial(row);logged['origem_carga']=dict(sha256=preview['sha256'],origens=item['origens'])
                    c.execute('INSERT INTO comercial.cfop_param_evento(cadastro,registro_id,usuario_id,motivo,antes,depois) VALUES(%s,%s,%s,%s,NULL,%s)',[item['cadastro'],row['id'],actor,reason,Jsonb(logged)])
                    stats['importados']+=1
    (output/('resultado-importacao.json' if apply else 'resultado-previa.json')).write_text(json.dumps(stats,indent=2),encoding='utf-8')
    print(json.dumps(stats))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('arquivo',type=Path);parser.add_argument('--saida',type=Path,required=True);parser.add_argument('--aplicar',action='store_true');args=parser.parse_args()
    try:run(args.arquivo,args.saida,args.aplicar)
    except Exception as e:print(safe_error(e));raise SystemExit(1)
