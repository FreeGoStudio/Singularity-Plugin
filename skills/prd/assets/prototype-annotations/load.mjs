import { readFile, readdir, realpath, mkdir, writeFile } from 'node:fs/promises';
import { resolve, relative, isAbsolute, dirname } from 'node:path';
import { createHash } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import YAML from 'yaml';
import { createDocumentationIndex, validateAnnotations } from './core.mjs';
export async function loadDocumentation(root, { config, model, version }) {
  root = await realpath(root); const sources = {}, bundles = [], diagnostics = [];
  async function read(path) {
    const actual = await realpath(resolve(root, path)), rel = relative(root, actual);
    if (rel.startsWith('..') || isAbsolute(rel)) throw new Error('Documentation source outside project');
    const text = await readFile(actual, 'utf8'); sources[rel.replaceAll('\\', '/')] = createHash('sha256').update(text).digest('hex');
    return YAML.parse(text);
  }
  let entries = []; try { entries = await readdir(resolve(root, 'requirements'), { withFileTypes: true }); } catch (e) { if (e.code !== 'ENOENT') throw e; }
  for (const entry of entries.sort((a,b) => a.name.localeCompare(b.name))) {
    if (!entry.isDirectory()) continue;
    try {
    const prefix = `requirements/${entry.name}`, manifest = await read(`${prefix}/manifest.yaml`);
    if (manifest.requirement_id !== entry.name) throw new Error('Requirement directory/identity mismatch');
    const annotations = await read(`${prefix}/${manifest.annotations}`);
    bundles.push(validateAnnotations({ manifest, annotations }));
    } catch (error) {
      if (!version.requirementId || entry.name === version.requirementId) throw error;
      diagnostics.push({code:'UNREADABLE_HISTORICAL_REQUIREMENT',requirementId:entry.name});
    }
  }
  if (version.requirementId && !bundles.some(b=>b.manifest.requirement_id===version.requirementId)) throw new Error('Selected requirement missing from documentation sources');
  const index = createDocumentationIndex({ config, model, bundles, version });
  return { ...index, diagnostics:[...index.diagnostics,...diagnostics], sources };
}
export async function exportDocumentation(root, options, output) {
  const index = await loadDocumentation(root, options);
  await mkdir(dirname(output), { recursive: true }); await writeFile(output, JSON.stringify(index, null, 2) + '\n'); return index;
}
if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const [root, commit, requirementId] = process.argv.slice(2);
  if (!/^[0-9a-f]{40,64}$/.test(commit || '')) throw new Error('Provide full source commit');
  let config, model;
  let modern = false;
  try { await readFile(resolve(root,'project.config.json'),'utf8'); modern = true; } catch(e) { if(e.code !== 'ENOENT') throw e; }
  if (modern) {
    const { loadModel } = await import('../protocol/model.mjs'); model = await loadModel(root);
    config = { applications: model.project.targets.map(t => ({ id: t.id, screens: t.pages })) };
  } else config = YAML.parse(await readFile(resolve(root, 'prototype.yaml'), 'utf8'));
  await exportDocumentation(root, { config, model, version: { projectId: model?.project.projectId || config.project_id, sourceCommit: commit, requirementId: requirementId || null } }, resolve(root, '.manifests/prototype-documentation.json'));
}
