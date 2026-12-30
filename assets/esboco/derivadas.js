/* Colunas da Descrição planilha comercial. Entradas locais; nenhum resultado final copiado do Excel. */
((root)=>{'use strict';
const C=(key,label,format,formula,reference)=>({key,label,format,formula,reference});
const columns=[
 C('canal_venda','Canal de venda','text','Cadastro do vendedor: indicação explícita de varejo ou atacado.','Relatório de vendedores'),
 C('vendedor_pai','Vendedor pai','text','Nome Vendedor Pai do cadastro do vendedor.','Relatório de vendedores'),
 C('preco_praticado','Preço praticado R$/kg','rate','Preço praticado original do CFOP.','FaturamentoANeRA!AI8'),
 C('fob_kg','Preço FOB produto R$/kg','rate','Preço praticado − frete − comissão/kg − contrato/kg − logística reversa/kg − pallet/kg − descarga/kg − administração RN/kg.','FaturamentoANeRA!BD8; FaturamentoRN!BE8; FaturamentoJA!AZ8/AE8'),
 C('fob_total','Valor total FOB','money','Preço FOB produto × peso líquido do item.','FaturamentoANeRA!BB8'),
 C('pm_fob','PM FOB produto R$/kg','rate','Soma Valor Total FOB / soma peso líquido por produto no período e grupo de relatório.','FaturamentoANeRA!BE8'),
 C('dif_fob','Dif. venda FOB × PM R$/kg','rate','Preço FOB produto − PM FOB produto.','FaturamentoANeRA!BF8'),
 C('projetado_preco','Fat. projetado diferença preço','money','Diferença FOB × peso do item.','FaturamentoANeRA!BP8'),
 C('variacao_fob','Variação FOB %','percent','Diferença FOB / PM FOB produto. Segue descrição fornecida; Excel usa FOB da venda no denominador quando a diferença é negativa.','Descrição!D15; divergência de método com FaturamentoANeRA!BG8'),
 C('frete_calculado','Frete calculado','money','Frete R$/kg × peso líquido do item.','FaturamentoANeRA!BH8'),
 C('peso_frete','Revisão peso frete FOB','number','Se frete/kg > 0, peso líquido; senão 0.','FaturamentoANeRA!BI8'),
 C('pm_frete_cidade','PM frete cidade R$/kg','rate','Soma frete calculado da cidade / soma pesos dos itens com frete > 0.','FaturamentoANeRA!BJ8'),
 C('dif_frete_cidade','Dif. frete cliente × cidade R$/kg','rate','Frete/kg do item − PM frete da cidade.','FaturamentoANeRA!BK8'),
 C('variacao_frete','Variação frete cliente × cidade %','percent','Se PM cidade = 0, 0; senão diferença frete / PM cidade.','FaturamentoANeRA!BL8'),
 C('comissao_calculada','Comissão calculada','money','Comissão R$/kg × peso do item. Preserva regra atual: sem adicionar 1/12 ou encargos.','Descrição!D21; FaturamentoANeRA!BM8'),
 C('qtd_prod_nf','Qtde produtos/linhas NF','number','Quantidade de linhas da NF por empresa, unidade, série e número. COUNTIFS do Excel conta linhas, não códigos distintos.','FaturamentoANeRA!BQ8'),
 C('qtd_nfs','Qtde NFs (fração)','rate','1 / quantidade de linhas da NF. Soma das frações recupera a quantidade de notas.','FaturamentoANeRA!BR8'),
 C('fob_menos_cpv','FOB − CPV R$/kg','rate','Preço FOB produto − CPV unitário.','FaturamentoANeRA!BS8'),
 C('desp_admin','Despesa administrativa R$/kg','rate','Conta 610 do Financeiro; depende da definição de abrangência e rateio.','Descrição!D27'),
 C('desp_financeira','Despesa financeira R$/kg','rate','Conta 7500 do Financeiro; depende da definição de abrangência e rateio.','Descrição!D28'),
 C('desp_comercial','Despesa comercial R$/kg','rate','Conta 410 do Financeiro; depende de rateio e deduções para não duplicar comissão/frete.','Descrição!D29'),
 C('desp_logistica','Despesa logística R$/kg','rate','Conta 510 do Financeiro; depende de rateio e deduções para não duplicar custos já considerados.','Descrição!D30'),
 C('fob_liquido','FOB − CPV − despesas R$/kg','rate','FOB/kg − CPV/kg − despesas por produto/kg.','FaturamentoANeRA!BT8'),
 C('resultado','Resultado projetado sem impostos','money','(FOB/kg − CPV/kg − despesas/kg) × peso do item.','FaturamentoANeRA!BU8'),
 C('resultado_impostos','Resultado projetado com impostos','money','Resultado sem impostos − imposto/kg × peso do item. Conversão necessária: resultado em R$ e imposto exibido em R$/kg.','FaturamentoANeRA!BW8; Descrição!D34'),
 C('margem','Margem sem impostos %','percent','Se CPV > 0, resultado sem impostos / valor do produto CFOP; senão NÃO POSSUI CPV.','FaturamentoANeRA!BX8'),
 C('reversa_calculada','Logística reversa calculada','money','Logística reversa por kg × peso do item = valor rateado.','FaturamentoANeRA!BY8'),
 C('descarga_calculada','Descarga calculada','money','Descarga R$/kg × peso do item.','FaturamentoANeRA!BZ8'),
 C('contrato_calculado','Contrato calculado','money','Contrato R$/kg × peso do item.','FaturamentoANeRA!CA8'),
 C('peso_nf','Peso total venda NF','number','Soma peso líquido por empresa, unidade, série e NF.','FaturamentoANeRA!CB8'),
 C('pm_cidade','PM data/cidade/produto R$/kg','rate','Soma valor do produto / soma peso, por data, cidade/UF e produto.','FaturamentoANeRA!CC8'),
 C('dif_pm_cidade','Dif. venda × PM cidade R$/kg','rate','Preço praticado − PM data/cidade/produto.','FaturamentoANeRA!CD8'),
 C('pm_regiao','PM data/região/produto R$/kg','rate','Soma valor do produto / soma peso, por data, vendedor pai e produto.','FaturamentoANeRA!CE8'),
 C('dif_pm_regiao','Dif. venda × PM região R$/kg','rate','Preço praticado − PM data/região/produto.','FaturamentoANeRA!CF8'),
 C('impacto_cidade','Impacto PM cidade','money','Diferença venda × PM cidade × peso do item.','FaturamentoANeRA!CG8'),
 C('semana','Semana ISO','number','Número de semana ISO 8601 (segunda-feira; WEEKNUM(data,21)).','FaturamentoANeRA!CH8'),
 C('canal_prod_semana','Canal:produto:semana','text','Canal de venda + código produto + ano/semana ISO.','FaturamentoANeRA!CI8'),
 C('pm_semana','PM FOB semana R$/kg','rate','Soma FOB / soma peso por canal, produto e ano/semana ISO no grupo de relatório.','FaturamentoANeRA!CJ8'),
 C('valida_pallet','Valida pallet','text','Indica se o custo atual de pallet por kg é positivo. Preserva a regra operacional confirmada; não usa a lista histórica de clientes do Excel.','Descrição!D48; regra atual'),
 C('desc_pallet','Desc. pallet?','text','Sim quando o custo de pallet por kg é positivo; Não quando zero.','Descrição!D50; regra atual'),
 C('custo_pallet','Custo pallet do item','money','Pallet R$/kg × peso do item. Total por OC está na memória do pallet.','Descrição!D49; regra operacional atual de pallet'),
 C('qtd_venda_unica','Qtde venda única','rate','Se a soma das frações Qtde NFs do cliente na unidade/período for 1, retornar fração da linha; senão 0.','FaturamentoANeRA!CN8'),
 C('custo_produto','Custo produto','money','CPV R$/kg × peso líquido do item.','FaturamentoANeRA!CO8'),
 C('desp_produto','Despesa por produto R$/kg','rate','Rateio das despesas administrativa, financeira, comercial e logística. Não definido.','FaturamentoANeRA!CP8/AE8; AnaliseMixPMInclusiveCDs!G'),
 C('desp_produto_total','Despesa produto total','money','Despesa por produto/kg × peso do item.','FaturamentoANeRA!CP8'),
 C('ponderacao','Cálculo ponderação prazo','money','Prazo médio × valor total FOB. Unidade: R$ × dias.','FaturamentoANeRA!CR8'),
 C('cond_confere','Condição NF × cadastro','text','Comparar códigos da condição da nota e do cliente; ausências não são igualdade.','FaturamentoANeRA!CT8'),
 C('rota_confere','Rota pedido × cliente','text','Comparar rota do pedido e do cliente; ausências não são igualdade.','FaturamentoANeRA!CU8'),
 C('margem_liquida','Margem líquida com impostos %','percent','Se CPV > 0, resultado com impostos / valor do produto CFOP.','FaturamentoANeRA!CV8'),
 C('ponderado_margem','Ponderado margem líquida','number','Margem líquida com impostos × peso do item.','FaturamentoANeRA!CW8'),
 C('admin_rn','Contrato administração RN R$/kg','rate','Unidade 180: 0,38 R$/kg; demais: zero. Deduzido uma única vez no FOB.','Descrição!D63; FaturamentoRN!AY8 = 0,25+0,07+0,06')
];
const code=v=>String(v??'').trim().replace(/^0+(?=\d)/,''),kg=r=>String(r.um||'').trim().toUpperCase()==='KG';
const key=(...a)=>JSON.stringify(a),group=r=>['10','111'].includes(r.unidade)?'ANRA':r.unidade;
const valid=v=>typeof v==='number'&&Number.isFinite(v);
function iso(date){const d=new Date(date+'T00:00:00Z');d.setUTCDate(d.getUTCDate()+4-(d.getUTCDay()||7));const y=d.getUTCFullYear();return [y,Math.ceil((((d-new Date(Date.UTC(y,0,1)))/86400000)+1)/7)];}
function derive(rows,financial=[]){
 const maps={product:new Map(),city:new Map(),dayCity:new Map(),dayRegion:new Map(),week:new Map(),nf:new Map(),customer:new Map()};
 function put(map,k,value,weight){if(k==null)return;const x=map.get(k)||{value:0,weight:0,missing:false,count:0};if(!valid(value)||!valid(weight))x.missing=true;else{x.value+=value;x.weight+=weight}x.count++;map.set(k,x)}
 function average(map,k){const x=map.get(k);return x&&!x.missing&&x.weight!==0?x.value/x.weight:null;}
 for(const r of rows){r._derivedReasons={};r._derivedTrace={};const g=group(r),weight=kg(r)&&valid(r.peso)?r.peso:null;
  const hasWeight=weight!=null&&weight>0,commission=hasWeight&&valid(r.comissao)?r.comissao/weight:null,contract=hasWeight&&valid(r.contrato)?r.contrato/weight:null,reversa=hasWeight&&valid(r.reversa)?r.reversa/weight:null;
  const tipo=String(r.canal_cadastro||'').toUpperCase(),pai=String(r.vendedor_pai||'').toUpperCase();r.canal_venda=tipo.includes('VAREJO')||pai.startsWith('VAREJO')?'Varejo':tipo.includes('ATACADO')||pai.startsWith('ATACADO')?'Atacado':null;
  if(!r.canal_venda)r._derivedReasons.canal_venda='Cadastro do vendedor não identifica explicitamente atacado/varejo. Tipo disponível: '+(r.canal_cadastro||'ausente')+'. Confirmar o canal; não inferir apenas por volume.';
  r.admin_rn=r.unidade==='180'?0.38:0;
  const costs=[r.frete_kg,commission,contract,reversa,r.pallet,r.descarga_kg,r.admin_rn];
  r.fob_kg=valid(r.preco_praticado)&&costs.every(valid)?r.preco_praticado-costs.reduce((a,v)=>a+v,0):null;
  r.fob_total=valid(r.fob_kg)&&weight!=null?r.fob_kg*weight:null;
  r._derivedTrace.fob_kg='Preço '+r.preco_praticado+' − (frete '+r.frete_kg+' + comissão/kg '+commission+' + contrato/kg '+contract+' + reversa/kg '+reversa+' + pallet/kg '+r.pallet+' + descarga/kg '+r.descarga_kg+' + administração RN/kg '+r.admin_rn+')';
  if(r.fob_kg==null)r._derivedReasons.fob_kg='Preço ou componente de custo sem dado válido. Componentes: '+r._derivedTrace.fob_kg+'. Não usar zero silencioso no cálculo financeiro.';
  r.frete_calculado=valid(r.frete_kg)&&weight!=null?r.frete_kg*weight:null;r.peso_frete=valid(r.frete_kg)?(r.frete_kg>0?weight:0):null;
  r.comissao_calculada=commission!=null&&weight!=null?commission*weight:null;r.reversa_calculada=valid(r.reversa)?r.reversa:null;r.descarga_calculada=valid(r.descarga_kg)&&weight!=null?r.descarga_kg*weight:null;r.contrato_calculado=contract!=null&&weight!=null?contract*weight:null;
  r.fob_menos_cpv=valid(r.fob_kg)&&valid(r.cpv_kg)?r.fob_kg-r.cpv_kg:null;r.custo_produto=valid(r.cpv_kg)&&weight!=null?r.cpv_kg*weight:null;r.custo_pallet=valid(r.pallet)&&weight!=null?r.pallet*weight:null;
  r.valida_pallet=valid(r.pallet)?(r.pallet>0?'Aplicado':'Sem custo'):null;r.desc_pallet=valid(r.pallet)?(r.pallet>0?'Sim':'Não'):null;
  const [year,week]=iso(r.data);r.semana=week;r.canal_prod_semana=r.canal_venda?r.canal_venda+' : '+r.produto+' : '+year+'-W'+String(week).padStart(2,'0'):null;
  r._nfKey=key(r.empresa_contexto,r.unidade,code(r.serie),code(r.nf));r._customerKey=key(r.empresa_contexto,r.unidade,code(r.cliente));r._productKey=key(g,code(r.produto));r._cityKey=r.cidade?key(g,r.uf,r.cidade):null;r._dayCityKey=r.cidade?key(g,r.data,r.uf,r.cidade,code(r.produto)):null;r._dayRegionKey=r.vendedor_pai?key(g,r.data,r.vendedor_pai,code(r.produto)):null;r._weekKey=r.canal_venda?key(g,year,week,r.canal_venda,code(r.produto)):null;
  put(maps.product,r._productKey,r.fob_total,weight);put(maps.city,r._cityKey,r.frete_calculado,r.peso_frete);put(maps.dayCity,r._dayCityKey,r.valor_produto,weight);put(maps.dayRegion,r._dayRegionKey,r.valor_produto,weight);put(maps.week,r._weekKey,r.fob_total,weight);put(maps.nf,r._nfKey,0,weight);
  const expenses=['desp_admin','desp_financeira','desp_comercial','desp_logistica','desp_produto'];for(const k of expenses){r[k]=null;r._derivedReasons[k]='Fonte financeira identificada, mas abrangência, sinal e rateio das despesas ainda não definidos. Não copiar valores antigos do Excel nem duplicar frete/comissão. Contas: 610, 7500, 410 e 510.';}
  const accounts={desp_admin:'610',desp_financeira:'7500',desp_comercial:'410',desp_logistica:'510'};const areas={'10':'21','111':'18','102':'26','180':'65'};for(const [k,account] of Object.entries(accounts)){const source=financial.filter(x=>x.conta===account&&[areas[r.unidade],...(k==='desp_admin'?['24']:[])].includes(x.area));r._derivedTrace[k]='Fontes dispon?veis na compet?ncia: '+(source.length?source.map(x=>'?rea '+x.area+' '+x.area_nome+' / conta '+x.conta+' / realizado '+x.realizado).join('; '):'nenhuma linha no recorte da unidade.');}
  r.fob_liquido=null;r.resultado=null;r.resultado_impostos=null;r.desp_produto_total=null;r.margem=null;r.margem_liquida=null;r.ponderado_margem=null;
  for(const k of ['fob_liquido','resultado','resultado_impostos','desp_produto_total','margem','margem_liquida','ponderado_margem'])r._derivedReasons[k]='Depende do rateio de despesas por produto, ainda não definido.';
  if(!(r.cpv_kg>0)){r._derivedReasons.margem='NÃO POSSUI CPV positivo.';r._derivedReasons.margem_liquida='NÃO POSSUI CPV positivo.';}
  r.cond_confere=r.cond_pag_nota&&r.cond_pag_cliente?(String(r.cond_pag_nota).trim()===String(r.cond_pag_cliente).trim()?'Igual':'Diferente'):null;
  r.rota_confere=r.rota_cliente!=null&&r.rota_pedido!=null?(String(r.rota_cliente).trim()===String(r.rota_pedido).trim()?'Igual':'Diferente'):null;
 }
 for(const r of rows){const weight=kg(r)?r.peso:null,nf=maps.nf.get(r._nfKey);r.qtd_prod_nf=nf.count;r.qtd_nfs=1/nf.count;r.peso_nf=nf.missing?null:nf.weight;put(maps.customer,r._customerKey,r.qtd_nfs,0);
  for(const [k,map,kval] of [['pm_fob',maps.product,r._productKey],['pm_frete_cidade',maps.city,r._cityKey],['pm_cidade',maps.dayCity,r._dayCityKey],['pm_regiao',maps.dayRegion,r._dayRegionKey],['pm_semana',maps.week,r._weekKey]]){r[k]=average(map,kval);const a=map.get(kval);r._derivedTrace[k]=a?'Soma numerador '+a.value+' / soma peso '+a.weight+'; '+a.count+' itens; contém dado ausente: '+a.missing:'Chave de agrupamento indisponível';if(r[k]==null)r._derivedReasons[k]='Grupo sem chave, peso válido ou com dado necessário ausente. '+r._derivedTrace[k];}
  if(r.pm_frete_cidade==null){const city=maps.city.get(r._cityKey);if(city&&!city.missing&&city.value===0)r.pm_frete_cidade=0;}
  r.dif_fob=valid(r.fob_kg)&&valid(r.pm_fob)?r.fob_kg-r.pm_fob:null;r.projetado_preco=valid(r.dif_fob)&&weight!=null?r.dif_fob*weight:null;r.variacao_fob=valid(r.dif_fob)&&r.pm_fob!==0&&valid(r.pm_fob)?r.dif_fob/r.pm_fob:null;
  r.dif_frete_cidade=valid(r.frete_kg)&&valid(r.pm_frete_cidade)?r.frete_kg-r.pm_frete_cidade:null;r.variacao_frete=r.pm_frete_cidade===0?0:valid(r.dif_frete_cidade)&&valid(r.pm_frete_cidade)?r.dif_frete_cidade/r.pm_frete_cidade:null;
  r.dif_pm_cidade=valid(r.preco_praticado)&&valid(r.pm_cidade)?r.preco_praticado-r.pm_cidade:null;r.dif_pm_regiao=valid(r.preco_praticado)&&valid(r.pm_regiao)?r.preco_praticado-r.pm_regiao:null;r.impacto_cidade=valid(r.dif_pm_cidade)&&weight!=null?r.dif_pm_cidade*weight:null;
  r.ponderacao=valid(r.prazo)&&valid(r.fob_total)?r.prazo*r.fob_total:null;
  Object.assign(r._derivedTrace,{
   fob_total:r.fob_kg+' x '+weight,
   dif_fob:r.fob_kg+' - '+r.pm_fob,
   projetado_preco:r.dif_fob+' x '+weight,
   variacao_fob:r.dif_fob+' / '+r.pm_fob,
   frete_calculado:r.frete_kg+' x '+weight,
   peso_frete:r.frete_kg+' > 0 ? '+weight+' : 0',
   dif_frete_cidade:r.frete_kg+' - '+r.pm_frete_cidade,
   variacao_frete:r.pm_frete_cidade+' = 0 ? 0 : '+r.dif_frete_cidade+' / '+r.pm_frete_cidade,
   comissao_calculada:'Comissão original do item '+r.comissao+' / '+weight+' x '+weight+'; sem acréscimos nesta etapa',
   fob_menos_cpv:r.fob_kg+' - '+r.cpv_kg,
   reversa_calculada:'Valor rateado original do item: '+r.reversa,
   descarga_calculada:r.descarga_kg+' x '+weight,
   contrato_calculado:'Contrato original do item '+r.contrato+' / '+weight+' x '+weight,
   dif_pm_cidade:r.preco_praticado+' - '+r.pm_cidade,
   dif_pm_regiao:r.preco_praticado+' - '+r.pm_regiao,
   impacto_cidade:r.dif_pm_cidade+' x '+weight,
   custo_pallet:r.pallet+' x '+weight,
   custo_produto:r.cpv_kg+' x '+weight,
   ponderacao:r.prazo+' x '+r.fob_total,
   cond_confere:String(r.cond_pag_nota)+' comparado com '+String(r.cond_pag_cliente),
   rota_confere:String(r.rota_pedido)+' comparado com '+String(r.rota_cliente),
   canal_venda:'Tipo cadastrado: '+r.canal_cadastro+'; vendedor pai: '+r.vendedor_pai+'; origem: '+r.origem_vendedor,
   vendedor_pai:r.origem_vendedor,
   semana:'Data '+r.data+' -> ano/semana ISO '+iso(r.data).join('/')
  });
  r._derivedTrace.qtd_nfs='1 / '+r.qtd_prod_nf;r._derivedTrace.peso_nf='Soma peso de '+nf.count+' linhas da NF = '+r.peso_nf;
 }
 for(const r of rows){const count=maps.customer.get(r._customerKey).value;r.qtd_venda_unica=Math.abs(count-1)<1e-9?r.qtd_nfs:0;r._derivedTrace.qtd_venda_unica='Soma das frações NF do cliente = '+count+'; fração do item = '+r.qtd_nfs;}
 return rows;
}
function explain(r,k){const c=columns.find(c=>c.key===k);if(!c)return null;const inputs={preco_praticado:r.preco_praticado,peso:r.peso,valor_produto:r.valor_produto,fob_kg:r.fob_kg,fob_total:r.fob_total,pm_fob:r.pm_fob,frete_kg:r.frete_kg,comissao_total:r.comissao,contrato_total:r.contrato,reversa_total:r.reversa,pallet_kg:r.pallet,descarga_kg:r.descarga_kg,cpv_kg:r.cpv_kg,imposto_kg:r.impostos,prazo:r.prazo,cidade:r.cidade,uf:r.uf,vendedor_pai:r.vendedor_pai,canal:r.canal_venda};return {title:c.label,text:['Fórmula: '+c.formula,'Referência: '+c.reference,'Período e grupo: '+r.data+' / '+group(r)+' / produto '+r.produto,r._derivedTrace[k],r._derivedReasons[k]?'Pendência: '+r._derivedReasons[k]:null,'Entradas do item:\n'+Object.entries(inputs).map(([k,v])=>k+': '+(v??'ausente')).join('\n'),'Resultado: '+(r[k]??'Não calculado; zero apenas visual')].filter(Boolean).join('\n\n')};}
root.CFOPDerived={columns,derive,explain};
})(typeof window!=='undefined'?window:globalThis);
