"""
cloud_site.py - builds a read-only web copy of the NSE Scanner dashboard from scanner_output/, and README.md
(today's results as tables - shown on the repo's front page, also for a PRIVATE repo / in the GitHub phone app).

Used by the GitHub Actions workflow (.github/workflows/nse_scan.yml) after the scans:
  python cloud_site.py            -> site/index.html + site/api/*.json  (open site/index.html through any web server)

It starts the scanner's own web handler inside this script (no broker logins, no auto scans), asks it for every
page the Breakout / SMC / Order flow tabs need, saves the answers as files, and puts a small script into the page that
reads those files instead of the live server. Buttons that would change something just say "read-only".
"""
import hashlib
import json
import shutil
import sys
import threading
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
CHART_DAYS = 5            # click-to-open charts are saved for the newest N breakout days
IST = timezone(timedelta(hours=5, minutes=30))

sys.path.insert(0, str(ROOT))
import nse_breakout_scanner as S  # noqa: E402


def norm(u):
    """Same key the page computes: path + sorted, decoded query."""
    p = urlsplit(u)
    q = sorted(parse_qsl(p.query, keep_blank_values=True))
    return p.path + ("?" + "&".join(f"{k}={v}" for k, v in q) if q else "")


def main():
    out_dir = S.OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    # keep every day's Order flow (the dashboard itself only keeps the latest one)
    fl = out_dir / "flow_latest.json"
    if fl.exists():
        try:
            d = json.loads(fl.read_text(encoding="utf-8"))
            day = str(d.get("session") or d.get("data_date") or datetime.now(IST).date())[:10]
            (out_dir / "flow").mkdir(exist_ok=True)
            shutil.copyfile(fl, out_dir / "flow" / f"flow_{day}.json")
        except Exception as e:
            print("flow archive:", e)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), S.Handler)
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    shutil.rmtree(SITE, ignore_errors=True)
    (SITE / "api").mkdir(parents=True)
    manifest = {}

    def grab(path, params=None):
        u = path + ("?" + urlencode(params) if params else "")
        try:
            with urllib.request.urlopen(base + u, timeout=300) as r:
                body = r.read()
        except urllib.error.HTTPError:
            return None
        except Exception as e:
            print("  skip", u, e)
            return None
        key = norm(u)
        name = hashlib.sha1(key.encode("utf-8")).hexdigest()[:20] + ".json"
        (SITE / "api" / name).write_bytes(body)
        manifest[key] = name
        try:
            return json.loads(body)
        except ValueError:
            return None

    html = urllib.request.urlopen(base + "/", timeout=60).read().decode("utf-8")
    for p in ("/api/status", "/api/config", "/api/stars", "/api/indices", "/api/sources", "/api/positions",
              "/api/positions/days", "/api/flow", "/api/backtest"):
        grab(p)
    dates = grab("/api/dates") or []
    grab("/api/results")
    n_chart = 0
    for i, d in enumerate(dates):
        res = grab("/api/results", {"date": d})
        if i < CHART_DAYS and res:
            for r in res.get("rows") or []:
                grab("/api/chart", {"sym": r.get("sym", ""), "h1": r.get("h1_date") or ""})
                n_chart += 1
    files = grab("/api/smc/files") or []
    grab("/api/smc")
    for x in files:
        f = x.get("f") if isinstance(x, dict) else x
        if f:
            grab("/api/smc", {"f": f})
    httpd.shutdown()

    stamp = datetime.now(IST).strftime("%d %b %Y, %H:%M IST")
    try:
        write_reports(out_dir, stamp)
    except Exception as e:
        print("report:", e)
    (SITE / "api" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    shim = SHIM.replace("__STAMP__", stamp)
    html = html.replace("<head>", "<head>" + shim, 1)
    (SITE / "index.html").write_text(html, encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Web copy built: {len(dates)} breakout days, {len(files)} SMC scans, {n_chart} charts, "
          f"{len(manifest)} files -> {SITE}")


# ---------------------------------------------------------------- README.md report (works in a PRIVATE repo:
# GitHub shows README.md on the repo's front page, in the browser and in the GitHub phone app)
def _f(v, nd=2):
    try:
        return f"{float(v):,.{nd}f}"
    except (TypeError, ValueError):
        return "—"


def _pct(v):
    try:
        v = float(v)
        return f"{'+' if v > 0 else ''}{v:.2f}%"
    except (TypeError, ValueError):
        return "—"


def day_report(out_dir, day, stamp):
    L = [f"# 📈 NSE Scanner · {day}", "", f"_Cloud run · updated {stamp} · Yahoo data · read-only_", ""]
    f = out_dir / f"scan_{day}.json"
    if f.exists():
        d = json.loads(f.read_text(encoding="utf-8"))
        rows, c = d.get("rows") or [], d.get("counts") or {}
        L += [f"## Breakout scan · {len(rows)} setups",
              f"{c.get('BREAKOUT', 0)} breakout · {c.get('RETEST', 0)} retest · {c.get('NEAR', 0)} near R · "
              f"{d.get('scanned_liquid', '—')} liquid stocks of {d.get('universe', '—')}", ""]
        if rows:
            L += ["| Status | Symbol | Score | Close | Chg | R (High-1) | vs R | Vol× | Entry | Stop | Risk |",
                  "|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
            for r in rows:
                L.append(f"| {r.get('status')} | **{r.get('sym')}** | {r.get('score')} | {_f(r.get('close'))} | "
                         f"{_pct(r.get('chg'))} | {_f(r.get('R'))} | {_pct(r.get('dist'))} | {r.get('vol_x', '—')} | "
                         f"{_f(r.get('entry'))} | {_f(r.get('stop'))} | {r.get('risk_pct', '—')}% |")
        L.append("")
    smc = sorted(out_dir.glob(f"smc_{day}_*.json"))
    for sf in smc:
        d = json.loads(sf.read_text(encoding="utf-8"))
        rows = d.get("rows") or []
        L += [f"## SMC · {d.get('interval', '')} · {d.get('universe_name', '')} · {len(rows)} setups", ""]
        if rows:
            L += ["| Symbol | Setups | Close | Chg | Trend | Broke | Zone | Stop | Risk |",
                  "|---|---|--:|--:|---|--:|--:|--:|--:|"]
            for r in rows:
                z = r.get("ob") if isinstance(r.get("ob"), dict) else r.get("fvg") if isinstance(r.get("fvg"), dict) else {}
                zl, zh = z.get("low") or r.get("zone_low"), z.get("high")
                zone = (_f(zl) + (f"–{_f(zh)}" if zh else "") + (" OB" if r.get("ob") else " FVG" if z else "")) if zl else "—"
                L.append(f"| **{r.get('sym')}** | {', '.join(SMC_NAMES.get(x, x) for x in r.get('setups') or [])} | "
                         f"{_f(r.get('close'))} | {_pct(r.get('chg'))} | {r.get('trend', '—')} | {_f(r.get('broke'))} | "
                         f"{zone} | {_f(r.get('stop'))} | {r.get('risk_pct', '—')}% |")
        L.append("")
    ff = out_dir / "flow" / f"flow_{day}.json"
    if ff.exists():
        d = json.loads(ff.read_text(encoding="utf-8"))
        L += [f"## Order flow · {d.get('asof', '')}",
              f"Mood **{d.get('mood', '—')}/100 ({d.get('mood_tag', '')})** · {d.get('up', '—')} up / {d.get('down', '—')} down · "
              f"net flow ₹{_f(d.get('net_flow'), 1)} cr", ""]
        sec = d.get("sectors") or []
        if sec:
            L += ["| Sector | Chg | Flow (₹ cr) | Stocks |", "|---|--:|--:|--:|"]
            L += [f"| {x.get('name')} | {_pct(x.get('chg'))} | {_f(x.get('flow'), 1)} | {x.get('n', '')} |" for x in sec]
            L.append("")
        st = sorted(d.get("stocks") or [], key=lambda x: -abs(x.get("flow") or 0))[:15]
        if st:
            L += ["| Stock | Sector | LTP | Chg | Flow (₹ cr) |", "|---|---|--:|--:|--:|"]
            L += [f"| **{x.get('sym')}** | {x.get('sector', '')} | {_f(x.get('ltp'))} | {_pct(x.get('chg'))} | "
                  f"{_f(x.get('flow'), 1)} |" for x in st]
            L.append("")
    return "\n".join(L)


SMC_NAMES = {"choch_bull": "CHoCH ↑", "bos_bull": "BOS ↑", "ob_retest": "OB retest", "fvg_retest": "FVG retest",
             "fvg_new": "New FVG", "choch_bear": "CHoCH ↓"}


def write_reports(out_dir, stamp):
    days = sorted({p.stem[5:] for p in out_dir.glob("scan_*.json")} |
                  {p.stem[4:14] for p in out_dir.glob("smc_*.json")} |
                  {p.stem[5:] for p in (out_dir / "flow").glob("flow_*.json")}, reverse=True)
    if not days:
        return
    rep = out_dir / "reports"
    rep.mkdir(exist_ok=True)
    for i, day in enumerate(days):
        f = rep / f"report_{day}.md"
        if i < 3 or not f.exists():          # rebuild the newest days, keep older ones
            f.write_text(day_report(out_dir, day, stamp), encoding="utf-8")
    links = " · ".join(f"[{d}](scanner_output/reports/report_{d}.md)" for d in days[:60])
    (ROOT / "README.md").write_text(day_report(out_dir, days[0], stamp) +
                                    f"\n---\n### 📅 All saved days\n{links}\n\n"
                                    "_Setup help: [README_CLOUD.md](README_CLOUD.md)_\n", encoding="utf-8")


SHIM = r"""<script>
/* Cloud copy: answers the dashboard's /api/... requests from saved files (site/api), read-only. */
(function(){
  var RO={ok:false,error:'Read-only cloud copy - run scans on your PC dashboard',msg:'Read-only cloud copy'};
  var real=window.fetch.bind(window),man=null;
  function getMan(){if(!man)man=real('api/manifest.json',{cache:'no-store'}).then(function(r){return r.json()}).catch(function(){return {}});return man}
  function norm(u){var x=new URL(u,location.href),ps=[];x.searchParams.forEach(function(v,k){ps.push([k,v])});
    ps.sort(function(a,b){return a[0]<b[0]?-1:a[0]>b[0]?1:(a[1]<b[1]?-1:a[1]>b[1]?1:0)});
    return x.pathname.replace(/^.*?(\/api\/)/,'/api/')+(ps.length?'?'+ps.map(function(p){return p[0]+'='+p[1]}).join('&'):'')}
  function json(o,st){return new Response(JSON.stringify(o),{status:st||200,headers:{'Content-Type':'application/json'}})}
  window.fetch=function(u,o){var s=String(u&&u.url||u);
    if(s.indexOf('/api/')!==0)return real(u,o);
    if(o&&o.method&&o.method.toUpperCase()!=='GET')return Promise.resolve(json(RO));
    return getMan().then(function(m){var f=m[norm(s)];
      if(!f){if(s.indexOf('/api/chart')===0)return json({error:'Chart not saved in the cloud copy (only the newest days are)'});
        if(s.indexOf('/api/delivery')===0||s.indexOf('/api/fund')===0)return json({error:'Not available in the cloud copy - open it on your PC'});
        return json({},404)}
      return real('api/'+f)})};
  document.addEventListener('DOMContentLoaded',function(){
    var b=document.createElement('div');b.id='cloudbar';
    b.innerHTML='☁ <b>Cloud copy</b> · read-only · updated __STAMP__ · Breakout · SMC · Order flow';
    document.body.insertBefore(b,document.body.firstChild)});
})();
</script>
<style>
#cloudbar{background:#1f6feb;color:#fff;font:600 12.5px/1.4 system-ui,sans-serif;padding:6px 14px;text-align:center}
#cloudbar b{font-weight:800}
#views button[data-v=ob],#views button[data-v=condor],#views button[data-v=radar],#views button[data-v=pos],
#rall,#pcount{display:none!important}
#mstat{pointer-events:none}
.runbox,#scanbtn,#smcbtn,#flowbtn,.tgl:has(#sauto),.tgl:has(#fauto),.stale,.ixs{display:none!important}
</style>
"""

if __name__ == "__main__":
    main()
