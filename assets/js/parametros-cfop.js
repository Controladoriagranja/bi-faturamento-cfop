/* Parâmetros operacionais: sem valores financeiros embarcados no frontend. */
(() => {
  'use strict';
  const base = '/api/comercial/parametros-cfop';
  const $ = id => document.getElementById(id);
  const storage = 'cfop-parametros-filtros-v2';
  let catalog = [], section = '', spec, rows = [], page = 1, total = 0, editable = false, editing = null, cutoff = '2026-12-20', generation = 0, saving = false;
  const today = () => {const d = new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;};
  const defaultDay = () => [today(), cutoff].sort().at(-1);
  const el = (tag, text, cls) => {const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
  function status(message, error=false) {$('param-status').textContent=message;$('param-status').classList.toggle('error',error);}
  function remember() {try{sessionStorage.setItem(storage,JSON.stringify({section,topic:spec?.slug,search:$('param-search').value}));}catch(_) {}}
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
    $('param-title').replaceChildren(document.createTextNode(spec.title),el('span','Consulta e edição dos registros oficiais'));
    const integrated=['produto_familia','comissao_vendedor','folha_vendedor','folha_gestor','calendario_folha','comissao_cd','contrato','pallet_valor','pallet_cliente','logistica_reversa','descarga'];
    const usage=spec.slug==='comissao_vendedor'?'Vendedor pai controla o agrupamento do Faturamento por Vendedor Pai. Canal e comissão também alimentam o novo Comparativo PM FOB conforme as fórmulas da folha.':integrated.includes(spec.slug)?'Este cadastro alimenta o Comparativo PM FOB com parâmetros atuais. Salvar pode alterar também os períodos anteriores consultados.':'Este cadastro ainda não está integrado aos cálculos dos relatórios atuais.';
    const financial=['cpv_produto','despesa_fechamento'].includes(spec.slug), mixInputs=['rendimento','formulacao','mix_cenario'].includes(spec.slug);
    const explanation=financial?'Este cadastro alimenta o resultado projetado desde dezembro/2026. A compet?ncia registra a origem dos valores. O hist?rico at? novembro permanece preservado.':mixInputs?'Este cadastro alimenta as entradas do Comparativo Mix desde dezembro/2026. Somas e percentuais derivados s?o calculados pelo motor.':usage;
    $('param-note').textContent=[explanation,...spec.calculated].join(' ');
    $('param-new').disabled=!editable;
  }
  function render() {
    const header=el('tr');
    for(const f of spec.fields)header.append(el('th',f.label));
    ['Versão','Atualizado em','Ações'].forEach(t=>header.append(el('th',t)));
    $('param-table').tHead.replaceChildren(header);
    const body=$('param-table').tBodies[0];body.replaceChildren();
    if(!rows.length){const tr=el('tr'),td=el('td','Nenhum cadastro vigente nesta data. Consulte a data de início desejada ou inclua um cadastro.');td.colSpan=spec.fields.length+3;tr.append(td);body.append(tr);}
    for(const row of rows){
      const tr=el('tr');for(const f of spec.fields)tr.append(el('td',display(row[f.name],f)));
      tr.append(el('td',row.versao),el('td',row.criado_em?new Date(row.criado_em).toLocaleString('pt-BR'):'—'));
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
      const data=await apiGet(`${base}/${slug}`,{busca:$('param-search').value.trim(),pagina:page,tamanho:30});
      if(ticket!==generation)return;
      rows=data.dados;total=data.total;render();status(editable?'Consulta atualizada. Edições atualizam o cadastro oficial e geram histórico.':'Consulta atualizada. Sua conta tem acesso somente à leitura.');
    }catch(error){if(ticket!==generation)return;status(error.message,true);$('param-table').tBodies[0].replaceChildren();const tr=el('tr'),td=el('td','Não foi possível consultar. Confira a sessão, as permissões e a instalação do módulo da API.');td.colSpan=spec.fields.length+3;tr.append(td);$('param-table').tBodies[0].append(tr);}
  }
  function openEditor(row=null) {
    if(!editable)return;editing=row;$('param-form').reset();$('param-save-status').textContent='';
    $('param-editor-title').textContent=`${row?'Editar':'Novo cadastro'} · ${spec.title}`;
    $('param-fields').replaceChildren(...spec.fields.map(f=>{
      const label=el('label',f.label,'field');let input;
      const choices=f.name==='adicional_modo'?[['DIGITADO','Adicional informado'],['UM_DOZE','1/12 da comissão']]:f.name==='percentual_origem'?[['FOLHA','Percentual deste cadastro de folha'],['COMISSAO_VENDEDOR','Despesas → Comissão por vendedor']]:['dsr_comissao','dsr_premio','base_encargos'].includes(f.name)?[['0','Não'],['1','Sim']]:spec.slug==='folha_gestor'&&f.name==='nivel'?[['1','Superior 1'],['2','Superior 2'],['3','Superior 3']]:null;
      if(choices){input=el('select');const empty=el('option','Selecione');empty.value='';input.append(empty);for(const [value,label] of choices){const option=el('option',label);option.value=value;input.append(option);}}
      else if(f.kind==='target'){input=el('select');['cliente','rede'].forEach(v=>{const o=el('option',v);o.value=v;input.append(o);});}
      else if(f.kind==='longtext'){input=el('textarea');input.rows=3;input.maxLength=2000;}
      else {input=el('input');input.type=f.kind==='month'?'month':'text';input.maxLength=200;if(['number','money','percent','integer'].includes(f.kind)){input.inputMode=f.kind==='integer'?'numeric':'decimal';input.placeholder=f.kind==='percent'?'Ex.: 3 para 3%':'Ex.: 0,50';}}
      input.name=f.name;input.required=f.required;input.value=row?.[f.name]??'';input.disabled=!!row&&f.key;label.append(input);
      if(choices&&f.kind==='integer'&&row?.[f.name]!==null&&row?.[f.name]!==undefined)input.value=String(Number(row[f.name]));
      if(choices)input.required=true;
      if(spec.slug==='calendario_folha'&&['dias_uteis','domingos_feriados'].includes(f.name)){input.readOnly=true;input.required=false;input.placeholder='Calculado ao salvar a competência';}
      if(f.key)label.append(el('small','Identificador: preserve os zeros à esquerda.'));
      return label;
    }));
    $('param-edit-note').textContent='Ao salvar, o novo valor passa a ser o registro oficial atual. O valor anterior fica no histórico. Campos opcionais vazios significam não informado; zero é um valor confirmado.';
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
    const payload={dados:data,motivo:$('param-reason').value.trim()};if(editing)payload.versao_esperada=editing.versao;
    saving=true;$('param-save').disabled=true;$('param-save-status').textContent='Salvando com histórico…';
    try{await write(`${base}/${spec.slug}${editing?'/'+editing.id:''}`,editing?'PUT':'POST',payload);window.ParameterUpdates?.publish(spec.slug);$('param-editor').close();await load();status('Cadastro salvo com histórico. O valor exibido agora é o registro oficial.');}
    catch(error){$('param-save-status').textContent=error.message;}
    finally{saving=false;$('param-save').disabled=false;}
  });
  async function openHistory(row) {
    const selected=spec;$('param-history-body').textContent='Carregando histórico…';$('param-history').showModal();
    try{const data=await apiGet(`${base}/${selected.slug}/${row.id}/historico`);const body=$('param-history-body');body.replaceChildren();
      for(const v of data.versoes){const article=el('article');article.append(el('strong',`Registro atual · Versão ${v.versao}`));const dl=el('dl');for(const f of selected.fields)dl.append(el('dt',f.label),el('dd',display(v[f.name],f)));article.append(dl,el('p',`Usuário CENTRAL ${v.criado_por} · ${v.motivo}`));body.append(article);}
      const details=el('details');details.append(el('summary',`${data.eventos.length} evento(s) de auditoria`));for(const e of data.eventos){const a=el('article');a.append(el('p',`${e.ocorrido_em} · Usuário ${e.usuario_id} · ${e.motivo}`));const dl=el('dl');for(const f of selected.fields)dl.append(el('dt',f.label),el('dd',`${display(e.antes?.[f.name],f)} → ${display(e.depois?.[f.name],f)}`));a.append(dl);details.append(a);}body.append(details);
    }catch(error){$('param-history-body').textContent=error.message;}
  }
  document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>{if(!saving)$(b.dataset.close).close();});
  $('param-editor').addEventListener('cancel',e=>{if(saving)e.preventDefault();});
  $('param-filters').onsubmit=e=>{e.preventDefault();load();};$('param-topic').onchange=()=>{selectSpec();load();};$('param-new').onclick=()=>openEditor();
  $('param-prev').onclick=()=>{if(page>1){page--;load(false);}};$('param-next').onclick=()=>{if(page*30<total){page++;load(false);}};
  $('param-clear').onclick=()=>{if(!catalog.length)return;$('param-search').value='';chooseSection(catalog[0].section);load();};
  function restoreFilters(){let saved={};try{saved=JSON.parse(sessionStorage.getItem(storage)||'{}')||{};}catch(_){}
    const incoming=catalog.find(c=>c.slug===new URL(location.href).searchParams.get('cadastro'));
    if(incoming)saved={section:incoming.section,topic:incoming.slug,search:''};
    $('param-search').value=typeof saved.search==='string'?saved.search:'';chooseSection(catalog.some(c=>c.section===saved.section)?saved.section:catalog[0].section,saved.topic);render();}
  async function init(){
    // Metadados locais permitem revisar a estrutura; nunca simulam dados salvos.
    catalog=window.CFOP_PARAM_CATALOG||[];if(catalog.length)restoreFilters();
    try{const data=await apiGet(`${base}/catalogo`);catalog=data.cadastros;editable=data.pode_editar===true;restoreFilters();await load();}
    catch(error){status(error.message+' Estrutura disponível para revisão; consulta e gravação dependem do módulo e das permissões na API/CENTRAL.',true);$('param-new').disabled=true;}
  }
  init();
})();
