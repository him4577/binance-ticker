# 이번 주 일정을 받아 calendar.json 에 합침: 이번 주 구간은 새 자료로 바꾸고, 그 앞(지난 주)은 남겨 둠. 15일 넘은 것은 지움
import json, sys, datetime as dt

def ts(e):
    return dt.datetime.fromisoformat(e["date"]).timestamp()

new = json.load(open(sys.argv[1], encoding="utf-8"))
assert isinstance(new, list) and new
start = min(ts(e) for e in new)                       # 이번 주 자료의 첫 일정 시각
keep = [e for e in new if e.get("country") == "USD" and e.get("impact") == "High"]
try:
    old = json.load(open("calendar.json", encoding="utf-8"))
except Exception:
    old = []
cut = dt.datetime.now(dt.timezone.utc).timestamp() - 15 * 86400
out = [e for e in old if cut <= ts(e) < start] + keep
out.sort(key=ts)
json.dump(out, open("calendar.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(old), "->", len(out))
