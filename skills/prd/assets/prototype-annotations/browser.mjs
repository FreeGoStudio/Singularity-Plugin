// The same DOM projection is used by Storybook, standalone pages and the player.
const element = (tag, text) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; return e; };
export function locateTarget(root, note, state, declaredElements) {
  if (!note.target?.element_id) return { status: 'page', elements: [] };
  if (note.target.state && note.target.state !== state) return { status: 'inactive-state', elements: [] };
  const matches = [...root.querySelectorAll('[data-prototype-id]')].filter(e => e.dataset.prototypeId === note.target.element_id);
  if (matches.length > 1) return { status: 'duplicate', elements: [] };
  if (!matches.length) return { status: declaredElements?.includes(note.target.element_id) ? 'not-mounted' : declaredElements ? 'invalid' : 'unknown', elements: [] };
  if (!matches[0].getClientRects().length || getComputedStyle(matches[0]).visibility === 'hidden') return { status: 'hidden', elements: [] };
  return { status: 'located', elements: matches };
}
const labels = { page: '页面说明', located: '已定位', 'inactive-state': '当前状态不适用', duplicate: '目标重复', 'not-mounted': '已声明，尚未挂载', invalid: '引用不存在', unknown: '目标未出现，无法判定是否失效', hidden: '当前隐藏' };
export function mountAnnotations({ root, documentation, panel, onSelect = () => {}, onDiagnostics = () => {} }) {
  let enabled = false, selected = null, disposed = false, scheduled = 0, state;
  const host = element('div'); host.dataset.annotationOverlay = '';
  host.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483000';
  const shadow = host.attachShadow({ mode: 'open' }); document.body.append(host);
  const style = element('style'); style.textContent = 'button{pointer-events:auto;position:absolute;background:#173e72;color:white;border:2px solid white;border-radius:50%;width:26px;height:26px;cursor:pointer}button[aria-pressed=true]{background:#9f3214}.outline{position:absolute;border:2px solid #173e72;box-sizing:border-box;pointer-events:none}'; shadow.append(style);
  style.textContent += '.detail{position:absolute;z-index:1;pointer-events:auto;box-sizing:border-box;width:min(320px,calc(100vw - 16px));max-height:45vh;overflow:auto;padding:12px;border:1px solid #bac7d5;border-radius:6px;background:white;color:#172033;font:14px/1.5 system-ui;white-space:pre-wrap;overflow-wrap:anywhere;box-shadow:0 3px 12px #0003}.detail p{margin:4px 0 0}';
  function outside(event) { if (selected !== null && !event.composedPath().includes(host)) select(null); }
  function escape(event) { if (selected !== null && event.key === 'Escape') select(null); }
  document.addEventListener('click', outside, true);
  document.addEventListener('keydown', escape);
  function select(key) { selected = key; const note = documentation.annotations.find(n => n.key === key); const match = note && locateTarget(root, note, state, documentation.declaredElements); match?.elements[0]?.scrollIntoView({ block: 'nearest' }); onSelect(key); refresh(); }
  function refresh() {
    scheduled = 0; if (disposed) return;
    for (const child of [...shadow.children]) if (child !== style) child.remove();
    if (panel) { panel.replaceChildren(); panel.hidden = !enabled; }
    if (!enabled) return;
    const diagnostics = [];
    documentation.annotations.forEach((note, i) => {
      const match = locateTarget(root, note, state, documentation.declaredElements);
      diagnostics.push({ key: note.key, status: match.status });
      if (panel) {
        const row = element('button', `${i + 1}. ${note.title || note.id} · ${labels[match.status]}`);
        row.type = 'button'; row.setAttribute('aria-pressed', String(selected === note.key)); row.onclick = () => select(note.key); panel.append(row);
        if (note.description) panel.append(element('p', note.description));
      }
      const target = match.elements[0]; if (!target) return;
      const rect = target.getBoundingClientRect(), outline = element('div'), badge = element('button', String(i + 1));
      outline.className = 'outline'; outline.style.cssText = `left:${rect.left}px;top:${rect.top}px;width:${rect.width}px;height:${rect.height}px`;
      badge.style.cssText = `left:${Math.max(0, rect.left - 12)}px;top:${Math.max(0, rect.top - 12)}px`;
      badge.setAttribute('aria-label', note.title || note.id); badge.setAttribute('aria-pressed', String(selected === note.key)); badge.setAttribute('aria-expanded', String(selected === note.key));
      badge.onclick = () => select(selected === note.key ? null : note.key);
      shadow.append(outline, badge);
      if (selected === note.key) {
        const detail = element('section');
        detail.className = 'detail';
        detail.append(element('strong', note.title || note.id), element('p', note.description || '此标注未提供详细说明。'));
        if (typeof note.plane_url === 'string' && /^https?:\/\//i.test(note.plane_url)) {
          const link = element('a', '查看关联需求');
          link.href = note.plane_url;
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          detail.append(link);
        }
        shadow.append(detail);
        const anchor = badge.getBoundingClientRect();
        detail.style.left = Math.max(8, Math.min(anchor.left, innerWidth - detail.offsetWidth - 8)) + 'px';
        const below = anchor.bottom + 4;
        detail.style.top = Math.max(8, below + detail.offsetHeight <= innerHeight ? below : anchor.top - detail.offsetHeight - 4) + 'px';
      }
    });
    onDiagnostics(diagnostics);
  }
  function schedule() { if (!scheduled && !disposed) scheduled = requestAnimationFrame(refresh); }
  const observer = new MutationObserver(schedule); observer.observe(root, { childList: true, subtree: true, attributes: true });
  const resize = new ResizeObserver(schedule); resize.observe(root);
  window.addEventListener('scroll', schedule, true); window.addEventListener('resize', schedule);
  return { setEnabled(value) { enabled = !!value; if (!enabled) selected = null; refresh(); },
    update(value, currentState) { documentation = value; state = currentState; selected = null; refresh(); }, select,
    destroy() { disposed = true; document.removeEventListener('click', outside, true); document.removeEventListener('keydown', escape); cancelAnimationFrame(scheduled); observer.disconnect(); resize.disconnect(); window.removeEventListener('scroll', schedule, true); window.removeEventListener('resize', schedule); host.remove(); if (panel) panel.replaceChildren(); } };
}

