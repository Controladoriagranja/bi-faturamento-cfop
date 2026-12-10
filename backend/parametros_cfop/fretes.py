"""Pendencias da base tratada e escrita no cadastro manual existente."""
from collections import defaultdict, Counter
from datetime import date
from decimal import Decimal
from uuid import uuid5, NAMESPACE_URL
import psycopg
import os
from fastapi import APIRouter, Request, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from psycopg.types.json import Jsonb
from frete_manual import Freight, Batch, save_batch, banco_escrita, public
from frete_manual_auth import authorize_frete
from bi_generic.comparativo_fob.master_repository import read_candidates, read_invoices, read_current, SALES_VIEW
from bi_generic.comparativo_fob.master_data import MasterCatalog, pending_rows, invoice_key, invoice_signature
from bi_generic.comparativo_fob.manual_freight import read_manuals

PREFIX='/api/comercial/fretes-operacionais'


class FreightEdit(Freight):
    assinatura_nf: str = Field(pattern=r'^[a-f0-9]{64}$')
    motivo: str = Field(min_length=5,max_length=500)


class EditBatch(BaseModel):
    model_config=ConfigDict(extra='forbid')
    fretes:list[FreightEdit]=Field(min_length=1,max_length=50)


def event_id(key):
    return uuid5(NAMESPACE_URL,'granja:frete_nf:'+str(tuple(key)))


def note_rows(conn,start,end):
    items=read_candidates(conn,start,end)
    invoices=read_invoices(conn,[invoice_key(i) for i in items])
    manuals=read_manuals(conn,invoices)
    catalog=MasterCatalog(read_current(conn,start,end),invoices=invoices,manuals=manuals)
    groups=defaultdict(list)
    for item,record in zip(items,pending_rows(items,invoices)):
        groups[invoice_key(item)].append((item,record))
    notes=[]
    for key,pairs in groups.items():
        full=invoices.get(key,[]);m=manuals.get(key)
        invalid=next((r.get('motivo') or 'Identificacao inconsistente.' for _,r in pairs if r['situacao']!='PENDENTE'),None)
        rates=[catalog.freight(i) for i,_ in pairs]
        if not invalid and (m or any(r.value is None for r in rates)):
            from bi_generic.comparativo_fob.manual_freight import resolve_manual
            check=resolve_manual(pairs[0][0],full,dict(frete_total=Decimal('1'),versao=1))
            if check.value is None:invalid=check.formula
        if invalid:
            status='REVISAR_IDENTIFICACAO';reason=invalid
        elif m:
            bad=next((r for r in rates if r.value is None),None)
            status='REVISAR_IDENTIFICACAO' if bad else 'PREENCHIDO'
            reason=bad.formula if bad else 'Frete manual aplicado pelo motor FOB.'
        elif all(r.value is not None for r in rates):
            status='COBERTO_CADASTRO';reason='Os itens ja possuem frete no cadastro operacional existente.'
        else:
            bad=next(r for r in rates if r.value is None)
            status='PENDENTE' if bad.status=='pendente_manual' else 'REVISAR_IDENTIFICACAO'
            reason='Informe o frete total desta NF.' if status=='PENDENTE' else bad.formula
        weight=pairs[0][1].get('peso_total_nf')
        notes.append(dict(empresa=key[0],unidade=key[1],serie=key[2],nf=key[3],ano_nf=key[4],
                          data=min(str(i['data']) for i,_ in pairs),cliente=pairs[0][0].get('cliente'),
                          peso_total_nf=weight,quantidade_itens=len(full),itens_tratados=len(pairs),
                          assinatura_nf=invoice_signature(full) if full else None,
                          frete_manual_total=m.get('frete_total') if m else None,
                          frete_manual_kg=(Decimal(str(m['frete_total']))/weight) if m and weight else None,
                          versao=m['versao'] if m else 0,status_frete=status,motivo=reason,
                          itens=[dict(produto=i.get('produto'),descricao=i.get('produto_descricao'),peso=i.get('peso'),
                                      cfop=i.get('cfop'),frete_original=i.get('frete_kg'),status=r.status,frete_aplicado=r.value)
                                 for (i,_),r in zip(pairs,rates)],
                          itens_nf=[dict(produto=i.get('produto'),descricao=i.get('produto_descricao'),peso=i.get('peso'),
                                         cfop=i.get('cfop'),frete_original=i.get('frete_kg'),frete_aplicado=None) for i in full]))
    return sorted(notes,key=lambda r:(r['data'],r['empresa'],r['unidade'],r['serie'],r['nf']))


