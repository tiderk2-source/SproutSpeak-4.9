'use strict';
new QWebChannel(qt.webChannelTransport,channel=>{
 const bridge=channel.objects.catalog,state=JSON.parse(bridge.state),el=id=>document.getElementById(id);let page=0;
 document.body.classList.toggle('child',state.child);document.body.classList.toggle('reduced',state.reduced);
 el('title').textContent=state.child?'Сөздер сандығы':'Бір сөзден бастайық.';
 el('subtitle').textContent=state.child?'Суретті таңда да, айтып көр!':'Өмірде қолданатын сөздер.';
 [...new Set(state.items.map(x=>x.letter))].sort((a,b)=>a.localeCompare(b,'kk')).forEach(letter=>{const o=document.createElement('option');o.value=letter;o.textContent=letter;el('letter').append(o)});
 el('letter').value=state.letter;el('kind').value=state.child?'':'word';
 const symbols={'аға':'👨','ай':'🌙','айдаһар':'🐉','актёр':'🎭','алма':'🍎','ана':'🌷','аң':'🦌','әке':'👨','әже':'👵','әуе':'✈️','балық':'🐟','бала':'🧒','дала':'🌾','нан':'🍞','өзен':'🏞️','күн':'☀️','жұлдыз':'⭐'};
 for(const sound of ['Ә','Ғ','Қ','Ң','Ө','Ұ','Ү','Һ','І']){
  if(!state.items.some(x=>x.letter===sound))continue;
  const b=document.createElement('button');b.textContent=sound;b.dataset.sound=sound;b.setAttribute('aria-label',sound+' дыбысын таңдау');b.addEventListener('click',()=>{el('letter').value=el('letter').value===sound?'':sound;page=0;render()});el('sounds').append(b);
 }
 document.querySelectorAll('[data-kind]').forEach(b=>b.addEventListener('click',()=>{el('kind').value=b.dataset.kind;page=0;render()}));
 const size=6;
 function render(){
  const filters=Number(Boolean(el('letter').value))+Number(Boolean(el('level').value))+Number(el('sort').value!=='asc');
  el('filter-count').hidden=filters===0;el('filter-count').textContent=filters;
  el('reset').hidden=!el('search').value&&!filters;
  document.querySelectorAll('[data-kind]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.kind===el('kind').value));
  document.querySelectorAll('[data-sound]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.sound===el('letter').value));
  const query=el('search').value.trim().toLocaleLowerCase('kk');const found=state.items.filter(x=>(x.word+' '+x.title).toLocaleLowerCase('kk').includes(query)&&(!el('letter').value||x.letter===el('letter').value)&&(!el('level').value||x.level===el('level').value)&&(!el('kind').value||(x.kind||'word')===el('kind').value));
  const level={"Жеңіл":0,"Орташа":1,"Қиын":2};found.sort((a,b)=>el('sort').value==='new'?b.id-a.id:el('sort').value==='level'?(level[a.level]??3)-(level[b.level]??3):a.word.localeCompare(b.word,'kk')*(el('sort').value==='desc'?-1:1));
  const pages=Math.max(1,Math.ceil(found.length/size));page=Math.max(0,Math.min(page,pages-1));el('count').textContent=found.length+' жаттығу';el('page').textContent=(page+1)+' / '+pages;el('previous').disabled=page===0;el('next').disabled=page===pages-1;el('empty').hidden=found.length>0;
  el('cards').replaceChildren(...found.slice(page*size,page*size+size).map(x=>{
   const b=document.createElement('button');b.className='word-card';b.dataset.id=x.id;b.setAttribute('aria-label',x.word+' — жаттығуды ашу');
   const art=document.createElement('div');art.className='picture';art.setAttribute('aria-hidden','true');art.textContent=x.emoji||symbols[x.word.toLocaleLowerCase('kk')]||((x.kind||'word')==='phrase'?'💬':'✦');
   const badge=document.createElement('span');badge.className='letter';badge.textContent=x.letter;art.append(badge);
   const info=document.createElement('div');info.className='word-info';const copy=document.createElement('div');
   const word=document.createElement('span');word.className='word';word.textContent=x.word;
   const meta=document.createElement('span');meta.className='meta';meta.textContent=x.level;copy.append(word,meta);
   const arrow=document.createElement('span');arrow.className='arrow';arrow.textContent='↗';info.append(copy,arrow);b.append(art,info);b.addEventListener('click',()=>bridge.launch(x.id));return b;
  }));window.sproutReady=true;
 }
 for(const id of ['search','letter','level','kind','sort'])el(id).addEventListener('input',()=>{page=0;render()});
 el('reset').addEventListener('click',()=>{['search','letter','level','kind'].forEach(id=>el(id).value='');el('sort').value='asc';page=0;render()});
 el('close-filters').addEventListener('click',()=>{el('advanced').open=false;el('advanced').querySelector('summary').focus()});
 document.addEventListener('keydown',event=>{if(event.key==='Escape'&&el('advanced').open){el('advanced').open=false;el('advanced').querySelector('summary').focus()}});
 el('previous').addEventListener('click',()=>{page--;render()});el('next').addEventListener('click',()=>{page++;render()});render();
});
