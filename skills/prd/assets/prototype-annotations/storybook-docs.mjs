import React, { useContext, useEffect, useRef } from 'react';
import { DocsContext, Title, Stories } from '@storybook/addon-docs/blocks';
import { addons } from 'storybook/preview-api';
import { SELECT_STORY } from 'storybook/internal/core-events';
import { resolvePrototypeDocumentation, withStoryScenes } from './core.mjs';
import { renderDocumentation } from './browser.mjs';
export function PrototypeDocs() {
  const context = useContext(DocsContext), ref = useRef(null);
  const stories = context.componentStories();
  useEffect(() => {
    ref.current.replaceChildren(); const pages = new Set();
    for (const story of stories) {
      const spec = story.parameters.prototypeDocumentation; if (!spec) continue;
      const pageId = spec.index.pages.find(p => p.target === spec.target && p.storyId === story.id)?.id || spec.pageId;
      if (pages.has(pageId)) continue;
      pages.add(pageId);
      const doc = withStoryScenes(resolvePrototypeDocumentation(spec.index, { ...spec.index.version, requirementId: spec.requirementId, target: spec.target }, pageId), stories, spec.scenarioStories);
      if (doc.title === doc.route) doc.title = story.name;
      doc.storyId = story.id;
      doc.parameters = Object.fromEntries(Object.entries(story.argTypes || {}).filter(([,v]) => v.table?.disable !== true && v.designParameter === true));
      const section = document.createElement('section'); ref.current.append(section);
      renderDocumentation(section, doc, { storyHref: id => `./index.html?path=/story/${encodeURIComponent(id)}`,
        onOpenStory: storyId => addons.getChannel().emit(SELECT_STORY, { storyId }) });
    }
    if (!pages.size) ref.current.textContent = '未声明页面资料';
  }, [context]);
  return React.createElement(React.Fragment, null, React.createElement(Title), React.createElement('div', { ref }), React.createElement(Stories));
}
