"""Extract candidate names and profile URLs from two public Nankai rosters."""
import argparse
import datetime
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

ROSTERS = {
    "leaders": "https://www.nankai.edu.cn/178/list.htm",
    "honors": "https://ace.nankai.edu.cn/szdw/jq.htm",
}
UA = "AcademicAtlasRoster/1.0 (public academic roster research)"
NAME = re.compile(r"[\u4e00-\u9fff]{2,5}\Z")

class Parser(HTMLParser):
    def __init__(self, kind):
        super().__init__(convert_charrefs=True)
        self.kind = kind
        self.row = None
        self.cell = None
        self.in_anchor = False
        self.rows = {}
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.kind == "leaders" and tag == "tr":
            self.row = {"cells": [], "links": []}
        elif self.kind == "honors" and tag == "li":
            self.row = {"names": [], "links": []}
        if self.row is None:
            return
        if self.kind == "leaders" and tag == "td":
            self.cell = []
        elif self.kind == "honors" and tag == "img":
            self.row["names"].append(a.get("alt", ""))
        elif tag == "a":
            self.row["links"].append(a.get("href", ""))
            self.in_anchor = True
        elif tag == "br" and self.cell is not None:
            self.cell.append(" ")
    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)
    def handle_endtag(self, tag):
        if tag == "td" and self.cell is not None and self.row is not None:
            self.row["cells"].append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "a":
            self.in_anchor = False
        if self.row is None or tag != ("tr" if self.kind == "leaders" else "li"):
            return
        row,self.row=self.row,None
        if self.kind == "leaders":
            if len(row["cells"]) != 2:
                return
            role,name=row["cells"]
            name="".join(name.split())
            if not any(x in role for x in ("党委","校长","纪委")):
                return
        else:
            names={n.strip() for n in row["names"] if NAME.fullmatch(n.strip())}
            if len(names)!=1:
                return
            name=names.pop()
            role=None
        if not NAME.fullmatch(name):return
        base=ROSTERS[self.kind]
        for href in row["links"]:
            url=urlsplit(urljoin(base,href))
            pattern=r"/[a-z]{2,8}/list\.htm" if self.kind=="leaders" else r"/szdw/jq/[a-z0-9]+\.htm"
            if url.scheme not in ("http","https") or url.netloc!=urlsplit(base).netloc or url.query or url.fragment or not re.fullmatch(pattern,url.path):
                continue
            # The leader roster itself uses legacy HTTP; retain the same official path over HTTPS.
            link=url._replace(scheme="https").geturl()
            record={"name":name,"school_id":"nku","profile_url":link,
                    "roster_source":base,"status":"candidate_only"}
            if role:record["listed_role"]=role
            if link in self.rows and self.rows[link]!=record:raise ValueError("Conflicting roster link")
            self.rows[link]=record

def parse(html,kind):
    if kind not in ROSTERS:raise ValueError("Unknown roster")
    if "请在校园网环境下访问" in html or "访问受限" in html:raise ValueError("Access restricted")
    p=Parser(kind);p.feed(html)
    if not p.rows:raise ValueError("No roster matches; inspect source template")
    return list(p.rows.values())

def get(url,host):
    with urlopen(Request(url,headers={"User-Agent":UA}),timeout=20) as r:
        if urlsplit(r.url).scheme!="https" or urlsplit(r.url).netloc!=host:raise ValueError("Unexpected redirect")
        data=r.read(2_000_001)
        if len(data)>2_000_000:raise ValueError("Oversized response")
        return data.decode("utf-8-sig")
def fetch(kind):
    url=ROSTERS[kind];host=urlsplit(url).netloc
    try:raw=get("https://"+host+"/robots.txt",host)
    except HTTPError as exc:
        if exc.code!=404:raise
    else:
        if "<html" in raw.lower():raise ValueError("Unexpected robots response")
        rules=RobotFileParser();rules.parse(raw.splitlines())
        if not rules.can_fetch(UA,url):raise ValueError("Disallowed by robots")
    return get(url,host)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=ROSTERS)
    p.add_argument("--html",type=Path)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    rows=parse(args.html.read_text(encoding="utf-8-sig") if args.html else fetch(args.kind),args.kind)
    args.output.write_text(json.dumps({"status":"candidate_only","retrieved_at":datetime.date.today().isoformat(),"records":rows},ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"links":len(rows),"names":len({r["name"] for r in rows})},ensure_ascii=False))
if __name__=="__main__": main()
