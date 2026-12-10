"""Frete manual do Portal: substitui apenas tipo 1 sem frete da origem."""
from decimal import Decimal, localcontext
from .calculator import Rate, decimal
from .freight import invoice_key
from uuid import uuid5, NAMESPACE_URL


def decision_id(key):
    return uuid5(NAMESPACE_URL,'granja:frete_nf:'+str(tuple(key)))


def read_decisions(conn, keys):
    keys=list(keys)
    if not keys:return {}
    by_id={decision_id(key):key for key in keys}
    rows=conn.execute('''SELECT DISTINCT ON (registro_id) registro_id,depois,usuario_id,ocorrido_em
      FROM comercial.cfop_param_evento WHERE cadastro='frete_nf_decisao'
      AND registro_id=ANY(%s::uuid[]) ORDER BY registro_id,id DESC''',[list(by_id)]).fetchall()
    return {by_id[r['registro_id']]:r for r in rows}


def read_manuals(conn, keys):
    keys=sorted(set(keys))
    if not keys:return {}
    rows=conn.execute('''SELECT m.* FROM comercial.frete_manual_nf m
      JOIN unnest(%s::text[],%s::text[],%s::text[],%s::text[],%s::integer[])
      AS k(empresa,unidade,serie,nf,ano)
      ON m.empresa_contexto=k.empresa AND btrim(m.unidade_documento)=k.unidade
      AND btrim(m.serie)=k.serie AND btrim(m.nota_numero)=k.nf AND m.ano_nf=k.ano''',
      [list(v) for v in zip(*keys)]).fetchall()
    result={}
    for row in rows:
        key=(row['empresa_contexto'],row['unidade_documento'].strip(),row['serie'].strip(),row['nota_numero'].strip(),row['ano_nf'])
        if key in result:raise ValueError('Identificacao duplicada de frete manual.')
        result[key]=row
    for key,event in read_decisions(conn,keys).items():
        data=event['depois'];old=result.get(key)
        if data.get('acao')!='IGNORAR_ZERO':continue
        # Uma importacao/edicao posterior de frete positivo invalida a dispensa.
        if data.get('versao_manual')!=(old['versao'] if old else 0):continue
        result[key]=dict(frete_total=Decimal(0),versao=old['versao'] if old else 0,
                         ignorado=True,assinatura_nf=data['assinatura_nf'],
                         atualizado_por=event['usuario_id'],atualizado_em=event['ocorrido_em'])
    return result


def resolve_manual(item, full, manual):
    if manual is None:return None
    try:
        if not full:raise ValueError('NF integral nao encontrada.')
        weights=[decimal(r.get('peso')) for r in full]
        if any(w is None or w<=0 for w in weights):raise ValueError('Peso de item da NF invalido.')
        if len({str(r['data']) for r in full})!=1 or len({str(r.get('cliente') or '') for r in full})!=1:
            raise ValueError('NF com datas ou clientes diferentes.')
        if any(str(r.get('frete')).strip()!='1' or decimal(r.get('frete_kg')) not in (None,Decimal(0)) for r in full):
            raise ValueError('NF mistura tipos de frete ou frete original preenchido: revisar antes de informar um total por NF.')
        from .master_data import item_identity
        identities=[item_identity(r) for r in full]
        if len(set(identities))!=len(identities):raise ValueError('Itens da NF indistinguiveis.')
        if manual.get('ignorado'):
            from .master_data import invoice_signature
            if manual.get('assinatura_nf')!=invoice_signature(full):
                raise ValueError('A NF mudou apos confirmar frete zero. Revise a decisao.')
            return Rate(Decimal(0),'comercial.cfop_param_evento','Frete zero confirmado pelo operador (Ignorar)',
                        'manual_nf',dict(ignorado=True,assinatura_nf=manual['assinatura_nf'],
                        atualizado_por=manual.get('atualizado_por'),atualizado_em=manual.get('atualizado_em'),substitui_todo_frete=True))
        total=decimal(manual.get('frete_total'));weight=sum(weights,Decimal(0))
        if total is None or total<=0:raise ValueError('Total de frete manual invalido.')
        if type(manual.get('versao')) is not int or manual['versao']<1:raise ValueError('Versao do frete invalida.')
        with localcontext() as ctx:
            ctx.prec=38;rate=total/weight
        return Rate(rate,'comercial.frete_manual_nf','frete total manual / peso integral atual da NF','manual_nf',
                    dict(frete_total=total,peso_total_nf=weight,versao=manual['versao'],
                         atualizado_por=manual.get('atualizado_por'),atualizado_em=manual.get('atualizado_em'),substitui_todo_frete=True))
    except (ValueError,ArithmeticError,TypeError) as error:
        return Rate(None,'comercial.frete_manual_nf',str(error),'revisar_identificacao')
