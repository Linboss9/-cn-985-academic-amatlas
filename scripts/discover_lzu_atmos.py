"""Offline discovery for LZU atmospheric-sciences directory links, candidates only."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit

ROOT = 'https://atmos.lzu.edu.cn/html/dqxy/lddqxy/shizitd/'
PATH = re.compile(r'/html/dqxy/lddqxy/shizitd/(yuanshi|jiaoshou)/\d+\.html\Z')
NAME = re.compile(r'[\u4e00-\u9fff]{2,5}\Z')

class Parser(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.anchor = None
        self.rows = {}
    def handle_starttag(self, tag, attrs):
        if tag != 'a':
            return
        self.anchor = None
        u = urlsplit(urljoin(self.base, dict(attrs).get('href', '')))
        m = PATH.fullmatch(u.path)
        if u.scheme == 'https' and u.netloc == 'atmos.lzu.edu.cn' and m and not u.query and not u.fragment:
            self.anchor = [u.geturl(), m.group(1), []]
    def handle_data(self, data):
        if self.anchor:
            self.anchor[2].append(data)
    def handle_endtag(self, tag):
        if tag != 'a' or self.anchor is None:
            return
        url, group, chunks = self.anchor
        self.anchor = None
        name = ''.join(''.join(chunks).split())
        if NAME.fullmatch(name):
            self.rows[(name,url)] = dict(name=name, profile_url=url, directory_group=group,
                roster_source=self.base, status='candidate_only', school_id='lzu')

def parse(html, group):
    if group not in ('yuanshi','jiaoshou'):
        raise ValueError('Unknown directory group')
    parser = Parser(ROOT+group+'/index.html')
    parser.feed(html)
    rows = [r for r in parser.rows.values() if r['directory_group']==group]
    if not rows:
        raise ValueError('No candidates found; verify access and layout')
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('group',choices=('yuanshi','jiaoshou'))
    p.add_argument('--html',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    rows=parse(a.html.read_text(encoding='utf-8-sig'),a.group)
    a.output.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    print(len(rows))
if __name__=='__main__':
    main()
