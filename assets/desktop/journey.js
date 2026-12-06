'use strict';
(() => {
  const el = id => document.getElementById(id);
  let bridge, state, initialized = false;
  const drawings=[
    'M5 10h13v8a5 5 0 0 1-5 5H10a5 5 0 0 1-5-5zm13 1h3a4 4 0 0 1 0 8h-3M8 3v3m5-3v3M3 26h21',
    'M4 12h20v14H4zM3 12l3-8h16l3 8M10 26v-9h8v9M3 12q3 4 6 0q3 4 6 0q3 4 6 0q3 4 6 0',
    'M14 2v26M4 5h17l5 4-5 4H4zM24 17H7l-5 4 5 4h17z',
    'M3 4h20v14H11l-6 5v-5H3zM8 10h10M8 14h6M24 11h3v14h-5l-4 3v-6',
    'M3 9h24v17H3zM10 9V4h10v5M3 15q12 7 24 0M13 15h4v5h-4z',
    'M9 2h12v26H9zM12 5h6M13 24h4',
    'M7 3h16v20H7zM7 9h16M7 15h16M11 19h1m6 0h1M10 23l-4 5m14-5 4 5',
    'M3 14L15 3l12 11M6 12v15h18V12M12 27v-9h6v9',
    'M15 28V14M15 20l-6-5M15 17l6-5M7 19C0 17 3 7 9 8C8 0 23 0 22 9C31 10 29 21 21 20',
    'M15 7Q9 2 3 5v21q6-3 12 1q6-4 12-1V5q-6-3-12 2v20M7 10l4 1m8 0 4-1M7 15l4 1m8 0 4-1'
  ];
  function icon(index){
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 30 30');svg.setAttribute('aria-hidden','true');
    const path=document.createElementNS(svg.namespaceURI,'path');path.setAttribute('d',drawings[index%drawings.length]);svg.append(path);return svg;
  }
  const positions = [[8.5,68.3],[26.5,28.3],[44.5,70],[62.5,31.7],[80.5,70],[92.5,27.5]];
  const button = (item, child) => {
    const b=document.createElement('button');b.type='button';b.dataset.index=item.index;
    b.className=child?'stop':'episode';b.setAttribute('aria-label',item.name+' · '+item.title);
    if(child){b.style.setProperty('--x',positions[item.index][0]+'%');b.style.setProperty('--y',positions[item.index][1]+'%');
      const stone=document.createElement('span');stone.className='stone';stone.textContent=item.done>=item.total?'✓':item.index+1;
      const name=document.createElement('span');name.className='stop-name';name.textContent=item.name;b.append(stone,name);
      const gift=document.createElement('img');gift.className='world-gift';gift.alt='';gift.hidden=true;gift.draggable=false;b.append(gift);
    } else {const count=document.createElement('b');count.textContent=String(item.index+1).padStart(2,'0');const name=document.createElement('span');name.textContent=item.name;const art=document.createElement('span');art.className='episode-art';art.append(icon(item.index));b.append(art,count,name);}
    b.addEventListener('click',()=>bridge.choose(item.index));
    b.addEventListener('keydown',event=>{if(['ArrowLeft','ArrowRight'].includes(event.key)){event.preventDefault();const n=(item.index+(event.key==='ArrowRight'?1:-1)+state.items.length)%state.items.length;bridge.choose(n);document.querySelector('[data-index="'+n+'"]').focus();}});
    return b;
  };
  function render(){
    state=JSON.parse(bridge.state);const item=state.items[state.current];const world=el('world');world.dataset.scene=item.id;
    world.classList.toggle('adult',!state.child);world.classList.toggle('reduced',state.reduced);world.classList.toggle('suspended',state.suspended);
    if(!initialized){const holder=el(state.child?'stops':'episodes');state.items.forEach(i=>holder.append(button(i,state.child)));initialized=true;}
    document.querySelectorAll('[data-index]').forEach(b=>{const i=state.items[Number(b.dataset.index)];b.setAttribute('aria-pressed',String(i.index===state.current));b.classList.toggle('complete',i.done>=i.total);
      if(state.child){const reward=(state.rewards||[]).find(r=>r.key===i.id);const gift=b.querySelector('.world-gift');
        const earned=Boolean(reward&&reward.unlocked);gift.hidden=!earned;
        if(earned){gift.src='../scenes/rewards/'+reward.asset+'.svg';gift.alt=reward.title;}
        b.setAttribute('aria-label',i.name+' · '+i.title+(earned?' · Ашылды: '+reward.title:''));
        b.querySelector('.stone').textContent=i.done>=i.total?'✓':i.index+1;
      }
    });
    el('eyebrow').textContent=state.child?'БІРГЕ СӨЙЛЕЙІК':'ҚАЗАҚША ӨМІРДЕН БІР СӘТ';
    el('chapter').textContent=(state.child?'МЕКЕН ':'ОҚИҒА ')+String(state.current+1).padStart(2,'0')+' / '+state.items.length+(item.branching?' · 2 жауап жолы':'');
    el('mission-title').textContent=item.title;el('goal').textContent=item.goal;
    el('sample-phrase').textContent=item.sample||'';
    if(!state.child){const seed=document.querySelector('.seed');seed.replaceChildren(icon(state.current));}
    el('words').replaceChildren(...item.words.map(w=>{const span=document.createElement('span');span.textContent=w;return span;}));
    el('steps').replaceChildren(...Array.from({length:item.total},(_,i)=>{const bar=document.createElement('i');if(i<item.done)bar.className='done';return bar;}));
    el('progress-text').textContent=(state.preview?item.total:item.done+' / '+item.total)+(state.child?' сөз':' реплика');
    el('launch-text').textContent=state.preview?'Танысып көрейік':state.child?(item.done>=item.total?'Тағы ойнайық!':'Ойнайық!'):(item.done>=item.total?'Қайта жаттығу':item.done?'Жалғастыру':'Оқиғаны бастау');
    el('footnote').textContent=state.preview?'Жаттығу аккаунтпен кірген соң ашылады.':state.child?'Тыңда. Айт. Бірге алға жүрейік.':'';
    const gifts=(state.rewards||[]).filter(r=>r.unlocked);
    el('world-note').textContent=state.child?(state.preview?'Алты мекен — бір саяхат':gifts.length?'Әлемім · '+gifts.length+' / 6 жаңалық':'Тарауды аяқта — әлемің өзгерсін!'):'Күнделікті өмірдегі 10 оқиға';
    el('launch').disabled=false;world.classList.remove('loading');window.sproutReady=true;
    if(!state.child&&!state.reduced){const m=document.querySelector('.mission');m.getAnimations().forEach(a=>a.cancel());m.animate([{opacity:.4,transform:'translateY(8px)'},{opacity:1,transform:'translateY(0)'}],{duration:220,easing:'ease-out'});}
    if(!state.child)document.querySelector('.episode[aria-pressed="true"]').scrollIntoView({block:'nearest',inline:'nearest',behavior:state.reduced?'instant':'smooth'});
  }
  el('launch').addEventListener('click',()=>bridge.launch());
  new QWebChannel(qt.webChannelTransport, channel=>{bridge=channel.objects.journey;bridge.changed.connect(render);render();});
})();
