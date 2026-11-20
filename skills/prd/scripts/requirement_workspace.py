# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.26.0"]
# ///
"""Isolated requirement worktrees and immutable review inputs; no AI approval."""
import argparse
import asyncio
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib
from uuid import UUID

import project_binding


class WorkspaceError(ValueError):
    pass


def git(repo, *args, optional=False):
    result = subprocess.run(['git', '-C', str(repo), *args], capture_output=True,
                            encoding='utf-8', env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'}, timeout=120)
    if result.returncode and not optional:
        # Git diagnostics may contain credentials; do not relay stderr.
        raise WorkspaceError('Git 操作失败：' + args[0] + '；保留工作区，检查认证、冲突或 hook。')
    return None if result.returncode else result.stdout.strip()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        temporary = stream.name
    os.replace(temporary, path)


def remote_identity(url):
    # Local paths are useful for isolated Git tests; production CLI compares
    # the actual remote against the server-resolved repository web URL.
    if '://' in url:
        return project_binding.endpoint(url).removesuffix('.git')
    if re.match(r'[^/\\]+@[^:]+:', url):
        host, path = url.split(':', 1)
        return 'https://' + host.split('@', 1)[1] + '/' + path.removesuffix('.git')
    return str(Path(url).resolve())


def common_dir(repo):
    return Path(git(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir'))


@contextmanager
def lock(repo):
    path = common_dir(repo) / 'singularity-workspaces.lock'
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise WorkspaceError('仓库正执行需求操作；若曾中断，核实无运行进程后处理锁文件。') from None
    try:
        os.close(fd)
        yield
    finally:
        path.unlink()


def identity(binding, item, repository, role):
    if role not in ('documentation', 'prototype') or repository.get('purpose') != role:
        raise WorkspaceError('仓库用途不匹配。')
    if item.get('project') != binding['project_id']:
        raise WorkspaceError('需求不属于当前绑定项目。')
    branch = f"{binding['project_identifier']}-{item['sequence_id']}"
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*-[1-9][0-9]*', branch):
        raise WorkspaceError('Plane 需求编号不能作为分支名。')
    return dict(instance_url=binding['instance_url'], project_id=binding['project_id'],
                item_id=str(UUID(item['id'])), repository_id=repository['repository_id'],
                role=role, branch=branch, remote=remote_identity(repository['web_url']))


def record_path(repo, ident):
    key = hashlib.sha256(json.dumps(ident, sort_keys=True).encode()).hexdigest()
    return common_dir(repo) / 'singularity-workspaces' / (key + '.json')


def completed_adoption(state, source):
    """Reuse a human or AI adoption only while the authoritative ref still matches."""
    return next((a for a in state.get('adoptions', [])
                 if a['source_sha'] == source and a['status'] == 'completed'
                 and state.get('target_sha') == (a.get('merged_sha') or source)
                 and (state.get('config') or {}).get('adopted_sha') == (a.get('merged_sha') or source)), None)


def checked_remote(repo, ident):
    if remote_identity(git(repo, 'remote', 'get-url', 'origin')) != ident['remote']:
        raise WorkspaceError('origin 与平台绑定仓库不一致。')
    pushes = git(repo, 'remote', 'get-url', '--push', '--all', 'origin').splitlines()
    if len(pushes) != 1 or remote_identity(pushes[0]) != ident['remote']:
        raise WorkspaceError('origin 推送地址与平台绑定不一致。')


def worktrees(repo):
    entries = []
    for block in git(repo, 'worktree', 'list', '--porcelain', '-z').split('\0\0'):
        entry = dict(line.split(' ', 1) for line in block.split('\0') if ' ' in line)
        if 'worktree' in entry:
            entries.append(entry)
    return entries


def prepare(repo, destination, ident, binding, target_branch=None):
    repo, destination = Path(repo).resolve(), Path(destination).resolve()
    with lock(repo):
        checked_remote(repo, ident)
        record = record_path(repo, ident)
        old = json.loads(record.read_text(encoding='utf-8')) if record.exists() else None
        if old and old['identity'] != ident:
            raise WorkspaceError('已有需求记录身份冲突。')
        if old and Path(old['worktree']) != destination:
            raise WorkspaceError('需求已有独立目录，请复用记录中的工作目录。')
        branch = ident['branch']
        if not old:
            git(repo, 'fetch', 'origin')
            base = git(repo, 'rev-parse', '--verify', 'refs/remotes/origin/main^{commit}')
            if target_branch:
                target = git(repo, 'rev-parse', '--verify', f'refs/remotes/origin/{target_branch}', optional=True)
                local_target = git(repo, 'rev-parse', '--verify', f'refs/heads/{target_branch}', optional=True)
                if local_target and not target:
                    raise WorkspaceError('需求目标分支只有本地版本，请先核对其远端状态；不会覆盖或猜测起点。')
                base = target or base
                if not local_target:
                    git(repo, 'branch', target_branch, base)
            local = git(repo, 'rev-parse', '--verify', f'refs/heads/{branch}', optional=True)
            remote = git(repo, 'rev-parse', '--verify', f'refs/remotes/origin/{branch}', optional=True)
            if local or remote:
                provenance = git(repo, 'show', f'{local or remote}:.singularity/requirement.json', optional=True)
                provenance = json.loads(provenance) if provenance else {}
                if provenance.get('identity') != ident or not re.fullmatch('[a-f0-9]{40,64}', provenance.get('base_sha', '')):
                    raise WorkspaceError('同名分支已存在但缺少匹配的需求起点记录；保留分支，核对后迁移记录。')
                base = provenance['base_sha']
            if destination.exists():
                raise WorkspaceError('目标目录已存在，不能覆盖。')
            old = {'identity': ident, 'base_sha': base, 'worktree': str(destination), 'status': 'preparing'}
            write_json(record, old)  # Resume a failed worktree creation with the same base.
            if remote and not local:
                git(repo, 'branch', branch, remote)
        found = next((x for x in worktrees(repo) if x.get('branch') == f'refs/heads/{branch}'), None)
        if found:
            if Path(found['worktree']).resolve() != destination:
                raise WorkspaceError('需求分支已在另一目录检出；不切换或覆盖。')
        else:
            if destination.exists():
                raise WorkspaceError('目录存在但不是登记的需求 worktree。')
            local = git(repo, 'rev-parse', '--verify', f'refs/heads/{branch}', optional=True)
            if local:
                git(repo, 'worktree', 'add', str(destination), branch)
            else:
                if old['status'] != 'preparing':
                    raise WorkspaceError('已登记需求分支丢失；不得从 main 重建。')
                git(repo, 'worktree', 'add', '-b', branch, str(destination), old['base_sha'])
        if git(destination, 'branch', '--show-current') != branch:
            raise WorkspaceError('工作目录分支不匹配。')
        existing_binding = project_binding.read(destination)
        if existing_binding['status'] == 'bound':
            if project_binding.identity(existing_binding['binding']) != project_binding.identity(binding):
                raise WorkspaceError('需求工作目录已有其他项目绑定。')
        else:
            project_binding.save(destination, binding)
        marker = destination / '.singularity' / 'requirement.json'
        provenance = {'identity': ident, 'base_sha': old['base_sha']}
        if marker.exists():
            if json.loads(marker.read_text(encoding='utf-8')) != provenance:
                raise WorkspaceError('需求分支中的起点记录不一致。')
        else:
            if old['status'] != 'preparing':
                raise WorkspaceError('需求起点文件丢失，保留现场。')
            write_json(marker, provenance)
        tracked = git(destination, 'show', 'HEAD:.singularity/requirement.json', optional=True)
        if tracked is None:
            if git(destination, 'diff', '--cached', '--name-only'):
                raise WorkspaceError('存在暂存改动；保留现场，先核对后继续。')
            git(destination, 'add', '--', '.singularity/requirement.json')
            git(destination, 'commit', '-m', f'{branch}: record requirement branch origin')
        # Binding is execution metadata, not business content. Do not change tracked files.
        exclude = common_dir(repo) / 'info' / 'exclude'
        exclude.parent.mkdir(parents=True, exist_ok=True)
        existing = exclude.read_text(encoding='utf-8') if exclude.exists() else ''
        if '/.singularity/project.json' not in existing.splitlines():
            exclude.write_text(existing + '\n/.singularity/project.json\n', encoding='utf-8')
        old.update(status='ready', head=git(destination, 'rev-parse', 'HEAD'))
        write_json(record, old)
        return old


async def submit(repo, ident, paths, message, read_file, review_paths=None):
    repo = Path(repo).resolve()
    with lock(repo):
        checked_remote(repo, ident)
        record = record_path(repo, ident)
        if not record.exists():
            raise WorkspaceError('先准备并核实需求工作目录。')
        state = json.loads(record.read_text(encoding='utf-8'))
        if state['identity'] != ident or Path(state['worktree']) != repo or git(repo, 'branch', '--show-current') != ident['branch']:
            raise WorkspaceError('当前目录不是该需求登记的分支工作目录。')
        if not paths:
            raise WorkspaceError('必须显式列出本次提交及审查的需求文件。')
        for name in paths:
            if name.startswith(('-', ':')) or Path(name).is_absolute() or '..' in Path(name).parts or '\\' in name:
                raise WorkspaceError('需求文件路径无效。')
            file = repo / name
            if (file.exists() and not file.is_file()) or file.is_symlink() or repo not in file.resolve().parents:
                raise WorkspaceError('审查文件不存在或越出工作区。')
        if git(repo, 'diff', '--cached', '--name-only'):
            raise WorkspaceError('已有暂存改动；先核对并提交，不能混入本次提交。')
        git(repo, '--literal-pathspecs', 'add', '--', *paths)
        if git(repo, 'diff', '--cached', '--name-only'):
            git(repo, 'commit', '-m', message)  # Hooks are honored.
        sha = git(repo, 'rev-parse', 'HEAD')
        git(repo, 'push', 'origin', f'{sha}:refs/heads/{ident["branch"]}')
        files = []
        for name in review_paths or ['.singularity/requirement.json']:
            if name.startswith(('-', ':')) or Path(name).is_absolute() or '..' in Path(name).parts or '\\' in name:
                raise WorkspaceError('审查文件路径无效。')
            result = await read_file(ident['role'], sha, name)
            if result.get('commit_sha') != sha or result.get('path') != name or 'content' not in result:
                raise WorkspaceError('平台未读回指定提交文件，审查输入尚未就绪。')
            local = subprocess.run(['git', '-C', str(repo), 'show', f'{sha}:{name}'], capture_output=True, check=True).stdout
            if local != result['content'].encode('utf-8'):
                raise WorkspaceError('平台读回内容与固定提交不符。')
            files.append({'path': name, 'sha256': hashlib.sha256(local).hexdigest()})
        receipt = {'status': 'review_input_ready', 'identity': ident, 'commit_sha': sha,
                   'base_sha': state['base_sha'], 'files': files, 'ai_review_started': False}
        receipt_id = hashlib.sha256(json.dumps(receipt, sort_keys=True).encode()).hexdigest()
        write_json(record.parent / 'reviews' / (receipt_id + '.json'), receipt)
        return receipt


async def run(args):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    root = Path(__file__).resolve().parents[3]
    if (root / '.mcp.json').exists():
        config = json.loads((root / '.mcp.json').read_text(encoding='utf-8'))
        server = config['mcpServers']['singularity_plane_acceptance']
    else:
        home = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex'))
        config_path = Path(os.environ.get('SINGULARITY_MCP_CONFIG', home / 'config.toml'))
        config = tomllib.loads(config_path.read_text(encoding='utf-8'))
        server = config['mcp_servers']['singularity_plane_acceptance']
        root = Path(server['cwd'])
    params = StdioServerParameters(command=server['command'], args=server['args'], cwd=str(root),
                                  env={**os.environ, **server.get('env', {})})
    found = project_binding.read(args.repo)
    if found['status'] != 'bound':
        raise WorkspaceError('先完成业务项目绑定。')
    binding = found['binding']
    # This adapter uses the existing Acceptance connection only; verify its endpoint.
    sys.path.insert(0, str(root / 'scripts'))
    from plane_mcp import load_connection
    if project_binding.endpoint(load_connection('plane_acceptance')['url']) != binding['instance_url']:
        raise WorkspaceError('MCP 实例与项目绑定不一致。')
    async with stdio_client(params) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()

            async def call(name, **values):
                result = await session.call_tool(name, values)
                if result.isError:
                    raise WorkspaceError('平台调用失败：' + name + '；核对仓库绑定、授权及连接。')
                data = result.structuredContent
                if data is None:
                    data = json.loads(next(x.text for x in result.content if x.type == 'text'))
                if data.get('status') in ('authorization_required', 'read_failed') or data.get('error'):
                    raise WorkspaceError('平台仓库未就绪；请在 Plane 检查授权与绑定。')
                return data

            project = await call('get_project', workspace=binding['workspace'], project_id=binding['project_id'])
            if project['id'] != binding['project_id']:
                raise WorkspaceError('项目身份不一致。')
            binding['project_identifier'] = project['identifier']
            binding['project_name'] = project['name']
            item = await call('get_work_item', workspace=binding['workspace'], project_ref=binding['project_id'], item_id=args.item)
            repository = await call('resolve_project_repository', workspace=binding['workspace'], project_ref=binding['project_id'], role=args.role)
            ident = identity(binding, item, repository, args.role)
            review_base = dict(workspace=binding['workspace'], project_id=binding['project_id'], item_id=args.item)
            review_state = None
            if args.role == 'documentation':
                review_state = await call('get_requirement_review', **review_base)
                existing = review_state.get('config')
                if existing:
                    if existing['repository_id'] != ident['repository_id']:
                        raise WorkspaceError('文档验收绑定与当前仓库不符，请在平台重新核对。')
                    ident['branch'] = existing['draft_branch']
                else:
                    if record_path(args.repo, ident).exists():
                        raise WorkspaceError('历史需求分支需先在平台登记草稿与采用分支映射，原记录保留。')
                    ident['branch'] = 'draft/' + ident['branch']
            if args.command == 'prepare':
                target_branch = ((review_state.get('config') or {}).get('adopted_branch')
                                 or f'{binding["project_identifier"]}-{item["sequence_id"]}') if args.role == 'documentation' else None
                return prepare(args.repo, args.destination, ident, binding, target_branch)

            if args.command == 'adopt':
                if args.role != 'documentation' or not review_state or not review_state.get('config'):
                    raise WorkspaceError('采用版本需要已登记的文档验收配置。')
                source = git(args.repo, 'rev-parse', 'HEAD')
                state = await call('get_requirement_review', **review_base, source_sha=source)
                run = next((r for r in state['results'] if r['source_sha'] == source), None)
                adoption = completed_adoption(state, source)
                if not adoption and (not run or run['status'] != 'completed' or run['result'].get('verdict') != 'passed'):
                    return {'status': 'review_required', 'source_sha': source, 'review': run,
                            'message': '请等待验收、修改后推送，或由本人在 Plane 明确人工豁免；不会自动豁免。'}
                target = state.get('target_sha')
                if not target:
                    raise WorkspaceError('无法核对采用分支当前版本。')
                if not adoption:
                    key = hashlib.sha256(f'{args.item}:{run["id"]}:{target}'.encode()).hexdigest()
                    adoption = await call('adopt_requirement_revision', **review_base, run_id=run['id'],
                                          target_sha=target, idempotency_key=key)
                for _ in range(30):
                    state = await call('get_requirement_review', **review_base, source_sha=source)
                    current = next((a for a in state.get('adoptions', []) if a['id'] == adoption['id']), adoption)
                    if current['status'] == 'completed':
                        merged = current.get('merged_sha') or source
                        if state.get('target_sha') != merged or state['config'].get('adopted_sha') != merged:
                            raise WorkspaceError('采用分支已变化，需重新核对固定输入。')
                        files = []
                        for path in args.review_path:
                            file = await call('read_bound_project_repository', workspace=binding['workspace'],
                                project_ref=binding['project_id'], role='documentation', operation='file', ref=merged, path=path)
                            if file.get('commit_sha') != merged:
                                raise WorkspaceError('采用后读回版本不一致。')
                            local = subprocess.check_output(['git', '-C', str(args.repo), 'show', f'{source}:{path}'])
                            if local.decode('utf-8') != file['content']:
                                raise WorkspaceError('采用后读回内容与本地固定版本不一致。')
                            files.append({'path': path, 'sha256': hashlib.sha256(file['content'].encode()).hexdigest()})
                        return {'status': 'prototype_input_ready', 'source_sha': merged, 'reviewed_source_sha': source,
                                'merge_request': current.get('merge_request'), 'adoption': current, 'files': files}
                    if current['status'] == 'failed':
                        return {'status': 'adoption_failed', 'adoption': current}
                    await asyncio.sleep(2)
                return {'status': 'adoption_pending', 'source_sha': source, 'adoption': adoption}

            async def read_file(role, sha, path):
                current = await call('resolve_project_repository', workspace=binding['workspace'], project_ref=binding['project_id'], role=role)
                if current['repository_id'] != ident['repository_id']:
                    raise WorkspaceError('提交期间平台仓库绑定已变化，保留已推送版本并重新核对。')
                return await call('read_bound_project_repository', workspace=binding['workspace'], project_ref=binding['project_id'], role=role, operation='file', ref=sha, path=path)
            if args.role == 'documentation' and not review_state.get('config'):
                roots = args.document_path or list(dict.fromkeys(
                    Path(p).parent.as_posix() if str(Path(p).parent) != '.' else p for p in args.review_path))
                await call('configure_requirement_review', **review_base, draft_branch=ident['branch'],
                    adopted_branch=f'{binding["project_identifier"]}-{item["sequence_id"]}', paths=roots, expected_revision=0)
            receipt = await submit(args.repo, ident, args.path, args.message, read_file, args.review_path)
            if args.role == 'documentation':
                state = await call('get_requirement_review', **review_base, source_sha=receipt['commit_sha'])
                receipt.update(status='pushed_review_pending', ai_review_started=bool(state.get('results')),
                               review=state.get('results', []), prototype_input_ready=False)
            return receipt


def failure_message(error):
    if isinstance(error, BaseExceptionGroup):
        return '; '.join(dict.fromkeys(failure_message(child) for child in error.exceptions))
    return str(error) if isinstance(error, WorkspaceError) else type(error).__name__


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('prepare', 'submit', 'adopt'):
        p = commands.add_parser(command)
        p.add_argument('--repo', required=True)
        p.add_argument('--item', required=True, help='Plane work item UUID')
        p.add_argument('--role', choices=('documentation', 'prototype'), required=True)
        if command == 'prepare':
            p.add_argument('--destination', required=True)
        elif command == 'submit':
            p.add_argument('--path', action='append', required=True)
            p.add_argument('--review-path', action='append', required=True, help='平台按固定 SHA 读回的 UTF-8 PRD 或原型入口文件，可重复')
            p.add_argument('--message', required=True)
            p.add_argument('--document-path', action='append', help='完整需求文档目录或文件；用于首次登记验收范围')
        else:
            p.add_argument('--review-path', action='append', required=True)
    try:
        print(json.dumps(asyncio.run(run(parser.parse_args())), ensure_ascii=False, indent=2))
    except Exception as error:
        print(json.dumps({'status': 'failed', 'message': failure_message(error)}, ensure_ascii=False))
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
