// Optional local-preview inspection. Static/hosted previews without the
// injected discovery link do not publish snapshots anywhere.
export function createInspection(root,snapshot){
  const anchor=document.querySelector('#prototype-ai-json');if(!anchor)return {publish(){}};
  const sessionId=crypto.randomUUID();let revision=0,timer;
  const status=document.querySelector('#prototype-ai-status');
  function publish(){
    clearTimeout(timer);timer=setTimeout(async()=>{
      const snap=snapshot(),currentRevision=++revision;
      const controls=[...root.querySelectorAll('button,input,select,textarea,[role=button]')].map((el,i)=>{
        const id=`control-${i}`;el.dataset.aiControlId=id;
        const label=el.getAttribute('aria-label')||el.labels?.[0]?.textContent.trim()||el.textContent.trim()||el.getAttribute('placeholder')||el.dataset.figmaName||el.name||'';
        return {id,selector:`[data-ai-control-id="${id}"]`,tag:el.tagName.toLowerCase(),name:el.name||null,label:label.slice(0,300),visible:!!el.getClientRects().length,disabled:el.disabled===true||el.getAttribute('aria-disabled')==='true',value:el.type==='password'?'[redacted]':('value'in el?el.value:null),checked:el.type==='checkbox'?el.checked:undefined,options:el.tagName==='SELECT'?[...el.options].map(o=>({value:o.value,label:o.label,selected:o.selected})):undefined,action:el.dataset.action?{controlAction:el.dataset.action,parameters:{...(el.dataset.value!==undefined?{value:el.dataset.value}:{}),...(el.dataset.code?{code:el.dataset.code}:{})}}:null,prototypeId:el.dataset.prototypeId||el.dataset.figmaId||null};
      });
      const rendered={route:root.dataset.prototypeRoute,views:[...root.querySelectorAll('[data-current-view]')].map(el=>({id:el.dataset.currentView})),componentInstances:[...root.querySelectorAll('[data-figma-root]')].map(el=>({id:el.dataset.figmaRoot})),headings:[...root.querySelectorAll('h1,h2,h3,[role=heading]')].map(el=>({text:el.textContent.trim(),level:el.getAttribute('aria-level')||el.tagName.slice(1)})),regions:[...root.querySelectorAll('[data-prototype-id]:not([data-figma-id])')].map(el=>({id:el.dataset.prototypeId,tag:el.tagName.toLowerCase()}))};
      status.textContent='正在同步当前会话…';
      try{
        const url=`/api/prototype-session?page=${encodeURIComponent(snap.pageId)}`;
        const result=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sessionId,revision:currentRevision,snapshot:snap,controls,rendered})});
        if(!result.ok)throw new Error('同步失败');
        if(currentRevision!==revision)return;
        anchor.href=`/api/prototype.json?page=${encodeURIComponent(snap.pageId)}&session=${sessionId}`;anchor.textContent='AI JSON（当前会话）';
        document.querySelector('link[data-prototype-json]')?.setAttribute('href',anchor.href);
        status.textContent=`已同步 · 版本 ${currentRevision} · 复制此链接可读取当前状态`;
      }catch{if(currentRevision===revision)status.textContent='当前会话同步失败；链接可能是初始数据或此前的快照。';}
    },100);
  }
  root.addEventListener('input',publish);root.addEventListener('change',publish);root.addEventListener('click',publish);
  return {publish};
}
