"""Regras editáveis da geração; nunca alteram as views de produção."""
from collections import Counter, defaultdict
from copy import deepcopy
from decimal import Decimal
import re
from checagem_fob.regras import codigo, final_cfop, chave_vinculo, bonificacao
import unicodedata

DEFAULT = dict(unidades=['10','111','180','102'], produtos_excluir=['384'],
    clientes_excluir=['7768','9880','16807','34748'],
    cfop_finais_excluir=['949-26','949-28','910-02','905-01','401-05'],
    cfop_prefixos_excluir=['922-'], excluir_bonificacao=True, excluir_transferencia=True,
    excluir_lodo=True, exigir_produto_3_4_digitos=True,
    vendas_finais=['118','119','122'], remessas_finais=['923','924'],
    copiar_pagamento=True, excluir_vendas=True,
    excecoes=[dict(cfop='5949-30',inicio='2026-11-01',fim='2026-11-30')])

def validar(config):
    if not isinstance(config,dict) or set(config)!=set(DEFAULT):
        raise ValueError('Configuração de regras incompleta ou desconhecida.')
    out=deepcopy(config)
    for key, default in DEFAULT.items():
        if isinstance(default,bool):
            if not isinstance(out[key],bool): raise ValueError('Opção inválida: '+key)
        elif key!='excecoes':
            if not isinstance(out[key],list) or len(out[key])>100: raise ValueError('Lista inválida: '+key)
            if any(not isinstance(v,str) or not re.fullmatch(r'[0-9-]{1,12}',v) for v in out[key]):
                raise ValueError('Código inválido: '+key)
    from datetime import date
    if not isinstance(out['excecoes'],list) or len(out['excecoes'])>30: raise ValueError('Exceções inválidas.')
    for ex in out['excecoes']:
        if set(ex)!= {'cfop','inicio','fim'} or not re.fullmatch(r'[56]\d{3}-\d{2}',ex['cfop']):
            raise ValueError('Exceção CFOP inválida.')
        if date.fromisoformat(ex['inicio'])>date.fromisoformat(ex['fim']): raise ValueError('Vigência inválida.')
    for key in ('unidades','produtos_excluir','clientes_excluir'):
        out[key]=[codigo(v) for v in out[key]]
    if not set(out['unidades']) <= {'10','111','180','102'}:
        raise ValueError('O modelo suporta somente unidades 10, 111, 180 e 102.')
    return out

def motivo_inicial(row,c):
    # Exclusões de produto e descrição antecedem a vinculação, conforme decisão existente.
    if codigo(row.get('produto')) in c['produtos_excluir']: return 'PRODUTO'
    if c['excluir_bonificacao'] and bonificacao(row): return 'BONIFICACAO'
    text=''.join(ch for ch in unicodedata.normalize('NFKD',str(row.get('cfop_descricao') or '')).casefold() if not unicodedata.combining(ch))
    if c['excluir_transferencia'] and 'transferencia' in text:return 'TRANSFERENCIA'
    return None

def motivo_filtro(row,c):
    if codigo(row.get('unidade_documento')) not in c['unidades']: return 'UNIDADE'
    cfop=str(row.get('cfop') or '').strip();final=cfop[-6:]
    if final in c['cfop_finais_excluir'] or any(final.startswith(p) for p in c['cfop_prefixos_excluir']):return 'CFOP'
    if c['exigir_produto_3_4_digitos'] and not re.fullmatch(r'\d{3,4}',codigo(row.get('produto'))):return 'FORMATO_PRODUTO'
    if c['excluir_lodo'] and any('lodo' in str(row.get(k) or '').casefold() for k in ('produto_descricao','familia')):return 'LODO'
    if codigo(row.get('cliente')) in c['clientes_excluir']:return 'CLIENTE'
    when=str(row['data'])[:10]
    if any(cfop==e['cfop'] and e['inicio']<=when<=e['fim'] for e in c['excecoes']):return 'EXCECAO_VIGENCIA'
    return None

def tratar(rows,donors,config):
    c=validar(config);old=defaultdict(list);expanded=defaultdict(list)
    for d in donors:
        if motivo_inicial(d,c):continue
        key=chave_vinculo(d)
        if key is None:continue
        if str(d.get('cfop') or '').strip()[-6:]=='118-01':old[key].append(d)
        if final_cfop(d) in c['vendas_finais']:expanded[key].append(d)
    result=[];excluded=[];links=[];reasons=Counter()
    for source in rows:
        row=dict(source);reason=motivo_inicial(row,c) or motivo_filtro(row,c)
        if not reason and c['excluir_vendas'] and final_cfop(row) in c['vendas_finais']:reason='VENDA_VINCULADA_OU_SEM_PAR'
        if reason:
            reasons[reason]+=1;excluded.append(dict(row,regra_exclusao=reason));continue
        if c['copiar_pagamento'] and final_cfop(row) in c['remessas_finais']:
            key=chave_vinculo(row);cand=expanded.get(key,[]);existing=old.get(key,[]) if str(row.get('cfop') or '').strip()[-6:]=='923-01' else []
            donor=None;rule=None
            if len(existing)==1 and str(existing[0].get('cond_pag_nota') or '').strip():donor=existing[0];rule='118-01_PARA_923-01'
            elif len(cand)==1 and str(cand[0].get('cond_pag_nota') or '').strip():donor=cand[0];rule='VENDA_PARA_REMESSA'
            original=row.get('cond_pag_nota')
            status='COPIADO' if donor else 'CHAVE_INCOMPLETA' if key is None else 'SEM_VENDA' if not cand else 'AMBIGUO' if len(cand)>1 else 'VENDA_SEM_CONDICAO'
            if donor:row['cond_pag_nota']=donor['cond_pag_nota']
            row['cond_pag_nota_original']=original;row['cond_pag_nota_status']=status
            row['id_venda_correspondente']=donor.get('id') if donor else None
            links.append(dict(id_remessa=row.get('id'),nf=row.get('nota_numero'),unidade=row.get('unidade_documento'),produto=row.get('produto'),status=status,regra=rule,condicao_original=original,condicao_final=row.get('cond_pag_nota'),id_venda=row['id_venda_correspondente']))
        result.append(row)
    summary=dict(brutas=len(rows),tratadas=len(result),excluidas=len(excluded),por_regra=dict(reasons),
        condicoes_copiadas=sum(x['status']=='COPIADO' for x in links),vinculos_pendentes=sum(x['status']!='COPIADO' for x in links),
        peso=str(sum((Decimal(str(x.get('peso') or 0)) for x in result),Decimal(0))),
        nfs=len({tuple(str(x.get(k) or '') for k in ['empresa_contexto','unidade_documento','serie','nota_numero'])+(str(x['data'])[:4],) for x in result}))
    return result,excluded,links,summary
