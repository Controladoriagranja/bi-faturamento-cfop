/* Aviso independente: frete nao altera indicadores de faturamento. */
class FreightPendingNotice {
 constructor(node){
  this.node=node;this.context=null;this.sequence=0;this.lastCheck=0;this.controller=null;
  const refresh=()=>{if(!document.hidden&&Date.now()-this.lastCheck>5000)this.refresh();};
  window.addEventListener('focus',refresh);window.addEventListener('pageshow',refresh);document.addEventListener('visibilitychange',refresh);
  FreightContext.subscribe(changed=>{const own=this.context;if(!own||changed.data_fim<own.data_inicio||changed.data_inicio>own.data_fim)return;const a=own.unidade||[],b=changed.unidade||[];if(!a.length||!b.length||a.some(u=>b.includes(u)))this.refresh(true);});
  this.timer=setInterval(()=>{if(!document.hidden&&Date.now()-this.lastCheck>=60000)this.refresh();},60000);
 }
 set(value){this.context=FreightContext.normalize(value);this.sequence++;this.controller?.abort();this.lastCheck=0;if(!this.context){this.node.hidden=true;return;}this.refresh();}
 async refresh(force=false){
  const context=this.context;if(!context)return;if(this.loading){if(force){this.sequence++;this.controller?.abort();}return;}
  this.controller?.abort();this.controller=new AbortController();const own=++this.sequence;this.lastCheck=Date.now();this.loading=true;
  this.node.href=FreightContext.href('frete-pendente.html',context);this.node.hidden=false;this.node.classList.add('checking');this.node.textContent='Verificando fretes a preencher neste recorte…';
  const days=(Date.parse(context.data_fim)-Date.parse(context.data_inicio))/86400000;
  if(days>31){this.node.classList.remove('checking');this.node.textContent='Fretes a preencher: a consulta de pendências aceita até 32 dias. Abrir para selecionar o mês →';this.loading=false;return;}
  try{
   const units=context.unidade?.length?context.unidade.filter(u=>u!=='102'):[''];
   const results=await Promise.all(units.map(unidade=>apiGet(APP_CONFIG.fretesOperacionais,{data_inicio:context.data_inicio,data_fim:context.data_fim,unidade,status:'PENDENTE',pagina:1,tamanho:1},{signal:this.controller.signal})));
   if(own!==this.sequence)return;
   let pending=0,review=0;for(const data of results){if(!Number.isInteger(data.total)||data.total<0)throw Error('Contagem de fretes inválida.');pending+=data.total;review+=Number(data.resumo?.REVISAR_IDENTIFICACAO||0);}
   this.node.classList.remove('checking');
   if(!pending&&!review){this.node.hidden=true;return;}
   this.node.textContent=[pending?`${pending} NF${pending===1?'':'s'} com frete a preencher`:'',review?`${review} NF${review===1?'':'s'} para revisão`:''].filter(Boolean).join(' · ')+'. Abrir Fretes a preencher →';
  }catch(error){if(own!==this.sequence||error.name==='AbortError')return;this.node.classList.remove('checking');this.node.textContent='Não foi possível conferir as pendências de frete. Abrir Fretes a preencher →';this.node.title=error.message;}
  finally{this.loading=false;if(own!==this.sequence&&this.context)this.refresh();}
 }
}
