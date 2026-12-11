/* Aviso independente: frete nao altera indicadores de faturamento. */
class FreightPendingNotice {
 constructor(node){
  this.node=node;this.context=null;this.sequence=0;this.lastCheck=0;this.controller=null;
  node.addEventListener('click',event=>{event.preventDefault();if(this.context)FreightSubreport.open(this.context);});
  const refresh=()=>{if(!document.hidden&&Date.now()-this.lastCheck>5000)this.refresh();};
  window.addEventListener('focus',refresh);window.addEventListener('pageshow',refresh);document.addEventListener('visibilitychange',refresh);
  FreightContext.subscribe(changed=>{const own=this.context;if(!own||changed.data_fim<own.data_inicio||changed.data_inicio>own.data_fim)return;const a=own.unidade||[],b=changed.unidade||[];if(!a.length||!b.length||a.some(u=>b.includes(u)))this.refresh(true);});
  this.timer=setInterval(()=>{if(!document.hidden&&Date.now()-this.lastCheck>=60000)this.refresh();},60000);
 }
 set(value){this.context=FreightContext.normalize(value);this.sequence++;this.controller?.abort();this.lastCheck=0;if(!this.context){this.node.hidden=true;return;}this.refresh();}
 async refresh(force=false){
  const context=this.context;if(!context)return;if(this.loading){if(force){this.sequence++;this.controller?.abort();}return;}
  this.controller?.abort();this.controller=new AbortController();const own=++this.sequence;this.lastCheck=Date.now();this.loading=true;
  this.node.href='#fretes-pendentes';this.node.hidden=false;this.node.classList.add('checking');this.node.textContent='Verificando fretes a preencher neste recorte…';
  const days=(Date.parse(context.data_fim)-Date.parse(context.data_inicio))/86400000;
  if(days>31){this.node.classList.remove('checking');this.node.textContent='Consultar fretes pendentes deste período por mês →';this.loading=false;return;}
  try{
   const units=context.unidade?.length?context.unidade.filter(u=>u!=='102'):[''];
   const results=await Promise.all(units.map(unidade=>apiGet(APP_CONFIG.fretesOperacionais,{data_inicio:context.data_inicio,data_fim:context.data_fim,unidade,status:'PENDENTE',pagina:1,tamanho:1},{signal:this.controller.signal})));
   if(own!==this.sequence)return;
   let pending=0,review=0;for(const data of results){if(!Number.isInteger(data.total)||data.total<0)throw Error('Contagem de fretes inválida.');pending+=data.total;review+=Number(data.resumo?.REVISAR_IDENTIFICACAO||0);}
   this.node.classList.remove('checking');
   if(!pending&&!review){this.node.hidden=true;return;}
   this.node.textContent=[pending?`${pending} NF${pending===1?'':'s'} com frete a preencher`:'',review?`${review} NF${review===1?'':'s'} para revisão`:''].filter(Boolean).join(' · ')+'. Consultar fretes pendentes →';
  }catch(error){if(own!==this.sequence||error.name==='AbortError')return;this.node.classList.remove('checking');this.node.textContent='Não foi possível conferir as pendências de frete. Consultar subrelatório →';this.node.title=error.message;}
  finally{this.loading=false;if(own!==this.sequence&&this.context)this.refresh();}
 }
}

