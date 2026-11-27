import React, { useState, useEffect, useRef } from 'react';
import { addons, types, useStorybookState, useChannel } from 'storybook/manager-api';
import { renderDocumentation } from './browser.mjs';
const h = React.createElement;
const MODE = 'singularity/annotations/mode', SELECT = 'singularity/annotations/select', DATA = 'singularity/annotations/data';
function Controls() {
  const { storyId, viewMode } = useStorybookState(), [enabled, setEnabled] = useState(false);
  const emit = useChannel({[DATA]: value => { if(value.storyId === storyId && value.active !== enabled) emit(MODE,{options:{target:'storybook-preview-iframe'},storyId,enabled}); }},[storyId,enabled]);
  useEffect(() => { setEnabled(false); emit(MODE, { options:{target:'storybook-preview-iframe'}, storyId, enabled: false }); }, [storyId, viewMode]);
  if (viewMode !== 'story') return null;
  return h('button', { type: 'button', 'aria-pressed': enabled, onClick: () => { const next = !enabled; setEnabled(next); emit(MODE, { options:{target:'storybook-preview-iframe'}, storyId, enabled: next }); } }, enabled ? '关闭界面标注' : '界面标注');
}
function useAnnotationData() {
  const { storyId } = useStorybookState(), [data, setData] = useState(null);
  const emit = useChannel({[DATA]: value => {if(value.storyId === storyId) setData(previous=>({...previous,...value}));}},[storyId]);
  useEffect(()=>{setData(null);emit('singularity/annotations/query',{storyId,options:{target:'storybook-preview-iframe'}});},[storyId]);
  return data?.storyId === storyId ? data : null;
}
function DocumentationPanel() {
  const data = useAnnotationData();
  const container = useRef(null);
  useEffect(() => {
    if (data?.doc) renderDocumentation(container.current, data.doc, { storyHref: id => `?path=/story/${encodeURIComponent(id)}` });
  }, [data?.doc]);
  if (!data?.doc) return h('p', null, '当前 Story 暂无文档');
  return h('section', { ref: container, role: 'region', 'aria-label': '当前原型文档', tabIndex: 0,
    style: { height: '100%', boxSizing: 'border-box', overflow: 'auto', padding: 12 } });
}
function Panel() {
  const data = useAnnotationData();
  const emit = useChannel({});
  const { storyId } = useStorybookState();
  if (!data?.active) return h('p', null, '在工具栏开启界面标注');
  return h('div', { role: 'region', 'aria-label': '界面标注列表', tabIndex: 0,
    style: { height: '100%', boxSizing: 'border-box', overflowY: 'auto', padding: 12 } }, data.doc.annotations.map((note, i) => h('div', { key: note.key },
    h('button', { 'aria-pressed': data.selected === note.key, onClick: () => emit(SELECT, { options:{target:'storybook-preview-iframe'}, storyId, key: note.key }) }, `${i+1}. ${note.title || note.id}`),
    h('p', null, note.description), h('small', null, data.diagnostics?.find(d => d.key === note.key)?.status || ''))));
}
addons.register('singularity/annotations', () => {
  addons.add('singularity/annotations/tool', { type: types.TOOL, title: '界面标注', render: () => h(Controls) });
  addons.add('singularity/annotations/panel', { type: types.PANEL, title: '界面标注', render: ({ active }) => active ? h(Panel) : null });
  addons.add('singularity/annotations/documentation', { type: types.PANEL, title: '文档', render: ({ active }) => active ? h(DocumentationPanel) : null });
});
