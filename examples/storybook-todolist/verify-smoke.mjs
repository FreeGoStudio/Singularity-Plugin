// Usage: node verify-smoke.mjs <installed-playwright-index.mjs> [browser-channel]
// Uses an existing Playwright installation; does not install browsers or touch platform services.
import {createServer} from 'node:http';
import {readFile, mkdir, writeFile} from 'node:fs/promises';
import {dirname, resolve, extname, sep} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, 'prototype');
if (!process.argv[2]) throw Error('Provide the installed playwright/index.mjs path.');
const {chromium} = await import(pathToFileURL(resolve(process.argv[2])).href);
const mime = {'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml'};
const server = createServer(async (req, res) => {
  try {
    const path = resolve(root, '.' + decodeURIComponent(new URL(req.url, 'http://localhost').pathname));
    if (!path.startsWith(root + sep)) { res.writeHead(403).end(); return; }
    const content = await readFile(path);
    res.writeHead(200, {'content-type':mime[extname(path)] || 'application/octet-stream'}).end(content);
  } catch { res.writeHead(404).end(); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const origin = `http://127.0.0.1:${server.address().port}`;
const evidence = resolve(here, '../../.local/storybook-smoke');
await mkdir(evidence, {recursive:true});
let browser;
const errors = [], checks = [];
try {
  browser = await chromium.launch({channel:process.argv[3] || 'msedge', headless:true});
  const page = await browser.newPage({viewport:{width:1280,height:900}});
  page.on('pageerror', e => errors.push(e.message));
  await page.goto(`${origin}/apps/todo/storybook-static/iframe.html?id=todo-application--interactive&viewMode=story`);
  await page.getByRole('heading', {name:'今日待办'}).waitFor();
  await page.getByRole('button', {name:'添加待办', exact:true}).click();
  assert.equal(await page.getByRole('alert').textContent(), '请输入待办内容');
  await page.getByLabel('新待办', {exact:true}).fill('迁移验证');
  await page.getByRole('button', {name:'添加待办', exact:true}).click();
  await page.getByLabel('完成 迁移验证', {exact:true}).check();
  assert.equal(await page.getByLabel('完成 迁移验证', {exact:true}).isChecked(), true);
  await page.getByLabel('筛选', {exact:true}).selectOption('active');
  assert.equal(await page.getByLabel('完成 迁移验证', {exact:true}).count(), 0);
  await page.getByLabel('筛选', {exact:true}).selectOption('done');
  await page.getByLabel('新待办', {exact:true}).fill('保留草稿');
  await page.getByRole('button', {name:'统计', exact:true}).click();
  assert.equal(await page.getByLabel('统计', {exact:true}).textContent(), '总计 1 · 已完成 1');
  await page.getByRole('button', {name:'待办列表', exact:true}).click();
  assert.equal(await page.getByLabel('新待办', {exact:true}).inputValue(), '保留草稿');
  await page.getByLabel('删除 迁移验证', {exact:true}).click();
  assert.equal(await page.getByLabel('完成 迁移验证', {exact:true}).count(), 0);
  checks.push('todo: required input, add, complete, filter, route state, draft, delete');
  await page.setViewportSize({width:390,height:844});
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  await page.screenshot({path:resolve(evidence,'todo-mobile.png'),fullPage:true});
  checks.push('todo: 390px viewport');
  await page.goto(`${origin}/apps/todo/storybook-static/index.html?path=/story/todo-application--interactive`);
  await page.frameLocator('#storybook-preview-iframe').getByRole('heading', {name:'今日待办'}).waitFor();
  checks.push('todo: Storybook Manager actual canvas');
  await page.goto(`${origin}/apps/settings/storybook-static/iframe.html?id=settings-application--interactive&viewMode=story`);
  const toggle = page.getByLabel('显示已完成', {exact:true});
  await toggle.waitFor();
  await toggle.uncheck();
  assert.equal(await toggle.isChecked(), false);
  await toggle.check();
  assert.equal(await toggle.isChecked(), true);
  checks.push('settings: independent Story interaction');
  assert.deepEqual(errors, []);
  const result = {status:'passed', checks, pageErrors:errors, browser:browser.version(),
    scope:'local built Storybook sample only; no platform package/approval/publication validation'};
  await writeFile(resolve(evidence,'result.json'), JSON.stringify(result,null,2)+'\n');
  console.log(JSON.stringify(result,null,2));
} finally {
  if (browser) await browser.close();
  await new Promise(r => server.close(r));
}
