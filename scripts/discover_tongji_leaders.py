"""Discover official Tongji leadership profile URLs, not personal contact fields."""
import argparse
import datetime
import json
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

ROSTER = "https://www.tongji.edu.cn/xxgk/xrld.htm"
HOST = "www.tongji.edu.cn"
UA = "AcademicAtlasRoster/1.0 (public academic roster research)"
PROFILE = re.compile(r"/info/21\d{2}/\d+\.htm\Z")
NAME = re.compile(r"[\u4e00-\u9fff]{2,5}\Z")

class LeadershipParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchor = None
        self.rows = {}
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.anchor = [dict(attrs).get("href", ""), []]
    def handle_data(self, data):
        if self.anchor:
            self.anchor[1].append(data)
    def handle_endtag(self, tag):
        if tag == "a" and self.anchor:
            href, chunks = self.anchor
            self.anchor = None
            name = "".join("".join(chunks).split())
            url = urlsplit(urljoin(ROSTER, href))
            if url.scheme != "https" or url.netloc != HOST or not PROFILE.fullmatch(url.path) or url.query or url.fragment or not NAME.fullmatch(name):
                return
            link = url.geturl()
            if link in self.rows and self.rows[link] != name:
                raise ValueError("Conflicting names on a profile URL")
            self.rows[link] = name

def parse(html):
    if "请在校园网环境下访问" in html or "验证码" in html:
        raise ValueError("Access restricted")
    p = LeadershipParser()
    p.feed(html)
    if not p.rows:
        raise ValueError("No matching official leadership links; inspect template")
    return [{"name": name, "school_id": "tongji", "profile_url": url, "roster_source": ROSTER,
             "status": "candidate_only"} for url,name in sorted(p.rows.items())]

def get(url):
    with urlopen(Request(url, headers={"User-Agent": UA}), timeout=20) as res:
        if urlsplit(res.url).netloc != HOST:
            raise ValueError("Unexpected redirect")
        data = res.read(2_000_001)
        if len(data)>2_000_000:
            raise ValueError("Oversized response")
        return data.decode("utf-8-sig")

def fetch():
    try:
        raw = get("https://" + HOST + "/robots.txt")
    except HTTPError as exc:
        if exc.code != 404:
            raise
    else:
        if "<html" in raw.lower():
            raise ValueError("Unexpected robots response")
        rules=RobotFileParser()
        rules.parse(raw.splitlines())
        if not rules.can_fetch(UA, ROSTER):
            raise ValueError("Disallowed by robots")
    return get(ROSTER)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--html",type=Path)
    ap.add_argument("--output",type=Path,required=True,help="Local candidate output only")
    args=ap.parse_args()
    rows=parse(args.html.read_text(encoding="utf-8-sig") if args.html else fetch())
    out={"status":"candidate_only","retrieved_at":datetime.date.today().isoformat(),"roster_source":ROSTER,"records":rows}
    args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"candidate_links":len(rows),"distinct_names":len({x["name"] for x in rows})},ensure_ascii=False))
if __name__=="__main__":
    main()
