import { useEffect, addons } from 'storybook/preview-api';
import { mountAnnotations } from './browser.mjs';
import { resolvePrototypeDocumentation, withStoryScenes } from './core.mjs';
const MODE = 'singularity/annotations/mode', SELECT = 'singularity/annotations/select', DATA = 'singularity/annotations/data';
export function withAnnotations(Story, context) {
  const channel = addons.getChannel();
  useEffect(() => {
    if (context.viewMode !== 'story' || !context.parameters.prototypeDocumentation) return;
    const { index, pageId, requirementId, target, scenarioStories } = context.parameters.prototypeDocumentation;
    const readDoc = id => withStoryScenes(resolvePrototypeDocumentation(index, { ...index.version, requirementId, target }, id), [{id:context.id,name:context.name,parameters:context.parameters}], id === pageId ? scenarioStories : {});
    const root = context.canvasElement || document.getElementById('storybook-root');
    const initialPage = index.pages.find(p => p.target === target && p.storyId === context.id)?.id || pageId;
    let doc = readDoc(initialPage);
    let active = false;
    const overlay = mountAnnotations({ root, documentation: doc,
      onSelect: key => channel.emit(DATA, { storyId: context.id, doc, selected: key, active }),
      onDiagnostics: diagnostics => channel.emit(DATA, { storyId: context.id, doc, diagnostics, active }) });
    const mode = value => { if (value.storyId !== context.id) return; active = value.enabled; overlay.setEnabled(active); };
    const select = value => { if (value.storyId === context.id && active) overlay.select(value.key); };
    const query = value => {if(value.storyId===context.id) channel.emit(DATA,{storyId:context.id,doc,active});};
    const routeObserver = new MutationObserver(() => {
      const route = root.matches('[data-prototype-route]') ? root.dataset.prototypeRoute : root.querySelector('[data-prototype-route]')?.dataset.prototypeRoute;
      const page = index.pages.find(p => p.target === target && p.route === route);
      if (page && page.id !== doc.id) { doc = readDoc(page.id); overlay.update(doc); channel.emit(DATA,{storyId:context.id,doc,active,selected:null}); }
    });
    routeObserver.observe(root,{subtree:true,attributes:true,attributeFilter:['data-prototype-route']});
    channel.on('singularity/annotations/query',query);
    channel.on(MODE, mode); channel.on(SELECT, select); channel.emit(DATA, { storyId: context.id, doc, active });
    return () => { routeObserver.disconnect(); channel.off('singularity/annotations/query',query); channel.off(MODE, mode); channel.off(SELECT, select); overlay.destroy(); };
  }, [context.id, context.viewMode, context.parameters.prototypeDocumentation]);
  return Story();
}
