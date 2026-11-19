import {McpServer} from '@modelcontextprotocol/sdk/server/mcp.js';
import {StreamableHTTPServerTransport} from '@modelcontextprotocol/sdk/server/streamableHttp.js';
import {z} from 'zod';
import {loadModel} from '../packages/protocol/model.mjs';

export async function createPreviewMcp(root,port){
  const model=await loadModel(root);
  const annotations={readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false};
  const result=data=>({content:[{type:'text',text:JSON.stringify(data)}],structuredContent:data});
  async function inspect(pageId,sessionId){
    const url=new URL(`http://127.0.0.1:${port}/api/prototype.json`);
    url.searchParams.set('page',pageId);
    if(sessionId)url.searchParams.set('session',sessionId);
    const response=await fetch(url,{signal:AbortSignal.timeout(10000)});
    const data=await response.json();
    if(!response.ok)throw new Error(JSON.stringify(data));
    return data;
  }
  return async(req,res,url)=>{
    if(url.pathname!=='/mcp')return false;
    if(req.method!=='POST'){res.writeHead(405,{'Allow':'POST'}).end();return true;}
    const server=new McpServer({name:'prototype-inspection',version:'1.0.0'},{instructions:'Read-only prototype inspection. First list pages, then inspect a page for structure, components and interaction scenarios. To read browser state, list sessions and explicitly select the intended sessionId. Never represent initial state or another window as the current user state. Check ageMs, capturedAt and revision; snapshots are not live browser connections. Multiple sessions require identification, not automatic selection. Storybook discovery is provided separately by the official Storybook MCP or the Singularity plugin.'});
    server.registerTool('prototype-list-pages',{description:'List prototype page IDs and routes available for structured inspection.',inputSchema:{},annotations},async()=>result({pages:model.pages.map(p=>({id:p.id,route:p.route,target:p.target}))}));
    server.registerTool('prototype-list-sessions',{description:'List recent browser snapshots for a page. Closed windows may remain until the 30-minute expiry. Do not automatically choose a session when the target window is unclear.',inputSchema:{pageId:z.string().min(1)},annotations},async({pageId})=>{
      const data=await inspect(pageId);
      return result({pageId,sessions:data.availableSessions,guide:data.guide.freshness});
    });
    server.registerTool('prototype-inspect',{description:'Read page structure, component contracts, interaction/scenario declarations, and state. Without sessionId returns explicitly declared INITIAL state. With a selected browser sessionId returns its last snapshot, controls and rendered Views, with freshness metadata. Unknown/expired sessions fail, never fall back to initial state. Does not perform UI actions.',inputSchema:{pageId:z.string().min(1),sessionId:z.string().min(1).optional()},annotations},async({pageId,sessionId})=>result(await inspect(pageId,sessionId)));
    const transport=new StreamableHTTPServerTransport({sessionIdGenerator:undefined,enableJsonResponse:true,enableDnsRebindingProtection:true,allowedHosts:[`127.0.0.1:${port}`,`localhost:${port}`],allowedOrigins:[`http://127.0.0.1:${port}`,`http://localhost:${port}`]});
    res.on('close',()=>{void server.close();});
    try{await server.connect(transport);await transport.handleRequest(req,res);}
    catch(error){console.error('Prototype MCP:',error.message);if(!res.headersSent)res.writeHead(500,{'Content-Type':'application/json'}).end(JSON.stringify({error:'mcp_request_failed'}));}
    return true;
  };
}
