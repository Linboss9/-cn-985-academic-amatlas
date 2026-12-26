"""Offline parser for public NPU leader and academician roster HTML snapshots."""
import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

LEADERS = 'https://www.nwpu.edu.cn/xxgk/ld.htm'
HONORS = 'https://renshi.nwpu.edu.cn/new/szdw/lyys.htm'
NAME = re.compile(r'[\u4e00-\u9fff]{2,5}\Z')

class Parser(HTMLParser):
    def __init__(self, kind):
        super().__init__(convert_charrefs=True)
        self.kind = kind
        self.role = ''
        self.post = False
        self.anchor = None
        self.rows = {}
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.kind == 'leaders' and tag == 'div' and 'leader-post' in a.get('class','').split():
            self.role = ''; self.post = True
        if tag != 'a': return
        base = LEADERS if self.kind == 'leaders' else HONORS
        href = a.get('href','')
        u = urlsplit(urljoin(base,href))
        if u.scheme != 'https' or u.netloc != urlsplit(base).netloc: return
        if self.kind == 'leaders':
            if not self.role or (u.path != '/leader_cont.jsp' and not re.fullmatch(r'/info/\d+/\d+\.htm',u.path) and href != '#'): return
            group = 'leader'
        else:
            m = re.fullmatch(r'/info/(1504|1545|1505)/\d+\.htm',u.path)
            if not m: return
            group = m.group(1) # template group, not employment status
        self.anchor = {'text':[],'url':u.geturl() if href != '#' else None,'group':group,'role':''.join(self.role.split())}
    def handle_data(self, data):
        if self.post:self.role += data
        if self.anchor:self.anchor['text'].append(data)
    def handle_endtag(self, tag):
        if tag == 'div' and self.post:self.post=False
        if tag != 'a' or not self.anchor:return
        a,self.anchor=self.anchor,None
        name=''.join(''.join(a['text']).split())
        if not NAME.fullmatch(name):return
        row=self.rows.setdefault(name,{'name':name,'school_id':'nwpu','status':'candidate_only','roster_source': LEADERS if self.kind=='leaders' else HONORS,'entries':[]})
        evidence={'profile_url':a['url'],'roster_group':a['group']}
        if self.kind=='leaders':evidence['listed_role']=a['role']
        if evidence not in row['entries']:row['entries'].append(evidence)

def parse(html,kind):
    if kind not in ('leaders','honors'):raise ValueError('Unknown roster')
    if '该资源仅供校园网用户' in html:raise ValueError('Restricted')
    p=Parser(kind);p.feed(html)
    if not p.rows:raise ValueError('No roster candidates')
    return list(p.rows.values())

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('kind',choices=('leaders','honors'));p.add_argument('--html',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    rows=parse(args.html.read_text(encoding='utf-8-sig'),args.kind)
    args.output.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');print(len(rows))
if __name__=='__main__':main()
