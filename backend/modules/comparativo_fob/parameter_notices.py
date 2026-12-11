"""Avisos de classificação; não alteram valores nem regras de cálculo."""
from collections import defaultdict


def classification_notices(rows):
    missing=defaultdict(lambda:dict(itens=0,unidades=set()))
    for row in rows:
        classification=row.get('origem_classificacao') or {}
        identity=row.get('identificacao') or {}
        unit=str(identity.get('unidade_documento') or '').strip().lstrip('0')
        # Januária tem canal/regional próprios; não exige cadastro individual aqui.
        if unit=='102' or classification.get('vendedor_cadastrado') is not False:continue
        seller=str((row.get('dados_entrada') or {}).get('vendedor') or '').strip().lstrip('0') or '0'
        missing[seller]['itens']+=1
        missing[seller]['unidades'].add(unit)
    return [dict(tipo='vendedor_sem_classificacao',vendedor=seller,itens=data['itens'],
        unidades=sorted(data['unidades']),cadastro='comissao_vendedor',
        onde='Parâmetros → Despesas → Comissão por vendedor',
        campos=['Código do vendedor','Nome','Canal de venda','Vendedor pai','Comissão (%)'],
        motivo='Vendedor sem cadastro atual de canal/vendedor pai.',
        como_resolver='Cadastrar ou corrigir este vendedor no assunto indicado e consultar novamente. Não criar outro cadastro de folha se ele já existir.')
        for seller,data in sorted(missing.items())]
