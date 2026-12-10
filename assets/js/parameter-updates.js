/* Eventos de invalidacao: nenhum valor financeiro ou credencial e transmitido. */
(() => {
 const name='cfop-parametros-atualizados-v1',listeners=new Set(),seen=new Set();let channel;
 function receive(event){if(event?.tipo!=='parametro-salvo'||typeof event.cadastro!=='string'||!/^[a-z_]{1,60}$/.test(event.cadastro)||typeof event.nonce!=='string'||seen.has(event.nonce))return;seen.add(event.nonce);if(seen.size>100)seen.delete(seen.values().next().value);for(const callback of listeners)callback(event.cadastro);}
 try{channel=new BroadcastChannel(name);channel.onmessage=e=>receive(e.data);}catch(_){}
 window.addEventListener('storage',e=>{if(e.key===name){try{receive(JSON.parse(e.newValue));}catch(_){}}});
 window.ParameterUpdates={subscribe(callback){listeners.add(callback);return()=>listeners.delete(callback);},publish(cadastro){const event={tipo:'parametro-salvo',cadastro,nonce:Date.now()+':'+Math.random().toString(36).slice(2)};try{channel?.postMessage(event);}catch(_){}try{localStorage.setItem(name,JSON.stringify(event));}catch(_){}receive(event);}};
})();
