"""Pendencias da base tratada e escrita no cadastro manual existente."""
from collections import defaultdict, Counter
from datetime import date
from decimal import Decimal, localcontext, ROUND_HALF_UP
from uuid import uuid5, NAMESPACE_URL
import psycopg
import os
from fastapi import APIRouter, Request, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator
from typing import Literal
from psycopg.types.json import Jsonb
from frete_manual import Freight, Batch, save_batch, banco_escrita, public
from frete_manual_auth import authorize_frete
from bi_generic.comparativo_fob.master_repository import read_candidates, read_invoices, read_current, SALES_VIEW
from bi_generic.comparativo_fob.master_data import MasterCatalog, pending_rows, invoice_key, invoice_signature
from bi_generic.comparativo_fob.manual_freight import read_manuals,read_decisions

PREFIX='/api/comercial/fretes-operacionais'


class FreightEdit(Freight):
    frete_total: Decimal | None = Field(default=None,gt=0,max_digits=18,decimal_places=2,allow_inf_nan=False)
    frete_kg: Decimal | None = Field(default=None,gt=0,max_digits=18,decimal_places=10,allow_inf_nan=False)
    versao_decisao: int = Field(default=0,ge=0,strict=True)
    assinatura_nf: str = Field(pattern=r'^[a-f0-9]{64}$')
    motivo: str = Field(min_length=5,max_length=500)

    @field_validator('frete_kg',mode='before')
    @classmethod
    def decimal_not_bool(cls,value):
        if isinstance(value,bool):raise ValueError('Frete/kg invalido.')
        return value

    @model_validator(mode='after')
    def one_value(self):
        if (self.frete_kg is None)==(self.frete_total is None):
            raise ValueError('Informe somente frete_kg ou frete_total.')
        return self


class IgnoreInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    empresa: str = Field(min_length=1,max_length=100)
    unidade: Literal['10','111','180']
    serie: str = Field(min_length=1,max_length=100)
    nf: str = Field(min_length=1,max_length=100)
    ano_nf: int = Field(ge=2000,le=2100,strict=True)
    versao: int = Field(ge=0,strict=True)
    versao_decisao: int = Field(default=0,ge=0,strict=True)
    assinatura_nf: str = Field(pattern=r'^[a-f0-9]{64}$')
    motivo: str = Field(min_length=5,max_length=500)

    @field_validator('empresa','serie','nf')
    @classmethod
    def exact(cls,value):return Freight.exact_identifier(value)

    @property
    def key(self):return (self.empresa,self.unidade,self.serie,self.nf,self.ano_nf)


class EditBatch(BaseModel):
    model_config=ConfigDict(extra='forbid')
    fretes:list[FreightEdit]=Field(min_length=1,max_length=50)


def event_id(key):
    return uuid5(NAMESPACE_URL,'granja:frete_nf:'+str(tuple(key)))


def decision_version(event):
    return event['depois'].get('versao_decisao',0) if event else 0


def record_decision(conn,item,actor,old,action):
    data=dict(acao=action,assinatura_nf=item.assinatura_nf,versao_manual=item.versao,
              versao_decisao=decision_version(old)+1,chave=list(item.key))
    conn.execute('''INSERT INTO comercial.cfop_param_evento
      (cadastro,registro_id,usuario_id,motivo,antes,depois) VALUES (%s,%s,%s,%s,%s,%s)''',
      ['frete_nf_decisao',event_id(item.key),int(actor),item.motivo.strip(),
       Jsonb(old['depois']) if old else None,Jsonb(data)])


def lock_note(conn,item,reader=None):
    # O escritor nao precisa de SELECT/UPDATE no faturamento original.
    # A assinatura e revalidada pelo motor ao aplicar uma decisao de frete zero.
    reader=reader if reader is not None else conn
    if len(item.motivo.strip())<5:raise HTTPException(422,'Informe o motivo da decisao.')
    conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',['frete_nf:'+str(item.key)])
    full=reader.execute('''SELECT * FROM comercial.faturamento_cfop WHERE empresa_contexto=%s
      AND btrim(unidade_documento)=%s AND btrim(serie)=%s AND btrim(nota_numero)=%s
      AND extract(year FROM data)::integer=%s''',item.key).fetchall()
    if not full or invoice_signature(full)!=item.assinatura_nf:
        raise HTTPException(409,'A NF mudou desde a consulta. Consulte novamente antes de salvar.')
    eligible=reader.execute('SELECT id FROM '+SALES_VIEW+''' WHERE empresa_contexto=%s
      AND btrim(unidade_documento)=%s AND btrim(serie)=%s AND btrim(nota_numero)=%s
      AND extract(year FROM data)::integer=%s AND btrim(frete)='1'
      AND coalesce(frete_kg,0)=0 LIMIT 1''',item.key).fetchone()
    if not eligible:raise HTTPException(409,'A NF nao possui mais frete a preencher na base tratada.')
    old=conn.execute('''SELECT * FROM comercial.frete_manual_nf WHERE empresa_contexto=%s
      AND unidade_documento=%s AND serie=%s AND nota_numero=%s AND ano_nf=%s FOR UPDATE''',item.key).fetchone()
    if (old['versao'] if old else 0)!=item.versao:
        raise HTTPException(409,'Frete alterado por outra pessoa. Atualize a consulta.')
    decision=read_decisions(conn,[item.key]).get(item.key)
    if decision_version(decision)!=item.versao_decisao:
        raise HTTPException(409,'A decisao de frete mudou. Atualize a consulta.')
    return full,old,decision