export function renderDocumentation(container, doc, { storyHref, onOpenScene, onOpenStory } = {}) {
  container.replaceChildren(); container.append(element('h1', doc.title), element('p', `${doc.target} · ${doc.route}`), element('p', `${doc.version.dirty || doc.version.sourceCommit === 'UNBOUND_LOCAL' ? '本地草稿，未固定交付 · ' : ''}源码版本 ${doc.version.sourceCommit}`));
  const section = (title, values, render = value => element('pre', JSON.stringify(value, null, 2))) => {
    container.append(element('h2', title)); if (!values.length) container.append(element('p', '未声明')); else values.forEach(value => container.append(render(value)));
  };
  const storyLink = (label, id) => {
    const link = element('a', label); link.href = storyHref(id);
    if (onOpenStory) link.onclick = event => { if (event.button === 0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) { event.preventDefault(); onOpenStory(id); } };
    return link;
  };
  if (doc.storyId && storyHref) container.append(storyLink('打开对应原型', doc.storyId));
  section('原型场景', doc.states, scene => {
    const row = element('p'), label = scene.title || scene.id;
    if (scene.storyId && storyHref) {
      if (scene.storyArgs?.scenario) {
        const link = element('a', label);
        const url = new URL(storyHref(scene.storyId), document.baseURI);
        url.searchParams.set('args', 'scenario:' + scene.storyArgs.scenario);
        link.href = url.href;
        link.target = '_top';
        row.append(link);
      } else row.append(storyLink(label, scene.storyId));
    } else if (onOpenScene) {
      const button = element('button', label); button.type = 'button';
      button.onclick = () => onOpenScene(scene, doc); row.append(button);
    } else row.append(element('span', label), element('small', ' · 尚未配置场景入口'));
    return row;
  });
  section('设计参数', Object.entries(doc.parameters || {}));
  section('界面标注', doc.annotations, note => { const e = element('article'); e.append(element('h3', note.title || note.id), element('p', note.description || ''), element('small', `${note.key} · ${note.target?.element_id || '页面说明'}`)); return e; });
  section('已声明交互', Object.entries(doc.interactions || {}));
  section('关联需求与规则', [...(doc.requirements || []), ...doc.annotations.flatMap(n => n.ruleRefs || [])], ref => {
    const block = element('article'); block.append(element('strong', ref.id));
    if (ref.prd) block.append(element('p', `需求文档：${ref.prd.path || '未提供路径'}`), element('small', `文档版本：${ref.prd.commit || '未验证'}`));
    if (ref.verification === 'unverified') block.append(element('p', '规则引用尚未核验'));
    return block;
  });
  section('诊断', doc.diagnostics || []);
}

export function mountReadingModes(root, documentation, { container = document.body, onOpenScene } = {}) {
  const host = element('div'); host.dataset.annotationReader = ''; const shadow = host.attachShadow({ mode: 'open' });
  const style = element('style'); style.textContent = ':host{font:14px/1.5 system-ui}nav{position:fixed;right:16px;top:12px;z-index:2147483001;display:flex;gap:6px}button{font:inherit;padding:6px 10px;cursor:pointer}button[aria-pressed=true]{background:#173e72;color:white}aside{position:fixed;right:16px;top:56px;max-height:65vh;overflow:auto;width:290px;background:white;border:1px solid #bac7d5;padding:12px;z-index:2147483001}aside button{display:block;margin:5px 0}article{border-bottom:1px solid #ddd;padding:8px}pre{white-space:pre-wrap;overflow-wrap:anywhere}.docs{position:fixed;inset:54px 16px 16px;background:white;color:#172033;padding:24px;overflow:auto;z-index:2147483001}';
  const nav = element('nav'), panel = element('aside'), docs = element('section'); docs.className = 'docs'; docs.hidden = true; panel.hidden = true;
  shadow.append(style, nav, panel, docs); container.append(host);
  const overlay = mountAnnotations({ root, documentation, panel }); let mode = 'preview';
  const buttons = new Map();
  function setMode(value) { mode = value; overlay.setEnabled(mode === 'annotation'); docs.hidden = mode !== 'documentation'; for (const [key, button] of buttons) button.setAttribute('aria-pressed', String(key === mode)); }
  for (const [key, label] of [['preview', '纯原型'], ['annotation', '界面标注'], ['documentation', '文档']]) { const b = element('button', label); b.onclick = () => setMode(key); nav.append(b); buttons.set(key, b); }
  const options = { onOpenScene: onOpenScene && (async (scene, doc) => { await onOpenScene(scene, doc); setMode('preview'); }) };
  renderDocumentation(docs, documentation, options); setMode('preview');
  return { setMode, update(doc, state) { overlay.update(doc, state); renderDocumentation(docs, doc, options); }, destroy() { overlay.destroy(); host.remove(); } };
}
