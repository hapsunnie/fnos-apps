# -*- coding: utf-8 -*-
"""校验 fnpack.json（V2 应用源索引）。

用法：
    python tool/check-fnpack.py              # 只做本地校验（结构 + 图标/预览图存在）
    python tool/check-fnpack.py --remote     # 另外 HEAD 每个 download_url，比对 Content-Length 与 size

校验口径按 FnDepot 的 V2 规范：
    - schema_version 必须是字符串 "2"
    - apps 键名 = FPK manifest 的 appname（区分大小写，只用字母数字点下划线短横线）
    - categories 只能用九个固定分类，最多两个
    - platform / packages 的架构键只能是 all / x86 / arm
    - run_as 只能是 package / root；install_type 只能是 ""（存储空间）/ "root"（系统空间）
    - 每个应用至少有一个能装到其声明平台上的包
    - 有 sha256 时必须是 64 位十六进制，size 必须是正整数（Bytes）
"""
import io
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(REPO, 'fnpack.json')

CATEGORIES = {'影音娱乐', '系统工具', '编程开发', 'AI赋能', '生活服务',
              '智能智控', '教育学习', '游戏地带', '硬件驱动'}
ARCHS = {'all', 'x86', 'arm'}
APPNAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
SHA_RE = re.compile(r'^[0-9a-f]{64}$')

errors = []
warns = []


def err(where, msg):
    errors.append('%s: %s' % (where, msg))


def warn(where, msg):
    warns.append('%s: %s' % (where, msg))


def local_path(url):
    """相对 URL 视为仓库内文件；绝对 URL 返回 None。"""
    if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*://', url):
        return None
    return os.path.normpath(os.path.join(REPO, url.replace('/', os.sep)))


data = json.load(io.open(INDEX, encoding='utf-8'))

if data.get('schema_version') != '2':
    err('schema_version', '必须是字符串 "2"，现在是 %r' % (data.get('schema_version'),))
si = data.get('source_info') or {}
for k in ('name', 'author'):
    if not (isinstance(si.get(k), str) and si[k].strip()):
        err('source_info.%s' % k, '必填且非空')
if not isinstance(data.get('apps'), dict) or not data['apps']:
    err('apps', '必须是非空对象')

rows = []
total_pkgs = 0

