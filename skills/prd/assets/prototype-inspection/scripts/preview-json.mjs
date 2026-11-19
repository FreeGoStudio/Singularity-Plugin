import {readFile} from 'node:fs/promises';
import {loadModel} from '../packages/protocol/model.mjs';
import {validateValue} from '../packages/protocol/schema.mjs';

export async function createPreviewJson(root){
  const model=await loadModel(root),sessions=new Map(),ttl=30*60*1000;
  const respond=(res,status,data)=>{res.writeHead(status,{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'});res.end(JSON.stringify(data,null,2));};
  return async(req,res,url)=>{
    if(!['/api/prototype.json','/api/prototype-session'].includes(url.pathname))return false;
    for(const [id,s]of sessions)if(Date.now()-s.receivedAt>ttl)sessions.delete(id);
    const page=model.pages.find(p=>p.id===url.searchParams.get('page'));
    if(!page){respond(res,404,{error:'unknown_page',pages:model.pages.map(p=>({id:p.id,route:p.route}))});return true;}
    if(url.pathname==='/api/prototype-session'){
      const origin=`http://${req.headers.host}`;
      if(req.method!=='POST'||req.headers.origin!==origin||!req.headers['content-type']?.startsWith('application/json')){respond(res,403,{error:'same_origin_json_post_required'});return true;}
      try{
        let body='';for await(const chunk of req){body+=chunk;if(Buffer.byteLength(body)>2000000)throw new Error('snapshot_too_large');}
        const value=JSON.parse(body);
        if(!/^[\w-]{20,80}$/.test(value.sessionId)||value.snapshot?.pageId!==page.id||!Number.isSafeInteger(value.revision)||value.revision<1||!Array.isArray(value.controls))throw new Error('invalid_snapshot');
        validateValue(page.stateSchema,value.snapshot.state);
        const old=sessions.get(value.sessionId);if(!old||old.revision<value.revision){
          if(!old&&sessions.size>=100)sessions.delete(sessions.keys().next().value);
          sessions.set(value.sessionId,{pageId:page.id,revision:value.revision,snapshot:value.snapshot,controls:value.controls,rendered:value.rendered,receivedAt:Date.now()});
        }
        respond(res,200,{stored:true,revision:sessions.get(value.sessionId).revision});
      }catch(e){respond(res,400,{error:e.message});}return true;
    }
    if(!['GET','HEAD'].includes(req.method)){respond(res,405,{error:'read_only_endpoint'});return true;}
    const id=url.searchParams.get('session'),session=id?sessions.get(id):null;
    if(id&&(!session||session.pageId!==page.id)){respond(res,404,{error:'session_not_found_or_expired',help:'在目标预览页复制“AI JSON（当前会话）”链接；页面刷新会创建新会话。'});return true;}
    const ids=new Set();const visit=id=>{if(ids.has(id))return;ids.add(id);const c=model.contracts.find(c=>c.id===id);for(const dep of c?.dependencies||[])visit(dep);};
    const nodes=list=>{for(const n of list){visit(n.component);for(const list of Object.values(n.slots||{}))nodes(list);}};nodes(page.nodes);
    const target=model.project.targets.find(t=>t.id===page.target);
    let builtSources;try{builtSources=JSON.parse(await readFile(`${root}/${target.output}/source-proof.json`,'utf8')).sources;}catch{}
    respond(res,200,{
      schemaVersion:'1.0',kind:'prototype-inspection',pageId:page.id,
      guide:{purpose:'只读原型结构与状态；不执行授权、付款或后台操作。',currentState:'不带 session 时只返回声明的初始状态，不代表任何浏览器当前画面。复制页面顶部 AI JSON 链接读取该会话。',freshness:'会话状态是浏览器最后一次同步的快照；查看 capturedAt 与 ageMs。关闭页面后不会继续更新，30 分钟未同步过期，服务重启清空。',interactions:'page.actions 为声明动作；controls 为当前 DOM 控件及动作参数。复合组件内部条件仍以源码和运行状态为准，不把 DOM 控件清单当成完整业务规则。'},
      buildMatchesSource:!!builtSources&&Object.keys(model.sources).every(k=>builtSources[k]===model.sources[k]),
      page,components:model.contracts.filter(c=>ids.has(c.id)),
      current:session?{source:'browser_session',sessionId:id,revision:session.revision,capturedAt:new Date(session.receivedAt).toISOString(),ageMs:Date.now()-session.receivedAt,snapshot:session.snapshot,controls:session.controls,rendered:session.rendered}:{source:'declared_initial_state',snapshot:{pageId:page.id,target:page.target,state:page.defaultState},controls:null,rendered:null},
      availableSessions:[...sessions].filter(([,s])=>s.pageId===page.id).map(([id,s])=>({sessionId:id,revision:s.revision,capturedAt:new Date(s.receivedAt).toISOString(),url:`/api/prototype.json?page=${encodeURIComponent(page.id)}&session=${id}`})),
    });return true;
  };
}