def note_rows(conn,start,end):
    items=read_candidates(conn,start,end)
    invoices=read_invoices(conn,[invoice_key(i) for i in items])
    manuals=read_manuals(conn,invoices)
    decisions=read_decisions(conn,invoices)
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
        elif m and m.get('ignorado'):
            bad=next((r for r in rates if r.value is None),None)
            status='REVISAR_IDENTIFICACAO' if bad else 'IGNORADO'
            reason=bad.formula if bad else 'Frete zero confirmado pelo operador. Pode preencher um valor para substituir a decisao.'
        elif m:
            bad=next((r for r in rates if r.value is None),None)
            status='REVISAR_IDENTIFICACAO' if bad else 'PREENCHIDO'
            reason=bad.formula if bad else 'Frete manual aplicado pelo motor FOB.'
        elif all(r.value is not None for r in rates):
            status='COBERTO_CADASTRO';reason='Os itens ja possuem frete no cadastro operacional existente.'
        else:
            bad=next(r for r in rates if r.value is None)
            status='PENDENTE' if bad.status=='pendente_manual' else 'REVISAR_IDENTIFICACAO'
            reason='Informe o frete por kg desta NF.' if status=='PENDENTE' else bad.formula
        weight=pairs[0][1].get('peso_total_nf')
        notes.append(dict(empresa=key[0],unidade=key[1],serie=key[2],nf=key[3],ano_nf=key[4],
                          data=min(str(i['data']) for i,_ in pairs),cliente=pairs[0][0].get('cliente'),
                          peso_total_nf=weight,quantidade_itens=len(full),itens_tratados=len(pairs),
                          assinatura_nf=invoice_signature(full) if full else None,
                          frete_manual_total=m.get('frete_total') if m else None,
                          frete_manual_kg=(Decimal(str(m['frete_total']))/weight) if m and weight else None,
                          versao=m['versao'] if m else 0,versao_decisao=decision_version(decisions.get(key)),status_frete=status,motivo=reason,
                          itens=[dict(produto=i.get('produto'),descricao=i.get('produto_descricao'),peso=i.get('peso'),
                                      cfop=i.get('cfop'),frete_original=i.get('frete_kg'),status=r.status,frete_aplicado=r.value)
                                 for (i,_),r in zip(pairs,rates)],
                          itens_nf=[dict(produto=i.get('produto'),descricao=i.get('produto_descricao'),peso=i.get('peso'),
                                         cfop=i.get('cfop'),frete_original=i.get('frete_kg'),frete_aplicado=None) for i in full]))
    return sorted(notes,key=lambda r:(r['data'],r['empresa'],r['unidade'],r['serie'],r['nf']))


