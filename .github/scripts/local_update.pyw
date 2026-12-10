# PC에서 10분마다 도는 수집기 (Windows 예약 작업 "BinanceTickerData" 가 실행). GitHub 예약 실행이 걸리지 않아 대신 씀.
# 하는 일은 data.yml 과 같음: 블루밍비트 공식 RSS(제목·링크)와 첫 화면의 PiCK 표시 → news.json, 6시간마다 이번 주 일정 → calendar.json, 바뀌었으면 올림
import os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GIT = ROOT / ".git"
LOG = GIT / "local_update.log"
NOWIN = 0x08000000                                    # 검은 창이 뜨지 않게
PY = str(Path(sys.executable).with_name("python.exe"))

def log(msg):
    try:
        old = LOG.read_text(encoding="utf-8").splitlines()[-200:] if LOG.exists() else []
        LOG.write_text("\n".join(old + [time.strftime("%m/%d %H:%M:%S ") + msg]) + "\n", encoding="utf-8")
    except Exception:
        pass

def run(*a):
    r = subprocess.run(a, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN, timeout=120)
    if r.returncode:
        raise RuntimeError(" ".join(a[:3]) + ": " + (r.stderr or r.stdout).strip()[-300:])
    return r.stdout

def get(url, path, ua):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=30) as r:
        Path(path).write_bytes(r.read())

def main():
    if (GIT / "index.lock").exists():
        return log("skip: git busy")
    run("git", "pull", "-q", "--rebase", "origin", "main")
    tmp = Path(tempfile.mkdtemp(prefix="bticker_"))
    ua = "Mozilla/5.0 (personal RSS reader)"
    get("https://bloomingbit.io/rss.xml", tmp / "rss.xml", ua)
    try:
        get("https://bloomingbit.io/", tmp / "home.html", ua)
    except Exception:
        (tmp / "home.html").write_text("\n")
    run(PY, ".github/scripts/news_merge.py", str(tmp / "rss.xml"), str(tmp / "home.html"))
    mark = GIT / "local_cal_at"
    if not mark.exists() or time.time() - mark.stat().st_mtime > 6 * 3600:
        try:
            get("https://nfs.faireconomy.media/ff_calendar_thisweek.json", tmp / "new.json", "Mozilla/5.0")
            run(PY, ".github/scripts/cal_merge.py", str(tmp / "new.json"))
            mark.write_text("")
        except Exception as e:
            log("calendar: " + str(e)[:200])
    run("git", "add", "calendar.json", "news.json")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT, creationflags=NOWIN).returncode:
        run("git", "commit", "-q", "-m", "Update data")
        run("git", "push", "-q", "origin", "main")
        log("pushed")
    else:
        log("no change")

try:
    main()
except Exception as e:
    log("ERROR " + str(e)[:300])
