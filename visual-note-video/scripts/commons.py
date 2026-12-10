"""从 Wikimedia Commons 抓授权图片（默认只取 CC0 / CC BY / 公有领域）。
用法：
  python3 scripts/commons.py "关键词" 3 assets/ --prefix 01
输出：下载的文件路径 + 每张的标题/作者/许可（直接抄进 CREDITS.md）。
"""
import json, os, sys, urllib.parse, urllib.request

API = 'https://commons.wikimedia.org/w/api.php'
UA = {'User-Agent': 'visual-note-video/1.0 (film production; contact: local)'}
OK = ('cc0', 'public domain', 'cc by 4.0', 'cc by 3.0', 'cc by 2.0', 'cc by-sa 4.0', 'pd')

def api(params):
    params.update({'format': 'json', 'formatversion': '2'})
    req = urllib.request.Request(API + '?' + urllib.parse.urlencode(params), headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def main():
    if len(sys.argv) < 3:
        sys.exit('用法: python3 commons.py "关键词" <张数> [输出目录] [--prefix 01]')
    q, n = sys.argv[1], int(sys.argv[2])
    out = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith('--') else 'assets'
    prefix = 'img'
    if '--prefix' in sys.argv:
        prefix = sys.argv[sys.argv.index('--prefix') + 1]
    os.makedirs(out, exist_ok=True)
    res = api({'action': 'query', 'generator': 'search', 'gsrsearch': q + ' filetype:bitmap',
               'gsrnamespace': 6, 'gsrlimit': n * 3, 'prop': 'imageinfo',
               'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': 1600})
    pages = res.get('query', {}).get('pages', [])
    got = 0
    for p in pages:
        if got >= n:
            break
        ii = (p.get('imageinfo') or [{}])[0]
        meta = ii.get('extmetadata', {})
        lic = (meta.get('LicenseShortName', {}) or {}).get('value', '')
        if not any(k in lic.lower() for k in OK):
            continue
        if ii.get('mime') not in ('image/jpeg', 'image/png'):
            continue
        if (ii.get('width') or 0) < 1200:
            continue
        url = ii.get('thumburl') or ii.get('url')
        got += 1
        path = os.path.join(out, f'{prefix}_{got}.jpg')
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r, open(path, 'wb') as f:
                f.write(r.read())
        except Exception as e:
            print('下载失败:', url, e); got -= 1; continue
        artist = (meta.get('Artist', {}) or {}).get('value', '')
        artist = artist.replace('<', ' <').split('<')[0].strip() or 'unknown'
        print(f'{path}\t{p.get("title")}\t{artist}\t{lic}\t{ii.get("descriptionurl", "")}')

if __name__ == '__main__':
    main()
