#!/usr/bin/env python3
import argparse
from datetime import date
import difflib
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
import tempfile
from unicodedata import normalize
from urllib.parse import quote, unquote


class NavigationError(Exception):
    pass


def checked_path(root, relative):
    if not isinstance(relative, str) or relative.startswith('/') or '\\' in relative or re.search(r'[\x00-\x1f\x7f]', relative):
        raise NavigationError('目录必须为安全的仓库相对路径 / Invalid repository-relative path')
    parts = PurePosixPath(relative).parts
    if any(part == '..' or part.lower() == '.git' for part in parts):
        raise NavigationError('目录不能越界或访问 .git / Unsafe path')
    path = root
    for part in parts:
        parent = path
        path = parent / part
        if path.is_symlink():
            raise NavigationError('不处理符号链接路径 / Symlink paths are not supported')
        if path.exists() and not any(normalize('NFC', name) == normalize('NFC', part) for name in os.listdir(parent)):
            raise NavigationError('请按仓库实际大小写填写路径 / Check the exact path and case: ' + relative)
    if path.exists() and not (path.is_dir() or path.is_file()):
        raise NavigationError('不支持的文件类型 / Unsupported file type')
    return path


def git(root, *args):
    result = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True, check=False)
    if result.returncode:
        raise NavigationError('无法核对本地 Git 仓库或分支 / Cannot verify local Git repository or branch')
    return result.stdout.strip()


def repository_identity(value):
    match = re.fullmatch(r'(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([\w.-]+/[\w.-]+?)(?:\.git)?/?', value)
    return match.group(1).lower() if match else None


def verify_repository(root, target):
    if Path(git(root, 'rev-parse', '--show-toplevel')).resolve() != root:
        raise NavigationError('--repository 必须是仓库根目录 / Use the repository root')
    expected = repository_identity(target.get('repository', ''))
    if not expected or repository_identity(git(root, 'remote', 'get-url', 'origin')) != expected:
        raise NavigationError('文章仓库不匹配 / Article repository mismatch')
    branch = git(root, 'symbolic-ref', '--short', 'HEAD')
    if target.get('commit_type') == 'branch' and branch != target.get('base_branch'):
        raise NavigationError('当前分支不是配置的基础分支 / Wrong base branch; confirm before switching')
    if target.get('commit_type') not in ('branch', 'pull_request'):
        raise NavigationError('未知提交方式 / Unknown publishing mode')


# Match the first direct link like Connector. Keep titles and comments in the raw line.
LINK = re.compile(
    r'([ \t]*)((?:[*+-]|\d+\.)[ \t]+\[((?:\\.|[^\[\]\\]|\[[^\[\]]*\](?!\())+)\]\(\s*)'
    r"""(<[^<>]+>|[^()]+?)((?:[ \t]+(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'))?"""
    r'\s*(?<!\\)\).*)')
LEGACY_LINK = re.compile(r'^( *)((?:[*+-]|\d+\.))\s+\[(.+)\]\((.+)\)\s*$')


def valid_destination(link):
    if link.startswith('<') and link.endswith('>'):
        return not re.search(r'[<>\r\n]', link[1:-1])
    # Older Connector summaries contain unencoded spaces. A title after a
    # destination is separate Markdown syntax and cannot be treated as a path.
    if re.search(r"""\s+("[^"]*"|'[^']*'|\([^)]*\))$""", link):
        return False
    depth = 0
    for token in re.findall(r'\\.|.', link):
        if token == '(':
            depth += 1
        elif token == ')':
            depth -= 1
        elif len(token) == 1 and (token in '<>\r\n\t'):
            return False
        if depth < 0:
            return False
    return depth == 0


def node(line):
    body = line.partition('<!--')[0]
    match = LINK.fullmatch(body) or LEGACY_LINK.fullmatch(body)
    if not match:
        if re.match(r'^\s*(?:[*+-]|\d+\.)\s+\[', line):
            raise NavigationError('无法解析目录链接，请先整理该行 / Unsupported navigation link; simplify it first')
        group = re.match(r'^( *)(?:[*+-]|\d+\.)\s+', line)
        return {'raw': line, 'indent': len(group[1])} if group else {'raw': line}
    if not valid_destination(match[4]):
        raise NavigationError('无法解析目录链接，请先整理该行 / Unsupported navigation link; simplify it first')
    return {'raw': line, 'indent': len(match[1]), 'title': match[3], 'link': match[4]}


