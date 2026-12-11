"""Carga inicial pontual dos parâmetros autorizados; não lê a pasta de rede."""
from pathlib import Path
from decimal import Decimal, localcontext, ROUND_HALF_UP
from collections import Counter
from hashlib import sha256
import json,re
from openpyxl import load_workbook
from .catalog import REGISTRY,validate

SLUGS=('cpv_produto','despesa_fechamento','rendimento','formulacao','mix_cenario')

def prepare(source):
    source=Path(source);formulas=load_workbook(source,read_only=True,data_only=False,keep_links=False)
    values=load_workbook(source,read_only=True,data_only=True,keep_links=False)
    records=[];pending=[];seen=set()
    def add(slug,data):records.append(dict(cadastro=slug,dados={k:str(v) if isinstance(v,Decimal) else v for k,v in validate(slug,data).items()}))
    def dec(value):return Decimal(str(value)) if value is not None else Decimal(0)
    try:
        cpv=values['CPV-Frango'];stamp=re.search(r'(\d{1,2})/(\d{2})',str(cpv['C1'].value))
        if not stamp:raise ValueError('Competência CPV não identificada.')
        competence=f'20{stamp[2]}-{int(stamp[1]):02d}'
        with localcontext() as ctx:
            ctx.prec=50
            for number,row in enumerate(cpv.iter_rows(min_row=3,max_col=104,values_only=True),3):
                raw=row[1]
                if raw is None:continue
                try:product=str(int(Decimal(str(raw))))
                except Exception:continue
                if product in seen:continue  # PROCV: primeira ocorrência, como no modelo.
                seen.add(product);production=dec(row[6])
                value=sum((dec(row[i]) for i in (32,10,21,22,23)),Decimal(0))/production if production>0 else dec(row[69])
                if value<0 or not value.is_finite():pending.append(dict(produto=product,motivo='CPV inválido na origem'));continue
                parts={name:dec(row[i]) if row[i] is not None else None for name,i in [('producao_kg',6),('materia_prima_total',10),('embalagem_total',12),('embalagem_kg',13),('transformacao_total',32)]}
                stock=row[103]
                parts['estoque_matriz_kg']=dec(stock) if stock is not None else None
                add('cpv_produto',dict(produto=product,descricao=str(row[2] or product),valor_kg=value.quantize(Decimal('1e-20'),rounding=ROUND_HALF_UP),tipo_origem='FRANGO',**parts,
                    competencia_origem=competence,origem=f'{source.name} | CPV-Frango!B{number}:BR{number}; (AG+K+V+W+X)/G se G>0; caso contrário BR. Origem {competence}.'))
        flour=values['CPV-Farinha']
        for number in range(3,6):
            product=str(int(flour['B'+str(number)].value))
            if product in seen:continue
            raw=flour['BV'+str(number)].value
            if raw is None:pending.append(dict(produto=product,motivo='Custo unitário da farinha ausente'));continue
            parts={name:dec(flour[col+str(number)].value) if flour[col+str(number)].value is not None else None for name,col in [('producao_kg','G'),('materia_prima_total','K'),('embalagem_total','M'),('embalagem_kg','N'),('transformacao_total','AK'),('logistica_mp_total','W'),('manutencao_total','X'),('depreciacao_total','Y')]}
            add('cpv_produto',dict(produto=product,descricao=str(flour['C'+str(number)].value),valor_kg=dec(raw),tipo_origem='FARINHA',**parts,
                competencia_origem=competence,origem=f'{source.name} | CPV-Farinha!BV{number}; custo unitário digitado original; origem {competence}.'))
        sheet=values['AnaliseMixPMInclusiveCDs']
        for code,label,address in [('ADMINISTRATIVA','Despesas administrativas','D135'),('FINANCEIRA','Despesas financeiras','D136'),
                                  ('COMERCIAL_SEM_COMISSAO','Despesas comerciais menos comissão','D137'),('LOGISTICA','Despesas logísticas','D138')]:
            value=sheet[address].value;formula=formulas[sheet.title][address].value
            if value is None:raise ValueError('Valor salvo ausente em '+sheet.title+'!'+address)
            add('despesa_fechamento',dict(codigo=code,descricao=label,valor=dec(value).quantize(Decimal('.01'),rounding=ROUND_HALF_UP),
                competencia_origem='2026-08',origem=f'{source.name} | {sheet.title}!{address} | {formula} | Referência agosto/2026 preservada.'))
        sheet=formulas['RendimentosXFormulacoes']
        for row in sheet.iter_rows():
            for cell in row:
                if cell.data_type!='n' or cell.value is None or cell.column_letter not in ('C','G','K','O'):continue
                label=next((str(row[i].value) for i in range(cell.column-2,-1,-1) if row[i].data_type!='f' and isinstance(row[i].value,str)),cell.coordinate)
                slug='rendimento' if cell.column_letter=='C' else 'formulacao'
                add(slug,dict(celula=cell.coordinate,descricao=label,valor=dec(cell.value),origem=f'{source.name} | {sheet.title}!{cell.coordinate}; entrada numérica original; fórmulas não importadas como parâmetros.'))
        method=json.loads((Path(__file__).parents[1]/'modules/comparativo_fob/mix_method.json').read_text(encoding='utf-8'))
        for row in formulas['AnaliseMix'].iter_rows():
            for cell in row:
                if cell.value is None or cell.data_type!='n' or cell.coordinate in ('C4','C5'):continue
                if not method['sheets']['AnaliseMix']['cells'].get(cell.coordinate,{}).get('input'):continue
                label=next((str(row[i].value) for i in range(cell.column-2,-1,-1) if row[i].data_type!='f' and isinstance(row[i].value,str)),cell.coordinate)
                add('formulacao',dict(celula='AnaliseMix!'+cell.coordinate,descricao='Processo / embalagem: '+label,valor=dec(cell.value),origem=f'{source.name} | AnaliseMix!{cell.coordinate}; entrada manual explícita do processo.'))
        add('mix_cenario',dict(codigo='PADRAO',aves=dec(values['AnaliseMix']['C4'].value),peso_medio=dec(values['AnaliseMix']['C5'].value),
                              origem=f'{source.name} | AnaliseMix!C4:C5; cenário inicial do modelo.'))
    finally:formulas.close();values.close()
    return dict(arquivo=str(source),sha256=sha256(source.read_bytes()).hexdigest(),registros=records,pendencias=pending,
                contagens=dict(Counter(r['cadastro'] for r in records)))

