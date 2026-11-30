"""Local project identity storage; remote lookup stays in authenticated MCP tools."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit, urlunsplit
from uuid import UUID

CONFIG = '.singularity/project.json'
PROMPT = '当前目录尚未绑定 Singularity 项目，请输入项目名称搜索，或粘贴项目链接。'


def endpoint(value):
    url = urlsplit(value)
    if url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError('实例地址必须是无凭据、查询参数或片段的 HTTP(S) 地址。')
    # Access port to validate malformed input; normalize the default port.
    port = url.port
    host = url.hostname.lower()
    if ':' in host:
        host = '[' + host + ']'
    if port and (url.scheme, port) not in [('http', 80), ('https', 443)]:
        host += ':' + str(port)
    return urlunsplit((url.scheme, host, url.path.rstrip('/'), '', ''))


def validate(data):
    allowed = {'schema_version', 'mcp_server', 'instance_url', 'workspace', 'workspace_id', 'project_id', 'project_name', 'project_identifier'}
    if not isinstance(data, dict) or set(data) - allowed or data.get('schema_version') != 1:
        raise ValueError('项目绑定格式无效；仅接受版本 1 的项目身份字段。')
    result = dict(data)
    for key in ('mcp_server', 'instance_url', 'workspace', 'project_id', 'project_name', 'project_identifier'):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError('项目绑定缺少字段：' + key)
    if not re.fullmatch(r'[\w-]+', data['workspace']):
        raise ValueError('workspace 必须是工作空间 slug。')
    result['instance_url'] = endpoint(data['instance_url'])
    result['project_id'] = str(UUID(data['project_id']))
    if 'workspace_id' in data:
        result['workspace_id'] = str(UUID(data['workspace_id']))
    return result


def locate(cwd):
    current = Path(cwd).resolve(strict=True)
    if not current.is_dir():
        raise ValueError('工作目录必须是文件夹。')
    probe = subprocess.run(['git', '-C', str(current), 'rev-parse', '--show-toplevel'], capture_output=True, text=True, encoding='utf-8')
    root = Path(probe.stdout.strip()).resolve() if probe.returncode == 0 else current
    if current != root and root not in current.parents:
        raise ValueError('Git 根目录不包含当前目录。')
    cursor = current
    while True:
        config = cursor / CONFIG
        if config.exists() or config.is_symlink():
            return config, root
        if cursor == root:
            return root / CONFIG, root
        cursor = cursor.parent


def read(cwd, initializing=False):
    config, root = locate(cwd)
    if not config.exists():
        if config.is_symlink():
            raise ValueError('项目绑定文件链接失效。')
        result = {'status': 'unbound', 'config_path': str(config), 'root': str(root)}
        if initializing:
            result['next'] = 'list_account_projects'
        else:
            result['prompt'] = PROMPT
        return result
    binding = validate(json.loads(config.read_text(encoding='utf-8-sig')))
    return {'status': 'bound', 'config_path': str(config), 'root': str(root), 'binding': binding, 'verification': 'required'}


def identity(binding):
    return tuple(binding[key] for key in ('instance_url', 'workspace', 'project_id'))


def save(cwd, selection, replace=False):
    binding = validate(selection)
    found = read(cwd)
    if found['status'] == 'bound' and identity(found['binding']) != identity(binding) and not replace:
        raise ValueError('已有其他项目绑定；仅在用户明确选择切换后使用 --replace。')
    config = Path(found['config_path'])
    # Never write outside the chosen directory through a config symlink/junction.
    if config.resolve() != config.absolute():
        raise ValueError('不能通过符号链接或目录联接写入项目绑定。')
    config.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.project-', suffix='.tmp', dir=config.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(binding, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        os.replace(temporary, config)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return {'status': 'saved', 'config_path': str(config), 'binding': binding}


def parse_link(value):
    url = urlsplit(value)
    origin = endpoint(urlunsplit((url.scheme, url.netloc, '', '', '')))
    parts = [unquote(part) for part in url.path.strip('/').split('/')]
    if len(parts) >= 3 and parts[1] == 'projects':
        return {'web_origin': origin, 'workspace': parts[0], 'project_id': str(UUID(parts[2])), 'verification': 'required'}
    if len(parts) == 3 and parts[1] == 'browse':
        match = re.fullmatch(r'(.+)-([1-9][0-9]*)', parts[2])
        if match:
            return {'web_origin': origin, 'workspace': parts[0], 'project_identifier': match[1], 'sequence_id': int(match[2]), 'verification': 'required'}
    raise ValueError('无法识别此项目链接；请粘贴 Plane 项目/工作项链接，或输入项目名称搜索。')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    lookup = commands.add_parser('read')
    lookup.add_argument('--cwd', required=True)
    lookup.add_argument('--initializing', action='store_true', help='首次初始化时按账号查询项目')
    write = commands.add_parser('save')
    write.add_argument('--cwd', required=True)
    write.add_argument('--selection', type=Path, required=True, help='MCP 核实且用户选中的项目身份 JSON；不含凭据')
    write.add_argument('--replace', action='store_true')
    link = commands.add_parser('parse-link')
    link.add_argument('--url', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'read':
            result = read(args.cwd, args.initializing)
        elif args.command == 'save':
            result = save(args.cwd, json.loads(args.selection.read_text(encoding='utf-8-sig')), args.replace)
        else:
            result = parse_link(args.url)
    except (ValueError, OSError) as error:
        # Do not echo supplied URLs or file content (they may contain credentials).
        print(json.dumps({'status': 'error', 'error_type': type(error).__name__, 'message': '绑定读取/写入或链接解析失败；保留原绑定，检查路径、JSON 身份字段及链接格式。'}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