def navigation_nodes(text):
    nodes = []
    comment = False
    fence = None
    for line in text.splitlines():
        if fence:
            nodes.append({'raw': line, 'ignored': True})
            if re.fullmatch(r' *' + re.escape(fence[0]) + '{' + str(len(fence)) + r',}[ \t]*', line):
                fence = None
            continue
        if comment or '<!--' in line:
            # A complete note after a list item belongs to that item.
            content = line
            if not comment:
                prefix, content = line.split('<!--', 1)
                if prefix.strip() and content.rstrip().endswith('-->') and content.count('-->') == 1:
                    nodes.append(node(line))
                    continue
                if prefix.strip():
                    raise NavigationError('请将目录注释放在独立行 / Put navigation comments on separate lines')
                comment = True
            if '-->' in content:
                if content.split('-->', 1)[1].strip():
                    raise NavigationError('请将目录注释放在独立行 / Put navigation comments on separate lines')
                comment = False
            nodes.append({'raw': line, 'ignored': True})
            continue
        opening = re.match(r'^ *(\x60{3,}|~{3,})', line)
        if opening:
            fence = opening[1]
            nodes.append({'raw': line, 'ignored': True})
        else:
            nodes.append(node(line))
    if comment or fence:
        raise NavigationError('目录注释或代码块未闭合，请先修正 / Close navigation comment or code block first')
    return nodes


def escaped(title):
    return title.replace('\\', '\\\\').replace('[', '\\[').replace(']', '\\]')


def entry(title, link, indent):
    return node(' ' * indent + '* [' + escaped(title) + '](' + link + ')')


def local_link(item, *, article=False):
    link = item.get('link', '').strip('<>')
    link = re.sub(r'\\([\\()])', r'\1', link)
    if not link or re.match(r'[a-zA-Z][\w+.-]*:', link) or link.startswith(('//', '#')):
        return None
    if article:
        link = link.partition('#')[0]
    return posixpath.normpath(unquote(link).lstrip('/'))


def position_of(nodes, target):
    # Equal labels and links in different sections are distinct occurrences.
    return next(i for i, item in enumerate(nodes) if item is target)


def find(nodes, link, parent=None):
    destination = posixpath.normpath(unquote(link))
    matches = [item for item in nodes if local_link(item) == destination]
    if matches and parent is not None:
        children = nodes[position_of(nodes, parent) + 1:subtree_end(nodes, parent)]
        indent = child_indent(nodes, parent)
        matches = [item for item in children if item.get('indent') == indent and local_link(item) == destination]
        if not matches:
            raise NavigationError('导航入口不在目标栏目下 / Navigation entry outside target category')
    elif matches:
        indent = min(item['indent'] for item in matches)
        matches = [item for item in matches if item['indent'] == indent]
    if len(matches) > 1:
        raise NavigationError('导航存在重复目标，请先处理 / Duplicate navigation destinations')
    return matches[0] if matches else None


def subtree_end(nodes, parent):
    start = position_of(nodes, parent) + 1
    for index in range(start, len(nodes)):
        item = nodes[index]
        if 'indent' in item:
            if item['indent'] <= parent['indent']:
                return index
        elif not item.get('ignored') and item['raw'].lstrip().startswith('#'):
            return index
    return len(nodes)


def child_indent(nodes, parent):
    children = nodes[position_of(nodes, parent) + 1:subtree_end(nodes, parent)]
    return next((item['indent'] for item in children if 'indent' in item), parent['indent'] + 2)


def leaf_children(nodes, parent):
    children = nodes[position_of(nodes, parent) + 1:subtree_end(nodes, parent)]
    indent = child_indent(nodes, parent)
    if any(not item.get('ignored') and item['raw'].strip() and ('link' not in item or item['indent'] != indent) for item in children):
        raise NavigationError('该栏目不是简单文章列表，未修改导航 / Unsupported nested navigation')
    return [item for item in children if 'link' in item]