def save_operational(conn,batch,actor,reader=None):
    reader=reader if reader is not None else conn
    keys=[f.key for f in batch.fretes]
    if len(set(keys))!=len(keys):raise HTTPException(422,'NF duplicada no lote.')
    results=[]
    for item in sorted(batch.fretes,key=lambda f:f.key):
        if item.unidade=='102':raise HTTPException(422,'Januaria usa custo mensal para tipo 1 e zero para tipos maiores que 1.')
        full,old,decision=lock_note(conn,item,reader)
        from bi_generic.comparativo_fob.manual_freight import resolve_manual
        validity=resolve_manual(full[0],full,dict(frete_total=Decimal(1),versao=1))
        if validity.value is None:raise HTTPException(422,validity.formula)
        with localcontext() as ctx:
            ctx.prec=50
            weight=sum((Decimal(str(r['peso'])) for r in full),Decimal(0))
            if weight!=item.peso_total_nf:raise HTTPException(409,'O peso da NF mudou. Consulte novamente.')
            total=(item.frete_kg*weight).quantize(Decimal('.01'),rounding=ROUND_HALF_UP) if item.frete_kg is not None else item.frete_total
        if total<=0 or total>=Decimal('10000000000000000'):
            raise HTTPException(422,'O frete/kg informado gera um total fora do intervalo monetario permitido.')
        # Revalida todas as identidades/itens, inclusive pesos, antes de salvar.
        check=resolve_manual(full[0],full,dict(frete_total=total,versao=max(1,item.versao)))
        if check.value is None:raise HTTPException(422,check.formula)
        ignored=decision and decision['depois'].get('acao')=='IGNORAR_ZERO'
        if old and Decimal(str(old['frete_total']))==total and not ignored:
            results.append(dict(empresa=item.empresa,unidade=item.unidade,serie=item.serie,nf=item.nf,ano_nf=item.ano_nf,sem_alteracao=True));continue
        fields={name:getattr(item,name) for name in Freight.model_fields}
        fields['frete_total']=total
        saved=save_batch(reader,conn,Batch(fretes=[Freight(**fields)]),str(actor))[0]
        if ignored:record_decision(conn,item,actor,decision,'APLICAR_MANUAL')
        conn.execute('''INSERT INTO comercial.cfop_param_evento
          (cadastro,registro_id,usuario_id,motivo,antes,depois) VALUES (%s,%s,%s,%s,%s,%s)''',
          ['frete_nf',event_id(item.key),int(actor),item.motivo.strip(),Jsonb(json_value(old)) if old else None,Jsonb(json_value(dict(saved,assinatura_nf=item.assinatura_nf,frete_kg_informado=item.frete_kg)))])
        results.append(saved)
    return results


def ignore_note(conn,item,actor,reader=None):
    full,old,decision=lock_note(conn,item,reader)
    from bi_generic.comparativo_fob.manual_freight import resolve_manual
    check=resolve_manual(full[0],full,dict(ignorado=True,assinatura_nf=item.assinatura_nf))
    if check.value is None:raise HTTPException(422,check.formula)
    if (decision and decision['depois'].get('acao')=='IGNORAR_ZERO'
            and decision['depois'].get('versao_manual')==item.versao):
        return dict(ok=True,sem_alteracao=True,status_frete='IGNORADO')
    record_decision(conn,item,actor,decision,'IGNORAR_ZERO')
    return dict(ok=True,status_frete='IGNORADO',frete_kg='0')


def json_value(value):
    if isinstance(value,dict):return {k:json_value(v) for k,v in value.items()}
    if isinstance(value,list):return [json_value(v) for v in value]
    if value is None or isinstance(value,(str,int,bool)):return value
    return str(value)


def criar_router_fretes_operacionais(banco):
    router=APIRouter(prefix=PREFIX,tags=['Fretes operacionais'])
    @router.get('')
    def listar(request:Request,data_inicio:date,data_fim:date,unidade:str=Query('',pattern=r'^(10|111|180)?$'),
               busca:str=Query('',max_length=100),status:str=Query('PENDENTE',pattern=r'^(PENDENTE|PREENCHIDO|IGNORADO|REVISAR_IDENTIFICACAO|COBERTO_CADASTRO|TODOS)$'),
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
            with banco() as reader,banco_escrita() as conn:result=save_operational(conn,body,int(actor),reader)
            return dict(ok=True,fretes=public(result))
        except (psycopg.errors.SerializationFailure,psycopg.errors.DeadlockDetected,psycopg.errors.LockNotAvailable):
            raise HTTPException(409,'Conflito de atualizacao. Consulte as notas novamente.') from None
        except psycopg.Error:raise HTTPException(503,'Gravacao nao confirmada. Consulte novamente antes de reenviar.') from None
    @router.put('/ignorar')
    def ignorar(request:Request,body:IgnoreInput):
        actor=authorize_frete(request)
        if os.getenv('FOB_MASTER_ENABLED','0')!='1':raise HTTPException(409,'Fretes operacionais exigem FOB_MASTER_ENABLED=1.')
        try:
            with banco() as reader,banco_escrita() as conn:return ignore_note(conn,body,int(actor),reader)
        except (psycopg.errors.SerializationFailure,psycopg.errors.DeadlockDetected,psycopg.errors.LockNotAvailable):
            raise HTTPException(409,'Conflito de atualizacao. Consulte novamente.') from None
        except psycopg.Error:raise HTTPException(503,'Decisao nao confirmada. Consulte antes de reenviar.') from None
    @router.get('/historico')
    def historico(request:Request,empresa:str,unidade:str,serie:str,nf:str,ano_nf:int):
        authorize_frete(request)
        with banco() as conn:
            rows=conn.execute("SELECT cadastro,usuario_id,ocorrido_em,motivo,antes,depois FROM comercial.cfop_param_evento WHERE cadastro IN ('frete_nf','frete_nf_decisao') AND registro_id=%s ORDER BY id DESC LIMIT 100",[event_id((empresa,unidade,serie,nf,ano_nf))]).fetchall()
        return json_value(dict(eventos=rows))
    return router
