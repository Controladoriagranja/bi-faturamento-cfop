"""Parametros atuais do Portal; formulas comprovadas, sem resultados finais do Excel."""
from collections import defaultdict
from calendar import monthrange
from datetime import date
from decimal import Decimal,localcontext
from pathlib import Path
import json,unicodedata
from .calculator import Rate,code,decimal
from .master_data import MasterCatalog,calculate_payroll,eligible
from .manual_freight import resolve_manual
from .freight import invoice_key
from parametros_cfop.calendario import calendar_counts

KINDS=('produto_familia','comissao_vendedor','folha_vendedor','folha_gestor','calendario_folha',
       'comissao_cd','contrato','pallet_valor','pallet_cliente','logistica_reversa','descarga')
FORMULAS=json.loads(Path(__file__).with_name('official_formulas.json').read_text(encoding='utf-8'))


def folded(value):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(value or '').strip().casefold()) if not unicodedata.combining(c))


class OfficialParameters(MasterCatalog):
    def __init__(self,data,items,monthly=(),invoices=None,manuals=None,freight_rules=()):
        # Fretes operacionais ja homologados continuam validos. Somente despesas
        # e folha migram para os novos parametros; nao descartar fretes importados.
        super().__init__(list(freight_rules),monthly,invoices,manuals=manuals)
        self.data=data;self.maps={};self.calendars={};self.missing_payroll={};self.rules_payroll=[]
        specs={'produto_familia':('produto',),'comissao_vendedor':('vendedor',),'folha_vendedor':('vendedor',),
               'folha_gestor':('nome','nivel'),'calendario_folha':('competencia',),'comissao_cd':('unidade',),
               'contrato':('alvo_tipo','codigo'),'pallet_valor':('codigo',),'pallet_cliente':('cliente',),
               'logistica_reversa':('unidade','produto','uf'),'descarga':('cliente',)}
        for kind,fields in specs.items():
            index=defaultdict(list)
            for row in data.get(kind,[]):
                index[tuple(self.norm(k,row.get(k)) for k in fields)].append(row)
            self.maps[kind]=index
        self.classify(items)
        self.prepare_payroll(items)

    @staticmethod
    def norm(field,value):
        if field in ('produto','vendedor','unidade','cliente','codigo','nivel'):return code(value)
        return folded(value)

    def find(self,kind,*values):
        fields={'folha_gestor':('nome','nivel'),'contrato':('alvo_tipo','codigo'),
                'logistica_reversa':('unidade','produto','uf')}.get(kind)
        if fields is None:fields={'produto_familia':('produto',),'comissao_vendedor':('vendedor',),
            'folha_vendedor':('vendedor',),'calendario_folha':('competencia',),'comissao_cd':('unidade',),
            'pallet_valor':('codigo',),'pallet_cliente':('cliente',),'descarga':('cliente',)}[kind]
        matches=self.maps[kind].get(tuple(self.norm(k,v) for k,v in zip(fields,values)),[])
        if len(matches)>1:raise ValueError('Parametro ambiguo em '+kind+'.')
        return matches[0] if matches else None

    def rate(self,kind,value,row=None,formula='',extra=None):
        origin='comercial.cfop_param_'+kind
        return Rate(value,origin,formula,'parametro_atual' if value is not None else 'pendente_cadastro',
                    dict(registro=str(row['id']) if row else None,versao=row.get('versao') if row else None,**(extra or {})))

    def absent_costs_as_zero(self,item,components):
        """Regra operacional: custo sem cadastro vale zero, com origem auditável.

        Ausência não confirma preenchimento de frete nem corrige identificação.
        Cadastros existentes voltam a ser usados normalmente na próxima leitura.
        """
        for kind,rate in list(components.items()):
            inputs=rate.inputs or {}
            missing=rate.value is None and rate.status=='pendente_cadastro' and inputs.get('registro') is None
            if kind=='frete' and rate.value is None:
                missing=rate.status in ('pendente_manual','pendente_custo_mensal') or (
                    rate.status=='pendente_frete_origem' and inputs.get('frete_kg_original') is None)
            if kind=='comissao' and (code(item.get('vendedor')),str(item['data'])[:7]) in self.missing_payroll:
                missing=False  # Folha existente com configuração inválida não é cadastro ausente.
            if not missing:continue
            components[kind]=Rate(Decimal(0),rate.origin,
                rate.formula+'; custo sem cadastro = 0 por definição operacional',
                'zero_cadastro_ausente',dict(inputs,cadastro_ausente=True,valor_ausente_assumido_zero=True,
                    regra='CUSTO_SEM_CADASTRO_ZERO',status_original=rate.status,
                    chave_consultada={k:item.get(k) for k in ('unidade_documento','produto','uf','vendedor','cliente')}))
        return components

    def classify(self,items):
        for item in items:
            try:
                family=self.find('produto_familia',item.get('produto'));seller=self.find('comissao_vendedor',item.get('vendedor'))
                item['familia_grupo']=family['familia'] if family else 'Sem família cadastrada'
                item['familia']=item['familia_grupo']
                item['canal_grupo']='Subprodutos' if folded(item['familia'])=='subprodutos' else 'Varejo' if code(item.get('unidade_documento'))=='102' else seller['canal'] if seller else 'Não classificado'
                item['_classification']=dict(familia='comercial.cfop_param_produto_familia',canal='comercial.cfop_param_comissao_vendedor',
                    produto_cadastrado=bool(family),vendedor_cadastrado=bool(seller),vendedor_pai=seller.get('vendedor_pai') if seller else None)
            except ValueError as error:
                item['familia_grupo']='Classificação ambígua';item['canal_grupo']='Não classificado';item['_classification']=dict(erro=str(error))

    def prepare_payroll(self,items):
        periods=sorted({(i['data'].year,i['data'].month) for i in items})
        for year,month in periods:
            start=date(year,month,1);end=date(year,month,monthrange(year,month)[1]);stamp=start.strftime('%Y-%m')
            calendar=self.find('calendario_folha',stamp)
            counts=calendar_counts(year,month,calendar.get('feriados_locais') if calendar else None)
            observed=max(i['data'].day for i in items if (i['data'].year,i['data'].month)==(year,month))
            covered=decimal(calendar['dias_periodo']) if calendar else Decimal(counts['dias_mes'] if (year,month)<(date.today().year,date.today().month) else observed)
            self.calendars[stamp]=dict(counts,dias_periodo=covered,cadastro_proprio=bool(calendar),
                ultima_data_faturada=observed,conferir_dias_cobertos=bool(calendar and covered<observed),
                aviso='Calendario automatico seg-sex; confirmar feriados locais. Dias cobertos do cadastro mensal, ou ate a ultima data faturada no mes.')
            common=dict(dias_uteis=Decimal(counts['dias_uteis']),domingos_feriados=Decimal(counts['domingos_feriados']),
                dias_mes=Decimal(counts['dias_mes']),dias_periodo=covered,encargos=[Decimal(v) for v in FORMULAS['encargos']])
            def build(kind,row,params):
                return dict(registro=kind+':'+str(row['id'])+':'+stamp,tipo=kind,inicio=start,fim=end,ativo=True,
                    modalidade='FOLHA',valor=Decimal(0),dimensoes={},parametros=params,
                    origem='comercial.cfop_param_'+('folha_vendedor' if kind=='folha' else 'folha_gestor'),versao=row['versao'])
            def params(row,mode='DIGITADO'):
                if any(row.get(k) is None for k in ('dsr_comissao','dsr_premio','base_encargos')):raise ValueError('Regras de DSR/encargos ausentes no cadastro da folha.')
                return dict(common,salario=decimal(row['salario']),premio=decimal(row['premio']),percentual=decimal(row['comissao'])/100,
                    adicional_percentual=decimal(row['adicional_rca'])/100,adicional_modo=mode,
                    **{k:bool(row[k]) for k in ('dsr_comissao','dsr_premio','base_encargos')})
            for row in self.data.get('folha_gestor',[]):
                p=params(row);p.update(nivel=int(row['nivel']),base_manual=row.get('base_manual'))
                r=build('gestor',row,p);r['dimensoes']={'vendedor':r['registro']};self.rules_payroll.append(r)
            for row in self.data.get('folha_vendedor',[]):
                seller=code(row['vendedor'])
                if len(self.maps['folha_vendedor'].get((seller,),[]))!=1:
                    self.missing_payroll[seller,stamp]='Vendedor com cadastros de folha concorrentes.'
                    continue
                try:
                    if not row.get('adicional_modo'):raise ValueError('Modo do adicional RCA ausente.')
                    p=params(row,row['adicional_modo']);managers=[]
                    if row.get('percentual_origem')=='COMISSAO_VENDEDOR':
                        commission=self.find('comissao_vendedor',seller)
                        if commission is None:raise ValueError('Percentual da comissao do vendedor nao cadastrado.')
                        p['percentual']=decimal(commission['comissao'])/100
                    elif row.get('percentual_origem')!='FOLHA':raise ValueError('Origem do percentual de comissao nao definida.')
                    for level in (1,2,3):
                        name=row.get('superior_'+str(level));name=None if folded(name) in ('','-') else name
                        manager=self.find('folha_gestor',name,level) if name else None
                        if name and manager is None:raise ValueError('Gestor '+str(name)+' nao cadastrado no nivel '+str(level)+'.')
                        managers.append('gestor:'+str(manager['id'])+':'+stamp if manager else '')
                    p['gestores']=managers;r=build('folha',row,p);r['dimensoes']={'vendedor':seller};self.rules_payroll.append(r)
                except ValueError as error:self.missing_payroll[seller,stamp]=str(error)
        with localcontext() as ctx:
            ctx.prec=38;self.payroll=calculate_payroll(self.rules_payroll,items)
        self.payroll_rules={(code(r['dimensoes']['vendedor']),str(r['inicio'])[:7]):r for r in self.rules_payroll if r['tipo']=='folha'}

    def components(self,item,reference):
        unit=code(item.get('unidade_documento'));weight=decimal(item.get('peso'));total=decimal(item.get('valor_total_faturado'))
        zero=lambda text:Rate(Decimal(0),'Formula comprovada do Excel',text)
        out={k:zero('Nao se aplica nesta unidade.') for k in ('comissao','adicional_comissao','contrato','contrato_administracao','logistica_reversa','pallet','descarga')}
        if unit not in ('10','111','180','102'):return {k:Rate(None,'Parametros atuais','Unidade sem regra comprovada.','pendente_regra') for k in out}
        try:
            if unit=='102':
                cd=self.find('comissao_cd',unit);percent=decimal(cd['comissao'])/100 if cd else None
                value=total*percent/weight if percent is not None and total is not None and weight and weight>0 else None
                out['comissao']=self.rate('comissao_cd',value,cd,'valor_total_faturado * percentual / peso')
                out['adicional_comissao']=self.rate('comissao_cd',value/12 if value is not None else None,cd,'comissao/kg / 12')
            else:
                stamp=str(item['data'])[:7];r=self.payroll_rules.get((code(item.get('vendedor')),stamp))
                value=self.payroll.get(r['registro']) if r else None
                reason=self.missing_payroll.get((code(item.get('vendedor')),stamp),'Vendedor sem cadastro de folha.')
                out['comissao']=Rate(value,'comercial.cfop_param_folha_vendedor + cfop_param_folha_gestor',
                    'Comissao!N:AK; base valor_produto e peso integrais do mes; salario/premio/encargos e rateios dos gestores' if value is not None else reason,
                    'calculado_folha' if value is not None else 'pendente_cadastro',
                    dict(registro=r['registro'] if r else None,versao=r['versao'] if r else None,calendario=self.calendars.get(stamp),origem_encargos=FORMULAS['aba']+'!R3:AB3'))
                contract=self.find('contrato','cliente',item.get('cliente')) or self.find('contrato','rede',item.get('rede'))
                if contract:
                    value=total*decimal(contract['total_aplicado'])/100/weight if total is not None and weight and weight>0 else None
                    out['contrato']=self.rate('contrato',value,contract,'valor_total_faturado * total_aplicado/100 / peso; cliente antes de rede')
                else:out['contrato']=zero('IFERROR da busca cliente/rede: 0 quando nao cadastrado.')
                if unit=='180':out['contrato_administracao']=Rate(Decimal('.38'),'FaturamentoRN!AY','0.25 + 0.07 + 0.06')
                if self.find('pallet_cliente',item.get('cliente')):
                    pallet=self.find('pallet_valor','PADRAO')
                    out['pallet']=self.rate('pallet_valor',decimal(pallet['valor'])/1000 if pallet else None,pallet,'peso/1000 * valor pallet / peso')
            reverse=self.find('logistica_reversa',unit,item.get('produto'),item.get('uf'))
            out['logistica_reversa']=self.rate('logistica_reversa',decimal(reverse['valor_kg']) if reverse else None,reverse,'Busca exata unidade;produto;UF, conforme VLOOKUP da planilha')
            unload=self.find('descarga',item.get('cliente'))
            out['descarga']=self.rate('descarga',decimal(unload['valor_kg']),unload,'valor_kg do cliente') if unload else zero('IFERROR da busca de descarga: 0 quando cliente nao cadastrado.')
        except ValueError as error:
            return {k:Rate(None,'Parametros atuais',str(error),'pendente_ambiguidade') for k in out}
        return out

    def freight(self,item,reference=None):
        rate=super().freight(item,reference)
        if eligible(item) and rate.value is None and rate.status=='pendente_manual':
            full=self.invoices.get(invoice_key(item),[])
            check=resolve_manual(item,full,dict(frete_total=Decimal(1),versao=1))
            if check.value is None:return check
        return rate


def read_parameters(conn):
    return {kind:conn.execute('SELECT * FROM comercial.cfop_param_'+kind+' WHERE vigencia_fim IS NULL ORDER BY chave,id').fetchall() for kind in KINDS}