def publication_paths(root, target):
    if not target.get('available'):
        raise NavigationError('网站输出配置不完整，请重新下载技能 / Incomplete output configuration')
    site_root = checked_path(root, target['site_root'])
    summary = checked_path(root, target['summary_path'])
    if summary != site_root / 'SUMMARY.md' or not summary.is_file():
        raise NavigationError('未找到本站 SUMMARY.md / Site SUMMARY.md not found')
    article_dir = checked_path(root, target['article_dir'])
    navigation_dir = checked_path(root, target['navigation_dir'])
    language = target.get('layout_language')
    if language:
        layout_file = checked_path(root, 'site-layout.json')
        if not layout_file.is_file():
            layout_file = checked_path(root, 'seenical.json')
        layout = json.loads(layout_file.read_text(encoding='utf-8')) if layout_file.is_file() else {}
        languages = layout.get('languages', {})
        if site_root != root or languages:
            if languages.get(language, {}).get('source_dir') != target['site_root']:
                raise NavigationError('站点语言目录尚未就绪，请同步站点后重新下载技能 / Site language directory is not ready')
            for folder in (article_dir, navigation_dir):
                parts = folder.relative_to(site_root).parts
                if language == layout.get('legacy_root_language') and parts and parts[0] in languages:
                    raise NavigationError(f'/{parts[0]}/ 是站点语言保留目录，请更换目录 / Reserved site language directory')
    return site_root, summary, article_dir, navigation_dir


def plan_navigation(root, target, articles):
    site_root, summary, article_dir, navigation_dir = publication_paths(root, target)
    limit = target['max_latest_num']
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise NavigationError('最新文章数量无效 / Invalid latest article limit')
    original = summary.read_bytes()
    text = original.decode('utf-8')
    newline = '\r\n' if '\r\n' in text else '\n'
    nodes = navigation_nodes(text)
    additions = {}

    def relative(path):
        link = posixpath.relpath(path.relative_to(root).as_posix(), target['site_root'] or '.')
        # Legacy GitBook resolves Chinese and spaces literally. Keep escaping delimiters.
        return quote(link, safe='/.-_') if re.search(r'[()#?<>%]', link) else link

    def readme(path, title):
        checked_path(root, path.relative_to(root).as_posix())
        if path.exists():
            if not path.is_file():
                raise NavigationError('栏目 README 不是文件 / Invalid section README')
        else:
            additions[path] = ('# ' + title + '\n').encode('utf-8')

    # A file may be linked from several sections or only through heading anchors.
    # Preserve all authored labels and positions. Only add previously unlisted files.
    listed = {local_link(item, article=True) for item in nodes}
    pending = []
    for value in articles:
        path = checked_path(root, value)
        if path == summary or path.name.lower() == 'readme.md' or article_dir not in path.parents or path.suffix.lower() != '.md' or not path.is_file():
            raise NavigationError('文章必须是指定文章目录内已有的 .md 文件 / Invalid article path')
        link = relative(path)
        source = unquote(link)
        if source in listed:
            continue
        listed.add(source)
        body = path.read_text(encoding='utf-8')
        if body.startswith('---\n') or body.startswith('---\r\n'):
            front = re.match(r'\A---\r?\n.*?\r?\n---\r?\n', body, re.S)
            if not front:
                raise NavigationError('文章 front matter 未闭合 / Unclosed front matter')
            body = body[front.end():]
        # Do not mistake an example inside a fenced code block for the article title.
        body = re.sub(r'^(\x60{3,}|~{3,}).*?^\1[^\n]*$', '', body, flags=re.M | re.S)
        title = re.search(r'^#[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$', body, re.M)
        if not title:
            raise NavigationError('文章缺少一级标题 / Article needs an H1 title')
        title = title[1].strip()
        pending.append((title, link))

    if pending:
        parent_path = navigation_dir / 'README.md'
        parent_link = relative(parent_path)
        parent = find(nodes, parent_link)
        if not parent:
            parent = entry(navigation_dir.name or 'Articles', parent_link, 0)
            nodes.extend([node(''), parent])
        readme(parent_path, navigation_dir.name or 'Articles')
        latest_path = navigation_dir / 'latest/README.md'
        latest_link = relative(latest_path)
        latest_title = 'Latest' if target.get('layout_language') == 'en' else '最新'
        latest = find(nodes, latest_link, parent)
        if not latest:
            latest = entry(latest_title, latest_link, child_indent(nodes, parent))
            nodes.insert(position_of(nodes, parent) + 1, latest)
        readme(latest_path, latest_title)
        leaf_children(nodes, latest)
        position = position_of(nodes, latest) + 1
        indent = child_indent(nodes, latest)
        nodes[position:position] = [entry(title, link, indent) for title, link in pending]
        overflow = leaf_children(nodes, latest)[limit:]
        if overflow:
            # Match the server's batch archive rule: first date in displaced links, else today.
            dates = [re.search(r'(?<!\d)(\d{8})(?!\d)', item['link']) for item in overflow]
            day = next((match[1] for match in dates if match), date.today().strftime('%Y%m%d'))
            archive_path = navigation_dir / day / 'README.md'
            archive_link = relative(archive_path)
            archive = find(nodes, archive_link, parent)
            if archive:
                leaf_children(nodes, archive)
            # The same link and title may appear in an earlier, unrelated section.
            displaced = {id(item) for item in overflow}
            nodes = [item for item in nodes if id(item) not in displaced]
            if not archive:
                archive = entry(day, archive_link, latest['indent'])
                nodes.insert(subtree_end(nodes, latest), archive)
            readme(archive_path, day)
            position = position_of(nodes, archive) + 1
            indent = child_indent(nodes, archive)
            nodes[position:position] = [node(' ' * indent + item['raw'].lstrip()) for item in overflow]

    if not pending:
        return summary, original, original, {}
    updated = newline.join(item['raw'] for item in nodes)
    if text.endswith(('\n', '\r')):
        updated += newline
    return summary, original, updated.encode('utf-8'), additions


