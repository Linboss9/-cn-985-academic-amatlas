"""Discover public faculty profile links from a single official TJU roster.
No profile downloads, no emails or other personal fields, no candidate publishing.
"""
import argparse
import datetime
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser

ROSTER = "https://science.tju.edu.cn/szdw/wlx.htm"
USER_AGENT = "AcademicAtlasRoster/1.0 (public academic roster research)"
# Explicitly scope to chair professors, professors/researchers, associate professors/researchers,
# and lecturers. Support staff and postdocs are not covered in this pilot.
ROLE = {"1129":"讲席教授","1130":"教授/研究员","1131":"副教授/副研究员","1132":"讲师"}
PROFILE = re.compile(r"/info/(1129|1130|1131|1132)/(\d+)\.htm\Z")


class RosterParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchor=None
        self.rows=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            self.anchor=[dict(attrs).get("href",""),[]]
    def handle_data(self,data):
        if self.anchor:
            self.anchor[1].append(data)
    def handle_endtag(self,tag):
        if tag=="a" and self.anchor:
            href,parts=self.anchor
            self.anchor=None
            name=" ".join(" ".join(parts).split())
            u=urljoin(ROSTER,href)
            q=urlsplit(u)
            m=PROFILE.fullmatch(q.path)
            if q.scheme=="https" and q.netloc=="science.tju.edu.cn" and m and name and len(name)<=80 and "@" not in name:
                self.rows.append({"name":name,"school_id":"tju","department":"理学院物理系",
                    "listed_role":ROLE[m[1]],"profile_url":u,"roster_source":ROSTER,
                    "status":"candidate_only"})
def parse(html):
    if "请在校园网环境下访问" in html or "验证码" in html:
        raise ValueError("Access restricted; do not bypass")
    parser=RosterParser();parser.feed(html)
    rows={}
    for r in parser.rows:
        u=r["profile_url"]
        if u in rows and rows[u]!=r:raise ValueError("Conflicting names for one URL")
        rows[u]=r
    if not rows:raise ValueError("No matching links; inspect template")
    return list(rows.values())

def fetch():
    robots="https://science.tju.edu.cn/robots.txt"
    def get(u):
        with urlopen(Request(u,headers={"User-Agent":USER_AGENT}),timeout=20) as res:
            if urlsplit(res.url).netloc!="science.tju.edu.cn":raise ValueError("Unexpected redirect")
            data=res.read(2_000_001)
            if len(data)>2_000_000:raise ValueError("Unexpected large response")
            return data.decode("utf-8-sig")
    try:
        raw=get(robots)
    except HTTPError as e:
        if e.code!=404:raise
    else:
        if "<html" in raw.lower():raise ValueError("Unexpected robots response")
        rp=RobotFileParser();rp.parse(raw.splitlines())
        if not rp.can_fetch(USER_AGENT,ROSTER):raise ValueError("Disallowed by robots")
    return get(ROSTER)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--html",type=Path,help="Locally saved authorized roster HTML instead of request")
    p.add_argument("--output",type=Path,required=True,help="Local candidate JSON; never store in public data")
    args=p.parse_args()
    raw=args.html.read_text(encoding="utf-8-sig") if args.html else fetch()
    rows=parse(raw)
    out={"status":"candidate_only","retrieved_at":datetime.date.today().isoformat(),"roster_source":ROSTER,"records":rows}
    args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":"candidate_only","discovered":len(rows)},ensure_ascii=False))
if __name__=="__main__":
    main()