def save_operational(conn,batch,actor):
    keys=[f.key for f in batch.fretes]
    if len(set(keys))!=len(keys):raise HTTPException(422,'NF duplicada no lote.')
    results=[]
    for item in sorted(batch.fretes,key=lambda f:f.key):
        if item.unidade=='102':raise HTTPException(422,'Januaria usa custo mensal para tipo 1 e zero para tipos maiores que 1.')
        if len(item.motivo.strip())<5:raise HTTPException(422,'Informe o motivo do preenchimento.')
        conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',['frete_nf:'+str(item.key)])
        # Valida na mesma transacao que grava. Bloqueia alteracao dos itens lidos.
        full=conn.execute('''SELECT * FROM comercial.faturamento_cfop WHERE empresa_contexto=%s
          AND btrim(unidade_documento)=%s AND btrim(serie)=%s AND btrim(nota_numero)=%s
          AND extract(year FROM data)::integer=%s FOR SHARE''',item.key).fetchall()
        if not full or invoice_signature(full)!=item.assinatura_nf:
            raise HTTPException(409,'A NF mudou desde a consulta. Consulte novamente antes de salvar.')
        eligible=conn.execute('SELECT id FROM '+SALES_VIEW+''' WHERE empresa_contexto=%s
          AND btrim(unidade_documento)=%s AND btrim(serie)=%s AND btrim(nota_numero)=%s
          AND extract(year FROM data)::integer=%s AND btrim(frete)='1'
          AND coalesce(frete_kg,0)=0 LIMIT 1''',item.key).fetchone()
        if not eligible:raise HTTPException(409,'A NF nao possui mais frete a preencher na base tratada.')
        old=conn.execute('''SELECT * FROM comercial.frete_manual_nf WHERE empresa_contexto=%s
          AND unidade_documento=%s AND serie=%s AND nota_numero=%s AND ano_nf=%s FOR UPDATE''',item.key).fetchone()
        if (old['versao'] if old else 0)!=item.versao:raise HTTPException(409,'Frete alterado por outra pessoa. Atualize a consulta.')
        # Revalida todas as identidades/itens, inclusive pesos, antes de salvar.
        from bi_generic.comparativo_fob.manual_freight import resolve_manual
        check=resolve_manual(full[0],full,dict(frete_total=item.frete_total,versao=max(1,item.versao)))
        if check.value is None:raise HTTPException(422,check.formula)
        if old and Decimal(str(old['frete_total']))==item.frete_total:
            results.append(dict(empresa=item.empresa,unidade=item.unidade,serie=item.serie,nf=item.nf,ano_nf=item.ano_nf,sem_alteracao=True));continue
        fields={name:getattr(item,name) for name in Freight.model_fields}
        saved=save_batch(conn,conn,Batch(fretes=[Freight(**fields)]),str(actor))[0]
        conn.execute('''INSERT INTO comercial.cfop_param_evento
          (cadastro,registro_id,usuario_id,motivo,antes,depois) VALUES (%s,%s,%s,%s,%s,%s)''',
          ['frete_nf',event_id(item.key),int(actor),item.motivo.strip(),Jsonb(json_value(old)) if old else None,Jsonb(json_value(dict(saved,assinatura_nf=item.assinatura_nf)))])
        results.append(saved)
    return results


def json_value(value):
    if isinstance(value,dict):return {k:json_value(v) for k,v in value.items()}
    if isinstance(value,list):return [json_value(v) for v in value]
    if value is None or isinstance(value,(str,int,bool)):return value
    return str(value)


def criar_router_fretes_operacionais(banco):
    router=APIRouter(prefix=PREFIX,tags=['Fretes operacionais'])
    @router.get('')
    def listar(request:Request,data_inicio:date,data_fim:date,unidade:str=Query('',pattern=r'^(10|111|180)?$'),
               busca:str=Query('',max_length=100),status:str=Query('PENDENTE',pattern=r'^(PENDENTE|PREENCHIDO|REVISAR_IDENTIFICACAO|COBERTO_CADASTRO|TODOS)$'),
               pagina:int=Query(1,ge=1,le=10000),tamanho:int=Query(30,ge=1,le=100)):
        authorize_frete(request)
        if os.getenv('FOB_MASTER_ENABLED','0')!='1':raise HTTPException(409,'Fretes operacionais exigem FOB_MASTER_ENABLED=1 para aplicar os valores no calculo.')
        if not 0<=(data_fim-data_inicio).days<=31:raise HTTPException(422,'Consulte um intervalo de ate 32 dias.')
        try:
            with banco() as conn:notes=note_rows(conn,data_inicio,data_fim)
            if unidade:notes=[n for n in notes if n['unidade']==unidade]
            if busca:notes=[n for n in notes if busca.casefold() in (' '.join(str(n.get(k) or '') for k in ('nf','cliente','serie'))).casefold()]
            summary=dict(Counter(n['status_frete'] for n in notes))
            if status!='TODOS':notes=[n for n in notes if n['status_frete']==status]
            return public(dict(notas=notes[(pagina-1)*tamanho:pagina*tamanho],total=len(notes),pagina=pagina,tamanho=tamanho,resumo=summary,
                               fonte=SALES_VIEW,regra_januaria='Tipo 1: custo mensal; tipos maiores que 1: zero.'))
        except psycopg.Error:raise HTTPException(503,'Nao foi possivel consultar a base tratada e os fretes.') from None
        except (ValueError,ArithmeticError) as e:raise HTTPException(422,str(e)) from None
    @router.put('')
    def salvar(request:Request,body:EditBatch):
        actor=authorize_frete(request)
        if os.getenv('FOB_MASTER_ENABLED','0')!='1':raise HTTPException(409,'Fretes operacionais exigem FOB_MASTER_ENABLED=1 para aplicar os valores no calculo.')
        try:
            with banco_escrita() as conn:result=save_operational(conn,body,int(actor))
            return dict(ok=True,fretes=public(result))
        except (psycopg.errors.SerializationFailure,psycopg.errors.DeadlockDetected,psycopg.errors.LockNotAvailable):
            raise HTTPException(409,'Conflito de atualizacao. Consulte as notas novamente.') from None
        except psycopg.Error:raise HTTPException(503,'Gravacao nao confirmada. Consulte novamente antes de reenviar.') from None
    @router.get('/historico')
    def historico(request:Request,empresa:str,unidade:str,serie:str,nf:str,ano_nf:int):
        authorize_frete(request)
        with banco() as conn:
            rows=conn.execute('SELECT usuario_id,ocorrido_em,motivo,antes,depois FROM comercial.cfop_param_evento WHERE cadastro=%s AND registro_id=%s ORDER BY id DESC LIMIT 100',['frete_nf',event_id((empresa,unidade,serie,nf,ano_nf))]).fetchall()
        return json_value(dict(eventos=rows))
    return router
