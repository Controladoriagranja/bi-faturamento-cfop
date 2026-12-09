/* Parâmetros operacionais: sem valores financeiros embarcados no frontend. */
(() => {
  'use strict';
  const base = '/api/comercial/parametros-cfop';
  const $ = id => document.getElementById(id);
  const storage = 'cfop-parametros-filtros-v1';
  let catalog = [], section = '', spec, rows = [], page = 1, total = 0, editable = false, editing = null, cutoff = '2026-12-20', generation = 0, saving = false;
  const today = () => {const d = new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;};
  const defaultDay = () => [today(), cutoff].sort().at(-1);
  const el = (tag, text, cls) => {const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
  function status(message, error=false) {$('param-status').textContent=message;$('param-status').classList.toggle('error',error);}
  function remember() {try{sessionStorage.setItem(storage,JSON.stringify({section,topic:spec?.slug,day:$('param-day').value,search:$('param-search').value}));}catch(_) {}}
  function display(value, field) {
    if(value===null||value===undefined)return 'Não informado';
    if(['number','money','percent','integer'].includes(field?.kind)) {
      const n=Number(value);if(!Number.isFinite(n))return String(value);
      return new Intl.NumberFormat('pt-BR',{minimumFractionDigits:field.kind==='money'?2:0,maximumFractionDigits:field.kind==='integer'?0:field.kind==='money'?2:10}).format(n)+(field.kind==='percent'?'%':'');
    }return String(value);
  }
  function dateText(v) {return v?v.split('-').reverse().join('/'):'Sem data final';}
  function chooseSection(name, topic) {
    section=name;
    $('param-sections').replaceChildren(...[...new Set(catalog.map(c=>c.section))].map(name=>{const b=el('button',name);b.type='button';b.setAttribute('aria-current',String(name===section));b.onclick=()=>{chooseSection(name);load();};return b;}));
    const list=catalog.filter(c=>c.section===section);
    $('param-topic').replaceChildren(...list.map(c=>{const o=el('option',c.title);o.value=c.slug;return o;}));
    if(list.some(c=>c.slug===topic))$('param-topic').value=topic;
    selectSpec();
  }
  function selectSpec() {
    spec=catalog.find(c=>c.slug===$('param-topic').value);
    $('param-title').replaceChildren(document.createTextNode(spec.title),el('span','Consulta, inclusão e edição com vigência'));
    $('param-note').textContent=['Os novos cadastros ainda não alteram os cálculos dos relatórios atuais.',...spec.calculated].join(' ');
    $('param-new').disabled=!editable;
  }
  function render() {
    const header=el('tr');
    for(const f of spec.fields)header.append(el('th',f.label));
    ['Início da vigência','Fim (exclusivo)','Versão','Ações'].forEach(t=>header.append(el('th',t)));
    $('param-table').tHead.replaceChildren(header);
    const body=$('param-table').tBodies[0];body.replaceChildren();
    if(!rows.length){const tr=el('tr'),td=el('td','Nenhum cadastro vigente nesta data. Consulte a data de início desejada ou inclua um cadastro.');td.colSpan=spec.fields.length+4;tr.append(td);body.append(tr);}
    for(const row of rows){
      const tr=el('tr');for(const f of spec.fields)tr.append(el('td',display(row[f.name],f)));
      tr.append(el('td',dateText(row.vigencia_inicio)),el('td',dateText(row.vigencia_fim)),el('td',row.versao));
      const td=el('td'),actions=el('div',undefined,'param-actions');
      const edit=el('button','Editar');edit.type='button';edit.disabled=!editable||!!row.vigencia_fim;edit.onclick=()=>openEditor(row);
      const history=el('button','Histórico');history.type='button';history.onclick=()=>openHistory(row);
      actions.append(edit,history);td.append(actions);tr.append(td);body.append(tr);
    }
    $('param-count').textContent=`${total} cadastro(s) · Página ${page} de ${Math.max(1,Math.ceil(total/30))}`;
    $('param-prev').disabled=page<=1;$('param-next').disabled=page*30>=total;
  }
  async function load(reset=true) {
    if(!spec)return;if(reset)page=1;
    const ticket=++generation,slug=spec.slug;remember();status('Consultando cadastros…');
    rows=[];total=0;render();$('param-prev').disabled=true;$('param-next').disabled=true;
    try {
      const data=await apiGet(`${base}/${slug}`,{data:$('param-day').value,busca:$('param-search').value.trim(),pagina:page,tamanho:30});
      if(ticket!==generation)return;
      rows=data.dados;total=data.total;render();status(editable?'Consulta atualizada. Edições exigem motivo e data de vigência.':'Consulta atualizada. Sua conta tem acesso somente à leitura.');
    }catch(error){if(ticket!==generation)return;status(error.message,true);$('param-table').tBodies[0].replaceChildren();const tr=el('tr'),td=el('td','Não foi possível consultar. Confira a sessão, as permissões e a instalação do módulo da API.');td.colSpan=spec.fields.length+4;tr.append(td);$('param-table').tBodies[0].append(tr);}
  }
  function openEditor(row=null) {
    if(!editable)return;editing=row;$('param-form').reset();$('param-save-status').textContent='';
    $('param-editor-title').textContent=`${row?'Editar':'Novo cadastro'} · ${spec.title}`;
    $('param-fields').replaceChildren(...spec.fields.map(f=>{
      const label=el('label',f.label,'field');let input;
      if(f.kind==='target'){input=el('select');['cliente','rede'].forEach(v=>{const o=el('option',v);o.value=v;input.append(o);});}
      else if(f.kind==='longtext'){input=el('textarea');input.rows=3;input.maxLength=2000;}
      else {input=el('input');input.type=f.kind==='month'?'month':'text';input.maxLength=200;if(['number','money','percent','integer'].includes(f.kind)){input.inputMode=f.kind==='integer'?'numeric':'decimal';input.placeholder=f.kind==='percent'?'Ex.: 3 para 3%':'Ex.: 0,50';}}
      input.name=f.name;input.required=f.required;input.value=row?.[f.name]??'';input.disabled=!!row&&f.key;label.append(input);
      if(f.key)label.append(el('small','Identificador: preserve os zeros à esquerda.'));
      return label;
    }));
    const min=defaultDay();$('param-start').min=row&&row.vigencia_inicio>=min?row.vigencia_inicio:min;$('param-start').value=$('param-start').min;
    $('param-edit-note').textContent=row?'A chave não muda. Use uma nova data para preservar o valor anterior. Uma vigência futura ainda não iniciada pode ser corrigida na mesma data, com auditoria.':'Campos vazios opcionais significam não informado. Zero é um valor confirmado. A data final é definida ao criar a próxima vigência.';
    $('param-editor').showModal();
  }
  async function write(path, method, body) {
    const token=getPortalToken();if(!token)throw new Error('Sessão do Portal ausente. Entre pelo Portal novamente.');
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),30000);
    try {
      const response=await fetch(APP_CONFIG.API_URL.replace(/\/+$/,'')+path,{method,headers:{Authorization:`Bearer ${token}`,'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify(body),signal:controller.signal,cache:'no-store'});
      let data;try{data=await response.json();}catch(_){throw new Error(`Resposta inválida da API (HTTP ${response.status}).`);}
      if(!response.ok){const detail=Array.isArray(data.detail)?data.detail.map(d=>d.msg).join('; '):data.detail;throw new Error(detail||`Falha ao salvar (HTTP ${response.status}).`);}return data;
    }catch(error){if(error.name==='AbortError')throw new Error('Tempo de resposta excedido. Consulte o cadastro antes de tentar salvar novamente.');throw error;}finally{clearTimeout(timer);}
  }
  $('param-form').addEventListener('submit',async event=>{
    event.preventDefault();if(saving||!editable)return;
    const data={};for(const f of spec.fields){let v=$('param-form').elements.namedItem(f.name).value.trim();if(['number','money','percent','integer'].includes(f.kind)&&v){if(v.includes(',')&&v.includes('.')){$('param-save-status').textContent='Não use separador de milhar. Exemplo: 1234,56.';return;}v=v.replace(',','.');}data[f.name]=v||null;}
    const payload={dados:data,vigencia_inicio:$('param-start').value,motivo:$('param-reason').value.trim()};if(editing)payload.versao_esperada=editing.versao;
    saving=true;$('param-save').disabled=true;$('param-save-status').textContent='Salvando com histórico…';
    try{await write(`${base}/${spec.slug}${editing?'/'+editing.id:''}`,editing?'PUT':'POST',payload);$('param-editor').close();$('param-day').value=payload.vigencia_inicio;await load();status('Cadastro salvo com histórico. Consulta posicionada na nova vigência.');}
    catch(error){$('param-save-status').textContent=error.message;}
    finally{saving=false;$('param-save').disabled=false;}
  });
  async function openHistory(row) {
    const selected=spec;$('param-history-body').textContent='Carregando histórico…';$('param-history').showModal();
    try{const data=await apiGet(`${base}/${selected.slug}/${row.id}/historico`);const body=$('param-history-body');body.replaceChildren();
      for(const v of data.versoes){const article=el('article');article.append(el('strong',`Versão ${v.versao} · ${dateText(v.vigencia_inicio)} até ${dateText(v.vigencia_fim)}`));const dl=el('dl');for(const f of selected.fields)dl.append(el('dt',f.label),el('dd',display(v[f.name],f)));article.append(dl,el('p',`Usuário CENTRAL ${v.criado_por} · ${v.motivo}`));body.append(article);}
      const details=el('details');details.append(el('summary',`${data.eventos.length} evento(s) de auditoria`));for(const e of data.eventos){const a=el('article');a.append(el('p',`${e.ocorrido_em} · Usuário ${e.usuario_id} · ${e.motivo}`));const dl=el('dl');for(const f of selected.fields)dl.append(el('dt',f.label),el('dd',`${display(e.antes?.[f.name],f)} → ${display(e.depois?.[f.name],f)}`));a.append(dl);details.append(a);}body.append(details);
    }catch(error){$('param-history-body').textContent=error.message;}
  }
  document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>{if(!saving)$(b.dataset.close).close();});
  $('param-editor').addEventListener('cancel',e=>{if(saving)e.preventDefault();});
  $('param-filters').onsubmit=e=>{e.preventDefault();load();};$('param-topic').onchange=()=>{selectSpec();load();};$('param-new').onclick=()=>openEditor();
  $('param-prev').onclick=()=>{if(page>1){page--;load(false);}};$('param-next').onclick=()=>{if(page*30<total){page++;load(false);}};
  $('param-clear').onclick=()=>{if(!catalog.length)return;$('param-day').value=defaultDay();$('param-search').value='';chooseSection(catalog[0].section);load();};
  function restoreFilters(){let saved={};try{saved=JSON.parse(sessionStorage.getItem(storage)||'{}')||{};}catch(_){}$('param-day').value=/^\d{4}-\d{2}-\d{2}$/.test(saved.day)?saved.day:defaultDay();$('param-search').value=typeof saved.search==='string'?saved.search:'';chooseSection(catalog.some(c=>c.section===saved.section)?saved.section:catalog[0].section,saved.topic);render();}
  async function init(){
    // Metadados locais permitem revisar a estrutura; nunca simulam dados salvos.
    catalog=window.CFOP_PARAM_CATALOG||[];if(catalog.length)restoreFilters();
    try{const data=await apiGet(`${base}/catalogo`);catalog=data.cadastros;editable=data.pode_editar===true;cutoff=data.inicio_proposto;restoreFilters();$('param-cutoff').textContent='Início configurado: '+dateText(cutoff);await load();}
    catch(error){status(error.message+' Estrutura disponível para revisão; consulta e gravação dependem do módulo e das permissões na API/CENTRAL.',true);$('param-new').disabled=true;}
  }
  init();
})();