def schema_sql():
    lines=['-- Somente cinco novas tabelas de parâmetros; tabelas existentes são preservadas.','BEGIN;',"SET LOCAL lock_timeout='3s';"]
    for slug in SLUGS:
        spec=REGISTRY[slug];columns=[]
        for f in spec['fields']:
            numeric=f['kind'] in ('number','money','integer','percent')
            kind=('numeric(38,20)' if f.get('precision')==20 else 'numeric(28,10)') if numeric else 'text'
            columns.append(f"{f['name']} {kind}"+(' NOT NULL' if f['required'] else '')+(f" CHECK ({f['name']}>=0)" if numeric and not f.get('signed') else ''))
        table='comercial.'+spec['table']
        lines.append(f'''CREATE TABLE IF NOT EXISTS {table} (
id uuid PRIMARY KEY,chave text NOT NULL,versao integer NOT NULL CHECK(versao>0),
vigencia_inicio date NOT NULL,vigencia_fim date,criado_por bigint NOT NULL,
criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),motivo text NOT NULL,
{','.join(columns)},UNIQUE(chave,versao),CHECK(vigencia_fim IS NULL OR vigencia_fim>vigencia_inicio));''')
        lines.append(f'CREATE INDEX IF NOT EXISTS {spec["table"]}_chave_inicio ON {table}(chave,vigencia_inicio);')
        lines.append(f'''DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='{table}'::regclass AND tgname='validar_vigencia') THEN
CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON {table} FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia(); END IF; END $$;''')
        lines.append(f'''DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='portal_bi_writer') THEN
GRANT SELECT,INSERT,UPDATE ON {table} TO portal_bi_writer; END IF; END $$;''')
    return '\n\n'.join(lines+['COMMIT;'])+'\n'
