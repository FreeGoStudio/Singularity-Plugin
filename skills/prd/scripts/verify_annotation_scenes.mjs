import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { resolvePrototypeDocumentation } from '../assets/prototype-annotations/core.mjs';

const [base, group, indexPath, requirementId, target, pageId, report] = process.argv.slice(2);
if (!report) throw Error('Usage: node verify_annotation_scenes.mjs <storybook-base-url> <story-group-id> <documentation-index> <requirement-id> <target> <page-id> <report.json>');
const projectRequire = createRequire(resolve('package.json'));
const { chromium } = projectRequire('playwright');
const index = JSON.parse(await readFile(indexPath, 'utf8'));
const doc = resolvePrototypeDocumentation(index, { ...index.version, requirementId, target }, pageId);
const url = new URL(base.endsWith('/') ? base : base + '/');
const response = await fetch(new URL('index.json', url));
assert.ok(response.ok, 'Storybook index unavailable');
const stories = Object.values((await response.json()).entries).filter(s => s.type === 'story' && s.id.split('--')[0] === group);
assert.ok(stories.length, 'No matching stories');
const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || undefined });
const results = [];
try {
  for (const story of stories) {
    const row = { story: story.id, passed: [], errors: [] };
    results.push(row);
    const page = await browser.newPage({ viewport: { width: 1800, height: 1200 } });
    page.setDefaultTimeout(8000);
    try {
      const entry = new URL(url);
      entry.searchParams.set('path', '/story/' + story.id);
      await page.goto(entry.href);
      const iframe = page.locator('#storybook-preview-iframe');
      const canvas = iframe.contentFrame();
      await canvas.locator('[data-annotation-overlay]').waitFor({ state: 'attached' });
      const frame = await (await iframe.elementHandle()).contentFrame();
      await frame.waitForFunction(id => {
        const render = window.__STORYBOOK_PREVIEW__?.currentRender;
        return render?.id === id && render.phase === 'finished';
      }, story.id, { timeout: 30000 });
      await frame.evaluate(id => {
        const channel = window.__STORYBOOK_PREVIEW__.channel;
        window.__annotationCheckReady = false;
        const receive = data => {
          if (data.storyId === id && data.active && Array.isArray(data.diagnostics)) {
            window.__annotationCheckReady = true;
            channel.off('singularity/annotations/data', receive);
          }
        };
        channel.on('singularity/annotations/data', receive);
      }, story.id);
      await page.getByRole('button', { name: '界面标注', exact: true }).click();
      await page.getByRole('button', { name: '关闭界面标注', exact: true }).waitFor();
      const overlay = canvas.locator('[data-annotation-overlay]');
      const badges = overlay.locator('button');
      await frame.waitForFunction(() => window.__annotationCheckReady);
      const numbers = await badges.allTextContents();
      for (const number of numbers) {
        try {
          const note = doc.annotations[Number(number) - 1];
          assert.ok(note?.description?.trim(), 'Missing annotation description: ' + number);
          const anchor = canvas.locator('[data-prototype-id]').filter({ visible: true });
          await anchor.evaluateAll((nodes, id) => nodes.find(n => n.dataset.prototypeId === id)?.scrollIntoView({block:'center',inline:'nearest'}), note.target.element_id);
          const badge = badges.filter({ hasText: new RegExp('^' + Number(number) + '$') });
          assert.equal(await badge.getAttribute('aria-label'), note.title || note.id);
          try { await badge.click({ timeout: 1500 }); }
          catch {
            await anchor.evaluateAll((nodes, id) => nodes.find(n => n.dataset.prototypeId === id)?.scrollIntoView({block:'start',inline:'nearest'}), note.target.element_id);
            await badge.click();
          }
          const detail = overlay.locator('.detail');
          await detail.waitFor();
          assert.equal(await detail.locator('strong').textContent(), note.title || note.id);
          assert.equal(await detail.locator('p').textContent(), note.description);
          await page.keyboard.press('Escape');
          await detail.waitFor({ state: 'detached' });
          row.passed.push({ number: Number(number), key: note.key });
        } catch (error) { row.errors.push({ number, message: error.message }); }
      }
      if (!numbers.length) row.status = 'no-visible-markers';
    } catch (error) { row.errors.push({ message: error.message }); }
    finally { await page.close(); }
    console.log(story.name, row.passed.length, row.errors.length, row.status || '');
  }
} finally { await browser.close(); }
await writeFile(report, JSON.stringify({ version: index.version, group, results }, null, 2));
if (results.some(r => r.errors.length) || !results.some(r => r.passed.length)) process.exitCode = 1;