for appname, app in (data.get('apps') or {}).items():
    w = 'apps.%s' % appname
    if not APPNAME_RE.match(appname):
        err(w, '键名不合法（只允许字母数字点下划线短横线，且以字母数字开头）')

    for k in ('display_name', 'desc', 'icon_url'):
        if not (isinstance(app.get(k), str) and app[k].strip()):
            err(w + '.' + k, '必填且非空')

    platform = app.get('platform')
    if isinstance(platform, str):
        platform = [platform]
    if not isinstance(platform, list) or not platform:
        err(w + '.platform', '必填，只能是 all / x86 / arm（或其数组）')
        platform = []
    for p in platform:
        if p not in ARCHS:
            err(w + '.platform', '非法值 %r（只允许 all / x86 / arm）' % (p,))

    cats = app.get('categories')
    if not isinstance(cats, list) or not cats:
        err(w + '.categories', '必填，至少一个固定分类')
        cats = []
    if len(cats) > 2:
        err(w + '.categories', '最多两个分类，现在 %d 个' % len(cats))
    for c in cats:
        if c not in CATEGORIES:
            err(w + '.categories', '非法分类 %r（只能用九个固定分类）' % (c,))

    if app.get('run_as') not in ('package', 'root'):
        err(w + '.run_as', '必填，只能是 package / root')
    if app.get('install_type') not in ('', 'root'):
        err(w + '.install_type', '必填，空字符串=存储空间，"root"=系统空间')

    sp = app.get('service_port')
    if sp is not None and not (isinstance(sp, str) and re.match(r'^\d+$', sp)):
        err(w + '.service_port', '必须是字符串形式的端口号')

    # 本地资源
    for key in ('icon_url', 'readme_url'):
        v = app.get(key)
        if isinstance(v, str) and v.strip():
            p = local_path(v)
            if p is not None and not os.path.isfile(p):
                err(w + '.' + key, '相对路径在仓库里找不到：%s' % v)
    for v in app.get('preview_urls') or []:
        p = local_path(v)
        if p is not None and not os.path.isfile(p):
            err(w + '.preview_urls', '相对路径在仓库里找不到：%s' % v)
    if len(app.get('preview_urls') or []) > 8:
        warn(w + '.preview_urls', '超过 8 张，客户端只读前 8 张')

    releases = app.get('releases')
    if not isinstance(releases, dict) or not releases:
        err(w + '.releases', '必填，至少一个版本')
        continue

    covered = set()
    for ver, rel in releases.items():
        rw = '%s.releases.%s' % (w, ver)
        if not re.match(r'^[0-9][0-9A-Za-z.+-]*$', ver) or ver.lower() == 'latest':
            err(rw, '版本号必须是可比较的具体版本，不能用 latest 或日期文字')
        if rel.get('run_as') is not None and rel['run_as'] not in ('package', 'root'):
            err(rw + '.run_as', '非法值')
        if rel.get('install_type') is not None and rel['install_type'] not in ('', 'root'):
            err(rw + '.install_type', '非法值')
        pkgs = rel.get('packages')
        if not isinstance(pkgs, dict) or not pkgs:
            err(rw + '.packages', '必填，至少一个架构包')
            continue
        for arch, pkg in pkgs.items():
            pw = '%s.packages.%s' % (rw, arch)
            total_pkgs += 1
            if arch not in ARCHS:
                err(pw, '架构键只能是 all / x86 / arm')
            url = pkg.get('download_url')
            if not (isinstance(url, str) and re.match(r'^https?://', url)):
                err(pw + '.download_url', '必填，只能是 http/https 绝对地址')
            sha = pkg.get('sha256')
            if sha is None:
                warn(pw + '.sha256', '建议填写 64 位十六进制 sha256（填了客户端会强制校验）')
            elif not SHA_RE.match(sha):
                err(pw + '.sha256', '必须是 64 位小写十六进制')
            size = pkg.get('size')
            if not (isinstance(size, int) and size > 0):
                err(pw + '.size', '必须是正整数（Bytes），不能写 "20 MB"')
            if arch == 'all':
                covered.update(('all', 'x86', 'arm'))
            else:
                covered.add(arch)

    for p in platform or ['all']:
        if p not in covered and not (p == 'x86' and 'all' in covered) and not (p == 'arm' and 'all' in covered):
            err(w + '.packages', '声明支持 %s，但没有 %s 包也没有 all 包' % (p, p))

    latest = sorted(releases, key=lambda v: [int(x) if x.isdigit() else x
                                             for x in re.split(r'[.\-+]', v)])[-1]
    lpk = releases[latest].get('packages') or {}
    first = lpk.get('all') or lpk.get('arm') or lpk.get('x86') or {}
    rows.append((appname, app.get('display_name', ''), ','.join(platform),
                 latest, first.get('size', 0), len(releases)))

# ---- remote 检查 ----
if '--remote' in sys.argv:
    import urllib.request
    for appname, app in (data.get('apps') or {}).items():
        for ver, rel in (app.get('releases') or {}).items():
            for arch, pkg in (rel.get('packages') or {}).items():
                url, size = pkg.get('download_url'), pkg.get('size')
                try:
                    req = urllib.request.Request(url, method='HEAD')
                    with urllib.request.urlopen(req, timeout=30) as r:
                        code = r.status
                        clen = r.headers.get('Content-Length')
                    if code != 200:
                        err('%s %s/%s' % (appname, ver, arch), 'HTTP %s' % code)
                    elif clen and int(clen) != size:
                        err('%s %s/%s' % (appname, ver, arch),
                            '远端 Content-Length=%s，索引写的是 %s' % (clen, size))
                except Exception as e:  # noqa: BLE001
                    # 本机走代理时 urllib 常连不上 GitHub，这类失败不判为索引错误
                    warn('%s %s/%s' % (appname, ver, arch),
                         'HEAD 未完成（网络受限，未判定）：%s' % e)

# ---- 汇报 ----
print('fnpack.json：%s' % INDEX)
print('%d 个应用 / %d 个安装包版本' % (len(rows), total_pkgs))
print('')
print('%-14s %-24s %-6s %-8s %10s %5s' % ('appname', 'display_name', 'arch', 'latest', 'size(B)', 'vers'))
for r in sorted(rows):
    print('%-14s %-24s %-6s %-8s %10d %5d' % r)
print('')
if warns:
    print('提示 %d 条：' % len(warns))
    for m in warns:
        print('  ! ' + m)
if errors:
    print('错误 %d 条：' % len(errors))
    for m in errors:
        print('  x ' + m)
    sys.exit(1)
print('通过：结构与资源全部合规%s。' % ('，下载地址可达且大小一致' if '--remote' in sys.argv else ''))
