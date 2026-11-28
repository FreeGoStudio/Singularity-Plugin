// Pure, serializable projection of the existing requirement package. No business state.
export const annotationVersion = 1;
// Only explicit scene/Story associations are navigable; IDs are never guessed.
export function withStoryScenes(doc, stories = [], scenarioStories = {}) {
  const matches = stories.filter(s => {
    const spec = s.parameters?.prototypeDocumentation;
    const pageId = spec?.index?.pages.find(p => p.target === spec.target && p.storyId === s.id)?.id || spec?.pageId;
    return spec?.target === doc.target && pageId === doc.id;
  });
  const states = doc.states.length ? doc.states.map(scene => {
    if (scene.storyId && scene.storyArgs?.scenario) return { ...scene };
    const candidates = matches.filter(s => s.parameters.prototypeDocumentation.scenarioId === scene.id);
    const storyId = scenarioStories[scene.id] || (candidates.length === 1 ? candidates[0].id : undefined);
    return { ...scene, ...(storyId ? { storyId } : {}) };
  }) : matches.length ? matches.map(s => ({ id: s.id, title: s.name, storyId: s.id }))
    : doc.storyId ? [{ id: doc.storyId, title: doc.title || doc.storyId, storyId: doc.storyId }] : [];
  return { ...doc, states };
}
const fail = message => { throw new Error(message); };
export function validateAnnotations(bundle) {
  const { manifest, annotations } = bundle;
  if (!manifest?.requirement_id || (annotations?.schema_version !== undefined && annotations.schema_version !== 1) || !Array.isArray(annotations?.annotations)) fail('Invalid annotation package');
  const ids = new Set(), scopes = new Map((manifest.review_scope || []).map(s => [s.id, s]));
  for (const note of annotations.annotations) {
    if (typeof note.id !== 'string' || !note.id || ids.has(note.id)) fail('Duplicate or missing annotation ID');
    ids.add(note.id);
    const scope = scopes.get(note.scope_id);
    if (!scope || !['element', 'note', 'walkthrough', 'change'].includes(note.type)) fail('Invalid annotation scope/type');
    if (note.type !== 'note' && !note.target?.element_id) fail('Element annotation requires target');
    if (note.target && (note.target.app !== scope.app || note.target.route !== scope.route || !note.target.element_id)) fail('Annotation outside scope');
    if (note.lifetime !== undefined && !['requirement', 'persistent'].includes(note.lifetime)) fail('Invalid annotation lifetime');
    if (note.status !== undefined && !['active', 'retired'].includes(note.status)) fail('Invalid annotation status');
    if (note.related_requirements !== undefined && (!Array.isArray(note.related_requirements) || note.related_requirements.some(x => typeof x !== 'string' || !x))) fail('Invalid related requirements');
    if (note.rule_refs !== undefined && (!Array.isArray(note.rule_refs) || note.rule_refs.some(x => typeof x !== 'string' || !x))) fail('Invalid rule references');
  }
  return bundle;
}

export function createDocumentationIndex({ config, bundles = [], model, version }) {
  if (!version?.projectId || !version?.sourceCommit) fail('Explicit project and source version required');
  const identities = new Set();
  bundles.forEach(bundle => { validateAnnotations(bundle); const id = bundle.manifest.requirement_id; if (identities.has(id)) fail('Duplicate requirement'); identities.add(id); });
  const pages = config.applications.flatMap(app => app.screens.map(screen => {
    const page = model?.pages.find(p => p.target === app.id && p.route === screen.route);
    return { id: page?.id || `${app.id}:${screen.route}`, target: app.id, route: screen.route,
      title: page?.description || screen.name || screen.route, storyId: screen.story_id || null,
      states: page?.scenarios.map(s => ({ id: s.id, title: s.description || s.id })) || [],
      parameters: {}, interactions: page?.actions || null,
      declaredElements: page?.elements || null };
  }));
  const notes = [], diagnostics = [];
  for (const bundle of bundles) {
    const manifest = bundle.manifest;
    for (const note of bundle.annotations.annotations) {
      const scope = manifest.review_scope.find(s => s.id === note.scope_id);
      const page = pages.find(p => p.target === scope.app && p.route === scope.route);
      if (!page) diagnostics.push({ code: 'PAGE_NOT_FOUND', requirementId: manifest.requirement_id, annotationId: note.id });
      notes.push({ ...note, key: `${manifest.requirement_id}/${note.id}`, requirementId: manifest.requirement_id,
        pageId: page?.id || null, app: scope.app, route: scope.route, lifetime: note.lifetime || 'requirement',
        status: note.status || 'active', ruleRefs: (note.rule_refs || []).map(id => ({ id, requirementId: manifest.requirement_id,
          prd: manifest.prd || null, verification: 'unverified' })) });
    }
  }
  return { schemaVersion: annotationVersion, version: { ...version }, pages, annotations: notes,
    requirements: bundles.map(b => ({ id: b.manifest.requirement_id, prd: b.manifest.prd || null })), diagnostics };
}

export function resolvePrototypeDocumentation(index, context, pageId) {
  if (context.projectId !== index.version.projectId || context.sourceCommit !== index.version.sourceCommit) fail('Documentation version/project mismatch');
  if (context.requirementId && !index.requirements.some(r => r.id === context.requirementId)) fail('Requirement not present in fixed index');
  const page = index.pages.find(p => p.id === pageId && (!context.target || p.target === context.target));
  if (!page) fail('Page not present in fixed index');
  const annotations = index.annotations.filter(note => note.pageId === page.id && note.status !== 'retired' &&
    (context.requirementId ? note.requirementId === context.requirementId || note.related_requirements?.includes(context.requirementId) : note.lifetime === 'persistent'));
  return { ...page, version: index.version, requirementId: context.requirementId || null, annotations,
    requirements: index.requirements.filter(r => r.id === context.requirementId || annotations.some(n => n.requirementId === r.id)),
    diagnostics: index.diagnostics.filter(d => !context.requirementId || d.requirementId === context.requirementId) };
}
