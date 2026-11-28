import {createServer} from 'node:http';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {resolve,dirname,extname,sep} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const here=dirname(fileURLToPath(import.meta.url)),root=resolve(here,'prototype');
const {chromium}=await import(pathToFileURL(resolve(process.argv[2])).href);
const server=createServer(async(req,res)=>{try {const path=resolve(root,'.'+new URL(req.url,'http://localhost').pathname);if(!path.startsWith(root+sep))throw Error('outside');const content=await readFile(path);res.writeHead(200,{'content-type':({'.js':'text/javascript','.html':'text/html','.css':'text/css','.json':'application/json','.mjs':'text/javascript'})[extname(path)]||'application/octet-stream'}).end(content);}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const browser=await chromium.launch({headless:true,channel:'msedge'}),page=await browser.newPage({viewport:{width:1440,height:1000}});
page.setDefaultTimeout(10000);
const errors=[];page.on('pageerror',e=>errors.push(e.message));const origin=`http://127.0.0.1:${server.address().port}`;
try {
  for(const app of ['todo','settings']) {
    const index=JSON.parse(await readFile(resolve(root,`apps/${app}/storybook-static/index.json`),'utf8'));
    const story=Object.values(index.entries).find(s=>s.type==='story');
    await page.goto(`${origin}/apps/${app}/storybook-static/index.html?path=/story/${story.id}`);
    console.log(app,'loaded');
    const frame=page.frameLocator('#storybook-preview-iframe');
    await frame.locator('[data-prototype-id]').first().waitFor();
    if(app==='todo')await frame.getByLabel('新待办',{exact:true}).fill('标注模式保留草稿');
    await page.getByRole('button',{name:'界面标注',exact:true}).click();
    await frame.locator('[data-annotation-overlay] button').first().waitFor(); console.log(app,'overlay');
    await frame.locator('[data-annotation-overlay] button').first().click();
    await frame.locator('[data-annotation-overlay] .detail').getByText(app === 'todo' ? '在输入框填写新待办的内容。' : '在此查看待办应用的显示设置。', {exact:true}).waitFor();
    if(app==='todo') {
      await frame.getByRole('button',{name:'统计',exact:true}).click();
      await frame.locator('[data-annotation-overlay] button').first().waitFor({state:'detached'});
      await frame.getByRole('button',{name:'待办列表',exact:true}).click();
      await frame.locator('[data-annotation-overlay] button').first().waitFor();
    }
    await page.getByRole('button',{name:'关闭界面标注',exact:true}).click();
    await frame.locator('[data-annotation-overlay] button').first().waitFor({state:'detached'});
    assert.equal(await frame.locator('[data-annotation-overlay] button').count(),0);
    if(app==='todo')assert.equal(await frame.getByLabel('新待办',{exact:true}).inputValue(),'标注模式保留草稿');
    const docs=Object.values(index.entries).find(s=>s.type==='docs');
    await page.goto(`${origin}/apps/${app}/storybook-static/index.html?path=/docs/${docs.id}`);
    console.log(app,'docs navigation');
    await frame.getByRole('heading',{name:'界面标注',exact:true}).first().waitFor();
    assert.equal(await frame.locator('[data-annotation-overlay]').count(),0);
    await mkdir(resolve(here,'../../.local/annotations'),{recursive:true});
    await page.screenshot({path:resolve(here,`../../.local/annotations/${app}-docs.png`),fullPage:true});
  }
  assert.deepEqual(errors,[]);
  await writeFile(resolve(here,'../../.local/annotations/result.json'),JSON.stringify({passed:true,checks:['two targets','toolbar and overlay','no remount on toggle','generated Docs','Docs without overlay'],errors},null,2));
  console.log('Annotation Storybook checks passed for todo and settings');
} finally {await browser.close();await new Promise(r=>server.close(r));}
