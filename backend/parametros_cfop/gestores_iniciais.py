"""Carga pontual autorizada de gestores e regras da folha; nao reimporta despesas."""
import argparse,hashlib,json,os,re
from pathlib import Path
from decimal import Decimal
from datetime import date
from uuid import uuid4
from openpyxl import load_workbook
from psycopg.types.json import Jsonb
from .catalog import REGISTRY,validate,natural_key,ddl
from alimentacao_fob.configuracao import load_config,connect,safe_error


def serial(v):
    if isinstance(v,dict):return {k:serial(x) for k,x in v.items()}
    if isinstance(v,list):return [serial(x) for x in v]
    if v is None or isinstance(v,(str,int,bool)):return v
    return str(v)


def prepare(path):
    w=load_workbook(path,read_only=True,data_only=False,keep_links=False)
    name=next(n for n in w.sheetnames if n.startswith('Comiss'))
    rows={i:list(r) for i,r in enumerate(w[name].iter_rows(max_row=160,max_col=37),1)}
    v=lambda r,col:rows[r][col-1].value
    def number(r,col):
        value=v(r,col)
        if isinstance(value,str) and value.startswith('='):raise ValueError(f'Parametro financeiro derivado nao suportado: {name}!{r}/{col}')
        return Decimal(str(value)) if value is not None else Decimal(0)
    def flag(r,col,expected):
        actual=v(r,col)
        if actual==0:return 0
        clean=lambda s:re.sub(r'[()\s]','',str(s))
        if clean(actual)==clean(expected):return 1
        raise ValueError(f'Regra nao comprovada: {name}!{r}/{col}')
    vendors={};managers=[]
    for r in rows:
        if str(v(r,5) or '').isdigit() and v(r,6):
            mode='UM_DOZE' if v(r,11)==f'=J{r}/12' else 'DIGITADO'
            if mode=='DIGITADO':number(r,11)
            vendors[str(int(str(v(r,5))))]=dict(adicional_modo=mode,
                percentual_origem='COMISSAO_VENDEDOR' if v(r,10)==f'=VLOOKUP(E{r},Despesas!$G:$L,3,0)' else 'FOLHA',
                dsr_comissao=flag(r,15,f'=N{r}/$H$2*$H$3'),dsr_premio=flag(r,16,f'=I{r}/$H$2*$H$3'),
                base_encargos=flag(r,17,f'=H{r}+I{r}+N{r}+O{r}+P{r}'))
        level=re.search(r'SUMIF\(\$(B|C|D)\$4:',str(v(r,12)))
        if not v(r,5) and v(r,6) and level:
            if v(r,31)!=f'=AC{r}+AD{r}' and isinstance(v(r,31),str):raise ValueError('Base de gestor nao suportada.')
            data=dict(codigo='gestor:'+str(r),nome=str(v(r,6)).strip(),nivel='BCD'.index(level[1])+1,
                salario=number(r,8),premio=number(r,9),comissao=number(r,10)*100,adicional_rca=number(r,11)*100,
                base_manual=None if v(r,31)==f'=AC{r}+AD{r}' else number(r,31),
                dsr_comissao=flag(r,15,f'=N{r}/$H$2*$H$3'),dsr_premio=flag(r,16,f'=I{r}/$H$2*$H$3'),
                base_encargos=flag(r,17,f'=H{r}+I{r}+N{r}+O{r}+P{r}'))
            managers.append(dict(dados=validate('folha_gestor',data),linha=r))
    charges=[number(3,c) for c in range(18,29)]
    w.close()
    if len(managers)!=9:raise ValueError('Rever quantidade de gestores antes da carga.')
    return dict(sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),aba=name,gestores=managers,vendedores=vendors,encargos=charges)


