/* Orientações de cadastro retornadas pela API, sem editar dados ou filtros. */
window.ReportParameterNotice = (() => {
  function show(payload, anchorId) {
    const anchor=document.getElementById(anchorId);
    if(!anchor)return;
    const id=anchorId+'-parameter-notice';
    let notice=document.getElementById(id);
    const rows=payload?.avisos_parametros||[];
    if(!rows.length){if(notice)notice.hidden=true;return;}
    if(!notice){notice=document.createElement('div');notice.id=id;notice.className='freight-pending-notice';notice.setAttribute('role','status');anchor.after(notice);}
    notice.hidden=false;notice.replaceChildren();
    const title=document.createElement('strong');title.textContent='Cadastro de vendedores a conferir';notice.append(title);
    for(const row of rows){const text=document.createElement('p');text.style.margin='6px 0 0';text.textContent=`Vendedor ${row.vendedor} · ${row.itens} item(ns). ${row.motivo} Onde corrigir: ${row.onde}. Informar: ${(row.campos||[]).join(', ')}. ${row.como_resolver}`;notice.append(text);}
  }
  return {show};
})();
