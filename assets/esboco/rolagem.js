/* Barra horizontal acessivel enquanto qualquer parte da tabela estiver visivel. */
(()=>{'use strict';const table=document.querySelector('.table-wrap');if(!table)return;
const bar=document.createElement('div');bar.className='floating-scroll';bar.hidden=true;bar.tabIndex=0;bar.setAttribute('role','region');bar.setAttribute('aria-label','Rolar horizontalmente as colunas da tabela');
const space=document.createElement('div');bar.append(space);document.body.append(bar);
let scheduled=false;
function update(){scheduled=false;const rect=table.getBoundingClientRect();const left=Math.max(0,rect.left),right=Math.min(document.documentElement.clientWidth,rect.right);bar.hidden=!(table.scrollWidth>table.clientWidth+1&&rect.top<window.innerHeight&&rect.bottom>0&&right>left);bar.style.left=left+'px';bar.style.width=(right-left)+'px';space.style.width=(table.scrollWidth+bar.clientWidth-table.clientWidth)+'px';bar.scrollLeft=table.scrollLeft;}
function schedule(){if(!scheduled){scheduled=true;requestAnimationFrame(update)}}
bar.addEventListener('scroll',()=>{if(Math.abs(table.scrollLeft-bar.scrollLeft)>1)table.scrollLeft=bar.scrollLeft},{passive:true});table.addEventListener('scroll',()=>{if(Math.abs(bar.scrollLeft-table.scrollLeft)>1)bar.scrollLeft=table.scrollLeft},{passive:true});
window.addEventListener('scroll',schedule,{passive:true});window.addEventListener('resize',schedule,{passive:true});new ResizeObserver(schedule).observe(table);new MutationObserver(schedule).observe(table,{childList:true,subtree:true});document.getElementById('conteudo')&&new MutationObserver(schedule).observe(document.getElementById('conteudo'),{attributes:true});document.getElementById('detalhe')&&new MutationObserver(schedule).observe(document.getElementById('detalhe'),{attributes:true});schedule();
})();