def run(path,apply=False):
    root=Path(__file__).resolve().parents[2];out=root/'artifacts/fob-parametros-20261210';out.mkdir(parents=True,exist_ok=True)
    plan=prepare(path);(out/'previa-gestores.json').write_text(json.dumps(serial(plan),ensure_ascii=False,indent=2),encoding='utf-8')
    text=ddl();a=text.index('CREATE TABLE comercial.cfop_param_folha_gestor ')
    b=text.index('EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();',a)+len('EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();')
    create=text[a:b]
    alter="""ALTER TABLE comercial.cfop_param_folha_vendedor
 ADD COLUMN IF NOT EXISTS adicional_modo text CHECK(adicional_modo IN ('DIGITADO','UM_DOZE')),
 ADD COLUMN IF NOT EXISTS percentual_origem text CHECK(percentual_origem IN ('FOLHA','COMISSAO_VENDEDOR')),
 ADD COLUMN IF NOT EXISTS dsr_comissao numeric(28,10) CHECK(dsr_comissao IN(0,1)),
 ADD COLUMN IF NOT EXISTS dsr_premio numeric(28,10) CHECK(dsr_premio IN(0,1)),
 ADD COLUMN IF NOT EXISTS base_encargos numeric(28,10) CHECK(base_encargos IN(0,1));"""
    (root/'backend/sql/010_parametros_gestores_folha.sql').write_text('-- Aplicado pela carga autorizada; nao repetir na instalacao da API.\nBEGIN;\n'+create+'\n'+alter+'\nCOMMIT;\n',encoding='utf-8')
    formulas=dict(sha256=plan['sha256'],arquivo=Path(path).name,aba=plan['aba'],encargos=[str(v) for v in plan['encargos']],
                  origem_encargos='R3:AB3',comissao_base='valor_produto',contrato_base='valor_total_faturado',administracao_rn='0.25+0.07+0.06',pallet_divisor='1000')
    (root/'backend/fob/official_formulas.json').write_text(json.dumps(formulas,ensure_ascii=False,indent=2),encoding='utf-8')
    if not apply:print(json.dumps(dict(gestores=len(plan['gestores']),regras_vendedores=len(plan['vendedores']),aplicado=False)));return
    load_config();actor=int(os.getenv('FOB_ROBOT_ACTOR_ID','0'))
    if actor!=900000000006:raise ValueError('Ator tecnico nao confirmado.')
    with connect() as c:
        exists=c.execute("SELECT to_regclass('comercial.cfop_param_folha_gestor') AS objeto").fetchone()['objeto']
        backup=dict(vendedores=c.execute('SELECT * FROM comercial.cfop_param_folha_vendedor ORDER BY chave').fetchall(),
            calendarios=c.execute('SELECT * FROM comercial.cfop_param_calendario_folha ORDER BY chave').fetchall(),
            gestores=c.execute('SELECT * FROM comercial.cfop_param_folha_gestor ORDER BY chave').fetchall() if exists else [],
            permissoes=c.execute("SELECT grantee,privilege_type FROM information_schema.role_table_grants WHERE table_schema='comercial' AND table_name='cfop_param_folha_vendedor'").fetchall())
    file=out/'backup-banco-folha-antes.json'
    if not file.exists():file.write_text(json.dumps(serial(backup),ensure_ascii=False,indent=2),encoding='utf-8')
    calendar_backup=out/'backup-calendario-antes.json'
    if not calendar_backup.exists():calendar_backup.write_text(json.dumps(serial(backup['calendarios']),ensure_ascii=False,indent=2),encoding='utf-8')
    added=updated=0
    with connect(env='FOB_PG_WRITE_DSN',write=True) as c:
        with c.transaction():
            c.execute("SET LOCAL lock_timeout='3s'")
            if not exists:c.execute(create)
            c.execute(alter)
            c.execute('ALTER TABLE comercial.cfop_param_calendario_folha ADD COLUMN IF NOT EXISTS feriados_locais text')
            from psycopg import sql
            for grant in backup['permissoes']:
                if grant['privilege_type'] in ('SELECT','INSERT','UPDATE') and grant['grantee']!='PUBLIC':
                    c.execute(sql.SQL('GRANT {} ON comercial.cfop_param_folha_gestor TO {}').format(sql.SQL(grant['privilege_type']),sql.Identifier(grant['grantee'])))
            def log(slug,row,before,reason):
                c.execute('INSERT INTO comercial.cfop_param_evento(cadastro,registro_id,usuario_id,motivo,antes,depois) VALUES(%s,%s,%s,%s,%s,%s)',[slug,row['id'],actor,reason,Jsonb(serial(before)) if before else None,Jsonb(serial(row))])
            for old in backup['calendarios']:
                if old['vigencia_fim'] is not None:continue
                clean=validate('calendario_folha',{f['name']:old.get(f['name']) for f in REGISTRY['calendario_folha']['fields']})
                if all(old[k]==clean[k] for k in ('dias_uteis','domingos_feriados')):continue
                reason='Regra autorizada: dias uteis segunda a sexta; referencia nacional e feriados locais. Dias corridos cobertos preservados.'
                row=c.execute('UPDATE comercial.cfop_param_calendario_folha SET dias_uteis=%s,domingos_feriados=%s,versao=versao+1,motivo=%s WHERE id=%s AND versao=%s RETURNING *',[clean['dias_uteis'],clean['domingos_feriados'],reason,old['id'],old['versao']]).fetchone()
                if not row:raise ValueError('Calendario mudou; interrompido.')
                log('calendario_folha',row,old,reason)
            spec=REGISTRY['folha_gestor']
            for item in plan['gestores']:
                data=item['dados'];key=natural_key(spec,data)
                if c.execute('SELECT id FROM comercial.cfop_param_folha_gestor WHERE chave=%s AND vigencia_fim IS NULL',[key]).fetchone():continue
                reason=f"Carga autorizada de gestor: {Path(path).name} | {plan['aba']}!{item['linha']} | SHA256 {plan['sha256']}"
                cols=['id','chave','versao','vigencia_inicio','criado_por','motivo',*data]
                values=[uuid4(),key,1,date.today(),actor,reason,*data.values()]
                row=c.execute('INSERT INTO comercial.cfop_param_folha_gestor ('+','.join(cols)+') VALUES ('+','.join(['%s']*len(cols))+') RETURNING *',values).fetchone()
                log('folha_gestor',row,None,reason);added+=1
            for old in backup['vendedores']:
                rules=plan['vendedores'].get(str(int(old['vendedor']))) if str(old['vendedor']).isdigit() else None
                if not rules or all(old.get(k) is not None for k in rules):continue
                change={k:v for k,v in rules.items() if old.get(k) is None}
                reason=f"Regras comprovadas da folha, sem mudar salario/premio/comissao: {plan['aba']} | SHA256 {plan['sha256']}"
                row=c.execute('UPDATE comercial.cfop_param_folha_vendedor SET '+','.join(k+'=%s' for k in change)+',versao=versao+1,motivo=%s WHERE id=%s AND versao=%s RETURNING *',[*change.values(),reason,old['id'],old['versao']]).fetchone()
                if not row:raise ValueError('Folha mudou durante a preparacao; interrompido.')
                log('folha_vendedor',row,old,reason);updated+=1
    result=dict(gestores_importados=added,regras_vendedores_completadas=updated,salarios_premios_percentuais_anteriores_preservados=True)
    (out/'resultado-carga-gestores.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('arquivo',type=Path);p.add_argument('--aplicar',action='store_true');a=p.parse_args()
    try:run(a.arquivo,a.aplicar)
    except Exception as e:print(safe_error(e));raise SystemExit(1)
