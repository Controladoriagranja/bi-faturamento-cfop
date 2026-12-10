(() => {
 'use strict';
 const $=id=>document.getElementById(id),endpoint=APP_CONFIG.fretesOperacionais||'/api/comercial/fretes-operacionais',storage='cfop-fretes-operacionais-v1';
 const labels={PENDENTE:'A preencher',PREENCHIDO:'Preenchido no Portal',REVISAR_IDENTIFICACAO:'Revisar identificação',COBERTO_CADASTRO:'Já atendido por cadastro',IGNORADO:'Ignorada — frete zero'};
 let rows=[],total=0,page=1,busy=false,uncertain=false,applied=null,next=false,pageCount=1;const drafts=new Map(),inputs=new Map();
 const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const key=r=>JSON.stringify([r.empresa,r.unidade,r.serie,r.nf,r.ano_nf]);
 const format=(v,d=2)=>v===null||v===undefined?'—':Number(v).toLocaleString('pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d});
 function dates(){const d=new Date();const iso=x=>`${x.getFullYear()}-${String(x.getMonth()+1).padStart(2,'0')}-${String(x.getDate()).padStart(2,'0')}`;return {start:iso(new Date(d.getFullYear(),d.getMonth(),1)),end:iso(d)};}
 function message(text,error=false){$('fretes-message').textContent=text;$('fretes-message').classList.toggle('error',error);}
 async function checkWriter(){const result=await apiGet(endpoint+'/diagnostico');if(!result.disponivel){const error=new Error((result.mensagem||'A conexao de gravacao precisa ser configurada na API.')+' [Diagnóstico: '+(result.codigo||'ESCRITA_INDISPONIVEL')+']');error.uncertain=false;throw error;}}
 function amount(v){let s=v.trim();if(!s)return null;if(!/^\d+(?:[,.]\d{1,10})?$/.test(s))throw Error('Use até 10 casas decimais, sem separador de milhar.');s=s.replace(',','.');let [a,b='']=s.split('.');a=a.replace(/^0+(?=\d)/,'');if(a.length>8||!/[1-9]/.test(a+b))throw Error('Informe frete/kg maior que zero. Para confirmar zero, use Ignorar.');return a+'.'+b.padEnd(10,'0');}
 function original(r){if(r.status_frete==='IGNORADO'||r.frete_manual_kg===null||r.frete_manual_kg===undefined)return '';const [a,b='']=String(r.frete_manual_kg).split('.');let n=BigInt(a+b.slice(0,10).padEnd(10,'0'));if(Number(b[10]||0)>=5)n++;const text=n.toString().padStart(11,'0');return text.slice(0,-10)+','+text.slice(-10);}
 function totalFor(rate,weight){const parts=v=>{const [a,b='']=String(v).split('.');return [BigInt(a+b),b.length];};const [r,rs]=parts(rate),[w,ws]=parts(weight),den=10n**BigInt(rs+ws);const cents=(r*w*100n+den/2n)/den,t=cents.toString().padStart(3,'0');return t.slice(0,-2)+'.'+t.slice(-2);}
 function updateState(){const valid=[...drafts.values()].every(d=>!d.error&&d.value);$('fretes-dirty').textContent=`${drafts.size} nota(s) com preenchimento alterado.`;$('fretes-save').disabled=busy||uncertain||!drafts.size||!valid;$('fretes-prev').disabled=busy||page<=1;$('fretes-next').disabled=busy||!next;}
 function filters(){return {data_inicio:$('fretes-start').value,data_fim:$('fretes-end').value,unidade:$('fretes-unit').value,status:$('fretes-status-filter').value,busca:$('fretes-search').value.trim()};}
 function discard(){return !drafts.size||window.confirm('Há preenchimentos não salvos. Descartar para consultar novamente?');}
 function change(r){const c=inputs.get(key(r));let value=null,error='';try{value=amount(c.input.value);if(value&&totalFor(value,r.peso_total_nf)==='0.00')throw Error('Este frete/kg resulta em total menor que R$ 0,01.');}catch(e){error=e.message;}
  if(!error&&value===amount(original(r)))drafts.delete(key(r));else drafts.set(key(r),{row:r,value,error});
  c.input.setAttribute('aria-invalid',String(!!error));c.error.textContent=error;c.tr.dataset.dirty=String(drafts.has(key(r)));c.preview.textContent=value&&!error?format(totalFor(value,r.peso_total_nf),2):format(r.frete_manual_total,2);updateState();
 }
 function render(summary={}){
  $('fretes-summary').replaceChildren(...Object.entries(labels).map(([status,label])=>{const b=el('button',label);b.type='button';b.setAttribute('aria-pressed',String(applied?.status===status));b.append(el('strong',summary[status]||0));b.onclick=()=>{if(!busy&&discard()){$('fretes-status-filter').value=status;load();}};return b;}));
  const body=$('fretes-body');body.replaceChildren();inputs.clear();
  for(const r of rows){const tr=el('tr');tr.append(el('td',`${r.nf} / ${r.serie}`),el('td',`${r.empresa} / ${r.unidade}`),el('td',r.data.split('-').reverse().join('/')),el('td',r.cliente||'—'),el('td',format(r.peso_total_nf,3)),el('td',r.quantidade_itens));
   const situation=el('td',labels[r.status_frete]||r.status_frete);situation.append(el('small',r.motivo));tr.append(situation);
   const value=el('td'),preview=el('td',format(r.frete_manual_total,2));
   if(['PENDENTE','PREENCHIDO','IGNORADO'].includes(r.status_frete)&&r.peso_total_nf){const input=el('input');input.type='text';input.inputMode='decimal';input.value=original(r);input.placeholder='Preencher R$/kg';input.setAttribute('aria-label',`Frete por kg da NF ${r.nf}`);const error=el('small');input.disabled=busy||uncertain;input.oninput=()=>change(r);value.append(input,error);inputs.set(key(r),{input,error,preview,tr});}
   else value.append(el('span',r.status_frete==='COBERTO_CADASTRO'?'Cadastro existente':'Revisar origem'));
   const actions=el('td'),detail=el('button','Itens e motivo'),history=el('button','Histórico'),ignore=el('button','Ignorar');detail.type=history.type=ignore.type='button';ignore.disabled=busy||uncertain||!['PENDENTE','PREENCHIDO'].includes(r.status_frete);ignore.title='Confirmar frete zero no FOB para esta NF';ignore.onclick=()=>ignoreFor(r);detail.onclick=()=>details(r);history.onclick=()=>historyFor(r);actions.append(detail,document.createTextNode(' '),history,document.createTextNode(' '),ignore);tr.append(value,preview,actions);body.append(tr);
  }
  if(!rows.length){const tr=el('tr'),td=el('td','Nenhuma nota encontrada nesta situação e período.');td.colSpan=10;tr.append(td);body.append(tr);}
  $('fretes-count').textContent=`${total} nota(s) · Página ${page} de ${pageCount}`;updateState();
 }
 async function fetchPage(f){
  const units=f.unidade?f.unidade.split(',').filter(u=>['10','111','180'].includes(u)):[''];
  if(!units.length)return {notas:[],total:0,resumo:{},pageCount:1,next:false};
  const size=Math.max(1,Math.floor(30/units.length));
  const responses=await Promise.all(units.map(unidade=>apiGet(endpoint,{...f,unidade,pagina:page,tamanho:size})));
  const summary={};for(const data of responses)for(const [status,n] of Object.entries(data.resumo||{}))summary[status]=(summary[status]||0)+n;
  const pages=Math.max(1,...responses.map(data=>Math.ceil(data.total/size)));
  return {notas:responses.flatMap(data=>data.notas).sort((a,b)=>[a.data,a.empresa,a.unidade,a.serie,a.nf].join('|').localeCompare([b.data,b.empresa,b.unidade,b.serie,b.nf].join('|'))),total:responses.reduce((n,data)=>n+data.total,0),resumo:summary,pageCount:pages,next:page<pages};
 }
 async function load(reset=true){if(busy)return;const f=filters();if(!f.data_inicio||!f.data_fim)return;
  const days=(new Date(f.data_fim+'T00:00:00Z')-new Date(f.data_inicio+'T00:00:00Z'))/86400000;if(days<0||days>31){message('Consulte um intervalo de até 32 dias.',true);return;}
  if(reset)page=1;drafts.clear();rows=[];total=0;next=false;pageCount=1;applied=f;uncertain=false;busy=true;render();message('Consultando notas da base tratada…');try{sessionStorage.setItem(storage,JSON.stringify(f));}catch(_){}
  try{const data=await fetchPage(f);rows=data.notas;total=data.total;pageCount=data.pageCount;next=data.next;FreightContext.setApplied(f);$('fretes-billing-link').href=FreightContext.href('index.html',f);busy=false;render(data.resumo);$('fretes-period').textContent=f.data_inicio.split('-').reverse().join('/')+' a '+f.data_fim.split('-').reverse().join('/');message('Consulta atualizada. Preencha o frete por kg nas células amarelas.');return true;}
  catch(e){busy=false;rows=[];total=0;next=false;pageCount=1;render();message(e.message,true);$('fretes-body').replaceChildren();const tr=el('tr'),td=el('td','Consulta indisponível. Confira sua permissão comercial.frete.editar e a instalação do novo módulo da API.');td.colSpan=10;tr.append(td);$('fretes-body').append(tr);return false;}finally{busy=false;updateState();}
 }
 function details(r){$('fretes-dialog-title').textContent=`NF ${r.nf} · Série ${r.serie}`;const body=$('fretes-dialog-body');body.replaceChildren(el('p',r.motivo),el('p',`Peso integral da NF: ${format(r.peso_total_nf,3)} kg. ${r.itens_tratados} item(ns) com frete da origem zero/nulo na base tratada, de ${r.quantidade_itens} item(ns) da NF integral.`));
  const table=el('table'),head=el('tr');['Produto','Descrição','Peso (kg)','CFOP','Frete da origem/kg','Frete aplicado/kg'].forEach(s=>head.append(el('th',s)));table.append(head);for(const i of (r.itens_nf||r.itens)){const tr=el('tr');[i.produto,i.descricao,format(i.peso,3),i.cfop,format(i.frete_original,6),format(i.frete_aplicado,6)].forEach(s=>tr.append(el('td',s)));table.append(tr);}body.append(table);$('fretes-dialog').showModal();
 }
 async function historyFor(r){
  $('fretes-dialog-title').textContent=`Histórico da NF ${r.nf}`;$('fretes-dialog-body').textContent='Consultando histórico…';$('fretes-dialog').showModal();
  try{const data=await apiGet(endpoint+'/historico',{empresa:r.empresa,unidade:r.unidade,serie:r.serie,nf:r.nf,ano_nf:r.ano_nf});const body=$('fretes-dialog-body');body.replaceChildren();
   if(!data.eventos.length)body.append(el('p','Nenhuma alteração registrada por esta nova tela. Cadastros antigos mantêm os metadados originais.'));
   for(const e of data.eventos){const d=el('dl');d.append(el('dt',`${new Date(e.ocorrido_em).toLocaleString('pt-BR')} · Usuário CENTRAL ${e.usuario_id}`),el('dd',e.motivo));
    if(e.depois?.acao)d.append(el('dt','Decisão'),el('dd',e.depois.acao==='IGNORAR_ZERO'?'Frete zero confirmado (Ignorar)':'Frete manual preenchido; substitui a confirmação de zero'));
    else{d.append(el('dt','Frete total: anterior → novo'),el('dd',`${format(e.antes?.frete_total)} → ${format(e.depois?.frete_total)}`));if(e.depois?.frete_kg_informado)d.append(el('dt','Frete/kg informado'),el('dd',format(e.depois.frete_kg_informado,10)));}
    body.append(d);
   }
  }catch(e){$('fretes-dialog-body').textContent=e.message;}
 }
 function ignoreFor(r){
  if(busy||uncertain)return;
  const dialog=$('fretes-dialog'),body=$('fretes-dialog-body');
  $('fretes-dialog-title').textContent=`Ignorar NF ${r.nf} / série ${r.serie}`;
  body.replaceChildren(el('p','Ao salvar, o frete desta NF será confirmado como zero no cálculo FOB. A decisão e o motivo ficarão no histórico.'));
  if([...drafts.keys()].some(k=>k!==key(r))){body.append(el('p','Há preenchimentos alterados em outras notas. Salve ou descarte essas alterações antes de ignorar esta NF.'));dialog.showModal();return;}
  if(drafts.has(key(r)))body.append(el('p','O preenchimento ainda não salvo desta nota será substituído pela confirmação de frete zero.'));
  const label=el('label','Motivo da confirmação de frete zero'),reason=el('textarea');label.className='field';reason.id='fretes-ignore-reason';reason.rows=3;reason.maxLength=500;reason.minLength=5;reason.required=true;reason.value=$('fretes-reason').value;label.append(reason);
  const error=el('p');error.setAttribute('role','alert');error.className='status error';
  const save=el('button','Confirmar frete zero e salvar');save.type='button';save.className='primary-button';
  const cancel=el('button','Cancelar');cancel.type='button';cancel.onclick=()=>dialog.close();
  save.onclick=async()=>{const motivo=reason.value.trim();if(motivo.length<5){error.textContent='Informe um motivo com pelo menos cinco caracteres.';reason.focus();return;}save.disabled=cancel.disabled=$('fretes-close').disabled=true;reason.disabled=true;error.textContent='';
   const ok=await saveIgnored(r,motivo);
   $('fretes-close').disabled=false;if(ok)dialog.close();else{error.textContent=$('fretes-message').textContent;cancel.disabled=false;}
  };
  body.append(label,error,save,document.createTextNode(' '),cancel);dialog.showModal();reason.focus();
 }
 async function saveIgnored(r,motivo){
  busy=true;updateState();$('fretes-body').querySelectorAll('input,button').forEach(n=>n.disabled=true);message('Registrando frete zero…');
  try{await checkWriter();await apiPut(endpoint+'/ignorar',{empresa:r.empresa,unidade:r.unidade,serie:r.serie,nf:r.nf,ano_nf:r.ano_nf,versao:r.versao,versao_decisao:r.versao_decisao||0,assinatura_nf:r.assinatura_nf,motivo});drafts.delete(key(r));FreightContext.notify(applied);busy=false;const refreshed=await load();message(refreshed?'NF ignorada com frete zero confirmado no FOB e histórico registrado.':'Decisão salva. Consulte novamente para atualizar a lista.',!refreshed);return true;}
  catch(e){busy=false;uncertain=!!e.uncertain;message(e.message,true);$('fretes-body').querySelectorAll('input,button').forEach(n=>n.disabled=true);updateState();return false;}
 }
 $('fretes-save').onclick=async()=>{if(busy||uncertain||!drafts.size)return;const reason=$('fretes-reason').value.trim();if(reason.length<5){message('Informe o motivo do preenchimento ou ajuste.',true);$('fretes-reason').focus();return;}const selected=[...drafts.values()];if(selected.some(d=>d.error||!d.value))return;
  busy=true;updateState();for(const c of inputs.values())c.input.disabled=true;message('Salvando os fretes e o histórico…');
  try{await checkWriter();await apiPut(endpoint,{fretes:selected.map(d=>({empresa:d.row.empresa,unidade:d.row.unidade,serie:d.row.serie,nf:d.row.nf,ano_nf:d.row.ano_nf,peso_total_nf:String(d.row.peso_total_nf),versao:d.row.versao,versao_decisao:d.row.versao_decisao||0,frete_kg:d.value,assinatura_nf:d.row.assinatura_nf,motivo:reason}))});drafts.clear();FreightContext.notify(applied);busy=false;const refreshed=await load();message(refreshed?'Fretes salvos com histórico. Os valores ficam disponíveis para o cálculo FOB.':'Fretes salvos. Não foi possível recarregar a consulta; consulte novamente.',!refreshed);}
  catch(e){busy=false;uncertain=!!e.uncertain;message(e.message,true);for(const c of inputs.values())c.input.disabled=uncertain;updateState();}
 };
 $('fretes-filters').onsubmit=e=>{e.preventDefault();if(!busy&&discard())load();};$('fretes-prev').onclick=()=>{if(discard()){page--;load(false);}};$('fretes-next').onclick=()=>{if(discard()){page++;load(false);}};
 $('fretes-clear').onclick=()=>{if(busy||!discard())return;const d=dates();$('fretes-start').value=d.start;$('fretes-end').value=d.end;$('fretes-unit').value='';$('fretes-search').value='';$('fretes-status-filter').value='PENDENTE';load();};$('fretes-close').onclick=()=>$('fretes-dialog').close();window.addEventListener('beforeunload',e=>{if(drafts.size){e.preventDefault();e.returnValue='';}});
 const d=dates();let saved={};try{saved=JSON.parse(sessionStorage.getItem(storage)||'{}')||{};}catch(_){}const incoming=FreightContext.consume();if(incoming)saved={...incoming,unidade:(incoming.unidade||[]).join(','),status:'PENDENTE',busca:''};
 if(saved.unidade&&![...$('fretes-unit').options].some(o=>o.value===saved.unidade)){const option=el('option','Unidades do relatório: '+saved.unidade);option.value=saved.unidade;$('fretes-unit').append(option);}
 $('fretes-start').value=saved.data_inicio||d.start;$('fretes-end').value=saved.data_fim||d.end;$('fretes-unit').value=saved.unidade||'';$('fretes-search').value=saved.busca||'';$('fretes-status-filter').value=saved.status||'PENDENTE';load();
})();
