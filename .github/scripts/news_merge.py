# 블루밍비트 공식 RSS(제목·링크·시각) + 첫 화면의 PiCK 표시를 읽어 news.json 에 합침. 본문은 가져오지 않음
import json, re, sys, html, email.utils
import xml.etree.ElementTree as ET

rss_path, home_path = sys.argv[1], sys.argv[2]
try:
    old = {e["id"]: e for e in json.load(open("news.json", encoding="utf-8"))}
except Exception:
    old = {}

items = dict(old)
for it in ET.parse(rss_path).getroot().iter("item"):
    link = (it.findtext("link") or "").strip()
    m = re.search(r"/feed/news/(\d+)", link)
    if not m:
        continue
    i = int(m.group(1))
    ts = int(email.utils.parsedate_to_datetime(it.findtext("pubDate")).timestamp() * 1000)
    items[i] = dict(items.get(i, {}), id=i, t=(it.findtext("title") or "").strip(), ts=ts, p=items.get(i, {}).get("p", 0))

try:                                                    # PiCK: 실시간 목록의 배지 + 위쪽 PiCK 묶음
    page = open(home_path, encoding="utf-8").read()
    picks = set()
    parts = re.split(r'id="feedRealTimeCardContainer-(\d+)"', page)
    for k in range(1, len(parts) - 1, 2):
        if ">PiCK</span>" in parts[k + 1]:
            picks.add(int(parts[k]))
    a, b = page.find('id="feedPickContainer"'), page.find('id="feedRealTimeHeader"')
    if 0 <= a < b:
        picks.update(int(x) for x in re.findall(r'href="/feed/news/(\d+)"', page[a:b]))
    for i in picks:
        if i in items:
            items[i]["p"] = 1
except Exception as e:
    print("home skipped:", e)

rows = sorted(items.values(), key=lambda e: -e["ts"])

# 미리보기 글: 기사 페이지가 공유용으로 내놓는 짧은 소개(og:description, 150자 안팎)만. 한 번에 최대 N건, 1초 간격
import urllib.request, time
N = int(sys.argv[3]) if len(sys.argv) > 3 else 6
todo = [e for e in rows[:60] if "d" not in e][:N]
for e in todo:
    try:
        req = urllib.request.Request("https://bloomingbit.io/feed/news/%d" % e["id"], headers={"User-Agent": "Mozilla/5.0 (personal RSS reader)"})
        page = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "replace")
        m = re.search(r'<meta[^>]*property="og:description"[^>]*content="([^"]*)"', page)
        e["d"] = html.unescape(m.group(1)).strip()[:200] if m else ""
    except Exception as x:
        print("skip", e["id"], x)
    time.sleep(1)
keep = rows[:80] + [e for e in rows[80:] if e["p"]][:40]
json.dump(keep, open("news.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(len(old), "->", len(keep), "picks", sum(e["p"] for e in keep))