def apply_plan(summary, original, updated, additions):
    if summary.read_bytes() != original:
        raise NavigationError('导航已改变，请重新预览 / Navigation changed; preview again')
    if any(path.exists() for path in additions):
        raise NavigationError('栏目文件已存在，请重新预览 / Section file appeared; preview again')
    for path, data in additions.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as output:
            output.write(data)
    if updated != original:
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=summary.parent, delete=False) as output:
                temporary = output.name
                output.write(updated)
            os.chmod(temporary, summary.stat().st_mode & 0o777)
            os.replace(temporary, summary)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)


def main():
    parser = argparse.ArgumentParser(description='Preview/update local GitBook navigation; no network, commit or push.')
    parser.add_argument('--repository', required=True)
    parser.add_argument('--site-id', required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check-target', action='store_true', help='Check output paths before writing an article')
    action.add_argument('--article', action='append', help='Repository-relative Markdown path; repeat for multiple articles')
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    try:
        config = json.loads((Path(__file__).resolve().parent.parent / 'references/output-config.json').read_text(encoding='utf-8'))
        targets = [item for item in config['targets'] if item['site_id'] == args.site_id]
        if config.get('schema_version') != 1 or len(targets) != 1:
            raise NavigationError('请选择技能配置中的唯一站点 / Select a configured site')
        root = Path(args.repository).expanduser().resolve(strict=True)
        verify_repository(root, targets[0])
        if args.check_target:
            publication_paths(root, targets[0])
            print('文章目录和导航目录可用 / Publication directories are ready')
            return 0
        summary, original, updated, additions = plan_navigation(root, targets[0], args.article)
        print(''.join(difflib.unified_diff(original.decode('utf-8').splitlines(True), updated.decode('utf-8').splitlines(True), fromfile='SUMMARY.md (before)', tofile='SUMMARY.md (after)')))
        for path in additions:
            print('Create: ' + str(path.relative_to(root)))
        if args.apply:
            apply_plan(summary, original, updated, additions)
            print('导航已保存，尚未提交或发布 / Navigation saved locally; not committed or published')
        else:
            print('仅预览；核对后加 --apply / Preview only; add --apply after checking')
        return 0
    except (NavigationError, OSError, ValueError, KeyError, TypeError):
        # File contents, subprocess output and credentials are never dumped on failure.
        error = sys.exc_info()[1]
        print(str(error) if isinstance(error, NavigationError) else '无法处理配置或文件，请检查路径、格式和权限 / Cannot process configuration or files; check paths, format and permissions', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
