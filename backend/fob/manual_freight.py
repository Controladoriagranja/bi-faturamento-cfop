"""Frete manual do Portal: substitui apenas tipo 1 sem frete da origem."""
from decimal import Decimal, localcontext
from .calculator import Rate, decimal
from .freight import invoice_key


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