/* Subrelatório compartilhado, somente leitura; nenhum cadastro é alterado aqui. */
const FreightSubreport=(()=>{
 let dialog,context,periods=[],page=1,controller,sequence=0;
 const make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const number=v=>v==null?'—':Number(v).toLocaleString('pt-BR',{maximumFractionDigits:3});
 const date=v=>String(v||'').split('-').reverse().join('/');
 function chunks(start,end){const rows=[];let current=start;while(current<=end){const [y,m]=current.split('-').map(Number);const last=new Date(Date.UTC(y,m,0)).toISOString().slice(0,10),finish=last<end?last:end;rows.push({data_inicio:current,data_fim:finish});current=new Date(Date.parse(finish+'T00:00:00Z')+86400000).toISOString().slice(0,10);}return rows;}
 function init(){if(dialog)return;
  dialog=make('dialog');dialog.className='freight-subreport';dialog.setAttribute('aria-labelledby','freight-subreport-title');
  dialog.innerHTML='<header><div><h2 id="freight-subreport-title">Fretes pendentes</h2><p id="freight-subreport-period"></p></div><button type="button" id="freight-subreport-close">← Voltar ao relatório</button></header><div class="freight-subreport-tools"><label>Recorte<select id="freight-subreport-month"></select></label><span>Somente NFs com frete a preencher. Cadastro pelo aplicativo local.</span></div><p id="freight-subreport-status" role="status"></p><div class="freight-subreport-scroll"><table><thead><tr><th>NF / Série</th><th>Empresa / Unidade</th><th>Data</th><th>Cliente</th><th>Peso integral (kg)</th><th>Itens</th><th>Motivo / itens da NF</th></tr></thead><tbody id="freight-subreport-body"></tbody></table></div><footer><button type="button" id="freight-subreport-prev">← Anterior</button><span id="freight-subreport-page"></span><button type="button" id="freight-subreport-next">Próxima →</button></footer>';
  document.body.append(dialog);dialog.querySelector('#freight-subreport-close').onclick=()=>dialog.close();dialog.addEventListener('close',()=>{sequence++;controller?.abort();});
  dialog.querySelector('select').onchange=()=>{page=1;load();};dialog.querySelector('#freight-subreport-prev').onclick=()=>{page--;load();};dialog.querySelector('#freight-subreport-next').onclick=()=>{page++;load();};
 }
 async function load(){
  controller?.abort();controller=new AbortController();const own=++sequence,part=periods[Number(dialog.querySelector('select').value)||0];
  const status=dialog.querySelector('#freight-subreport-status'),body=dialog.querySelector('tbody'),prev=dialog.querySelector('#freight-subreport-prev'),next=dialog.querySelector('#freight-subreport-next');
  prev.disabled=true;next.disabled=true;body.replaceChildren();status.textContent='Consultando apenas os fretes pendentes…';
  try{
   const units=context.unidade?.length?context.unidade.filter(v=>v!=='102'):[''];
   const results=await Promise.all(units.map(unidade=>apiGet(APP_CONFIG.fretesOperacionais,{...part,unidade,status:'PENDENTE',pagina:page,tamanho:30},{signal:controller.signal})));
   if(own!==sequence)return;let total=0,more=false;const notes=new Map();
   for(const data of results){if(!Array.isArray(data.notas)||!Number.isInteger(data.total))throw Error('Resposta de fretes inválida.');total+=data.total;more ||=page*30<data.total;for(const row of data.notas){if(row.status_frete!=='PENDENTE')continue;notes.set(JSON.stringify([row.empresa,row.unidade,row.serie,row.nf,row.ano_nf]),row);}}
   for(const row of [...notes.values()].sort((a,b)=>String(a.data).localeCompare(String(b.data))||String(a.nf).localeCompare(String(b.nf)))){
    const tr=make('tr');for(const value of [row.nf+' / '+row.serie,row.empresa+' / '+row.unidade,date(row.data),row.cliente,number(row.peso_total_nf),row.quantidade_itens])tr.append(make('td',value));
    const td=make('td'),details=make('details');details.append(make('summary',row.motivo||'Frete tipo 1 não informado.'));const list=make('ul');for(const item of row.itens||[]){list.append(make('li',`${item.produto} · ${item.descricao||''} · ${number(item.peso)} kg`));}details.append(list);td.append(details);tr.append(td);body.append(tr);
   }
   if(!notes.size){const tr=make('tr'),td=make('td','Nenhum frete pendente neste recorte.');td.colSpan=7;tr.append(td);body.append(tr);}
   status.textContent='Consulta de pendências de frete; os filtros do relatório principal foram preservados.';dialog.querySelector('#freight-subreport-page').textContent=`${total} NFs · página ${page}`;prev.disabled=page===1;next.disabled=!more;
  }catch(e){if(e.name==='AbortError'||own!==sequence)return;status.textContent=e.message||'Não foi possível consultar. Tente novamente.';}
 }
 function open(value){const normalized=FreightContext.normalize(value);if(!normalized)return;init();context=normalized;page=1;periods=chunks(context.data_inicio,context.data_fim);const select=dialog.querySelector('select');select.replaceChildren(...periods.map((part,i)=>{const o=make('option',date(part.data_inicio)+' a '+date(part.data_fim));o.value=String(i);return o;}));dialog.querySelector('#freight-subreport-period').textContent=date(context.data_inicio)+' a '+date(context.data_fim);if(!dialog.open)dialog.showModal();load();}
 // Links antigos de frete também abrem o subrelatório; não saem da página.
 document.addEventListener('click',event=>{const a=event.target.closest('a[href]');if(!a)return;let url;try{url=new URL(a.href,location.href);}catch{return;}if(!url.pathname.endsWith('/frete-pendente.html'))return;const start=url.searchParams.get('data_inicio'),end=url.searchParams.get('data_fim');if(!start||!end)return;event.preventDefault();open({data_inicio:start,data_fim:end,unidade:url.searchParams.getAll('unidade')});});
 return {open};
})();
