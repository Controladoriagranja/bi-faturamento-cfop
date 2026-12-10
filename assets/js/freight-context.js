/* Compartilha somente periodo/unidades e avisos de atualizacao, sem dados financeiros. */
(() => {
 'use strict';
 const eventKey='cfop-frete-salvo-v1',allowed=['10','111','180','102'];
 function normalize(value){
  if(!value||typeof value!=='object')return null;
  const result={};for(const field of ['data_inicio','data_fim']){const v=value[field];if(typeof v!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(v))return null;const d=new Date(v+'T00:00:00Z');if(!Number.isFinite(+d)||d.toISOString().slice(0,10)!==v)return null;result[field]=v;}
  if(result.data_inicio>result.data_fim)return null;
  const units=Array.isArray(value.unidade)?value.unidade:String(value.unidade||'').split(',').filter(Boolean);
  if(units.some(u=>!allowed.includes(u)))return null;
  if(units.length)result.unidade=[...new Set(units)];return result;
 }
 function href(file,value){const url=new URL(file,location.href),context=normalize(value);if(context){url.searchParams.set('contexto','fretes');url.searchParams.set('data_inicio',context.data_inicio);url.searchParams.set('data_fim',context.data_fim);for(const u of context.unidade||[])url.searchParams.append('unidade',u);}return url.href;}
 function consume(){const url=new URL(location.href);if(url.searchParams.get('contexto')!=='fretes')return null;const value=normalize({data_inicio:url.searchParams.get('data_inicio'),data_fim:url.searchParams.get('data_fim'),unidade:url.searchParams.getAll('unidade')});if(!value)return null;['contexto','data_inicio','data_fim','unidade'].forEach(k=>url.searchParams.delete(k));history.replaceState(history.state,'',url);return value;}
 const subscribers=new Set();let channel;try{channel=new BroadcastChannel(eventKey);channel.onmessage=e=>receive(e.data);}catch(_){}
 function receive(value){if(value?.tipo!=='frete-salvo')return;const context=normalize(value.contexto);if(context)for(const callback of subscribers)callback(context);}
 function notify(value){const context=normalize(value);if(!context)return;const event={tipo:'frete-salvo',contexto:context,instante:Date.now(),nonce:Math.random().toString(36).slice(2)};try{channel?.postMessage(event);}catch(_){}try{localStorage.setItem(eventKey,JSON.stringify(event));}catch(_){}receive(event);}
 window.addEventListener('storage',e=>{if(e.key===eventKey){try{receive(JSON.parse(e.newValue));}catch(_){}}});
 function targetPage(){return ['faturamento','comparativo-fob'].includes(document.body.dataset.page)?'frete-pendente.html':document.body.dataset.page==='frete-pendente'?'index.html':null;}
 function updateLink(link){const file=targetPage();if(!file||!link)return;const url=new URL(link.href,location.href);if(url.origin===location.origin&&url.pathname===new URL(file,location.href).pathname)link.href=href(file,api.applied);}
 const api={normalize,href,consume,notify,applied:null,setApplied(value){api.applied=normalize(value);document.querySelectorAll('a[href]').forEach(updateLink);},subscribe(callback){subscribers.add(callback);return()=>subscribers.delete(callback);}};
 for(const type of ['click','auxclick'])document.addEventListener(type,e=>updateLink(e.target.closest('a[href]')),true);
 window.FreightContext=api;
})();
