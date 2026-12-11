#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NSE Scanner - "Double-High EMA Breakout" + SMC + Order flow + Order block + Iron condor (one file, localhost dashboard)
=====================================================================================================================

DASHBOARD (v11, 7 Dec 2026): header row 1 = name, live NIFTY / BANK NIFTY / SENSEX, market status pill, light / dark
theme switch (whole dashboard incl. the Order block + Iron condor tabs; remembered in the browser).
Click the status pill (LIVE / MARKET CLOSED · KITE · time) = SETTINGS & LOGIN page: Kite, FYERS and Shoonya keys,
the daily login of each, log out, and (v12) "Data source for each tab": Breakout scan, SMC intraday, Order flow, live
indices, Order block (Kite/FYERS), Iron condor (Kite), Positions (accounts) + the Order block board rules.
CENTRAL DATA HUB (v12): every tab fetches through the same logins, rate limiters and one intraday-candle cache
(scanner_output/cache/intraday_<broker>_<interval>.pkl, newest day refreshed) - SMC 5m and Order flow 5m share it.
The Order block engine always uses the Settings page's keys + login and connects by itself (no separate login).
Row 2 = the 6 tabs, "Refresh" (refreshes every tab at once - it does not start new scans) and the Breakout controls.

POSITIONS TAB (v11): live positions of Kite + FYERS + Shoonya together, read-only (never places orders).
  Every 5 s in market hours while the tab is open (or a position alert is on). Group by strategy (iron condor,
  strangle, spreads... detected from the legs, with a bar showing spot vs your short strikes) / Broker wise /
  Flat list; Open / Closed today / Holdings; today's P&L curve (scanner_output/positions/pnl_<date>.json);
  margin per broker; alerts (total P&L target / stop, one position loss, spot near a short strike, fall from the
  day's high, price alert per position) = beep + pop-up once a day, from any tab.

THE SETUP (from your WHEELS / BAZAAR STYLE / MCX / BHARAT PARENTERALS charts)
  1. HIGH-1     : a major swing high (highest high of the prior ~400 days) -> resistance R
  2. PULLBACK   : price falls 8-40% from R but HOLDS the 100 EMA as support
                  (wick may pierce up to 4%, max 5 closes more than 1% below it)
  3. HIGH-2     : price comes back to R (can be 2nd or 3rd test) ...
  4. BREAKOUT   : ... and CLOSES above R. Trend must be up: Close > EMA50 > EMA100.

STATUSES SHOWN
  BREAKOUT  first close above R happened in the last 3 sessions and price is still above R
  RETEST    broke out 3-15 sessions ago and is now back testing R from above (safer entry)
  NEAR      setup is valid and price is within 4% below R -> keep a buy-stop above R

TRADE PLAN (per stock)
  Entry  : breakout close / buy-stop at R + 0.3% (NEAR) / retest close
  Stop   : R - 1 x ATR(14)   (just below the old resistance)
  T1     : 2R  -> book 50%, move stop to entry
  Trail  : exit the rest on a daily close below EMA20
  T2     : measured move = R + (R - pullback low)
  Skip   : if risk > 10% of price (extended) -> wait for RETEST instead

USAGE
  pip install yfinance pandas numpy
  python nse_breakout_scanner.py                    # scan all NSE EQ + open dashboard (http://localhost:8000)
  python nse_breakout_scanner.py scan               # scan only (writes JSON + CSV)
  python nse_breakout_scanner.py serve              # dashboard only, shows saved scans
  python nse_breakout_scanner.py backtest           # test the strategy on 5y history
  python nse_breakout_scanner.py scan --symbols WHEELS,MCX,STYLEBAAZA,BPLPHARMA
  python nse_breakout_scanner.py backtest --limit 300 --period 10y
  python nse_breakout_scanner.py smc --list nifty200 --interval 1d    # SMC scan (also on the dashboard's SMC tab)

SMC TAB (dashboard: Breakout | SMC at the top)
  Bullish CHoCH / BOS (a CLOSE through the last swing high), first retest of a bullish order block,
  first retest of a bullish FVG, new bullish FVG, and a bearish CHoCH warning. Lists: Nifty 50/100/200/500,
  Midcap 150, Smallcap 250, F&O, all NSE EQ, or the stocks in your latest breakout scan. Candles 1d / 1h / 15m / 5m.
  Swing = bars each side of a swing high/low (2 default; 1 for choppy charts). Results: scanner_output/smc_*.json/.csv

AUTO SCAN (dashboard toggle next to Run scan: Manual | Auto, interval 3m / 5m / 15m / EOD)
  Runs by itself Mon-Fri 9:15-15:30 on clock-aligned slots + a final post-close scan at 15:40 (EOD = 15:40 only).
  First auto scan of the day = full scan of every stock; it builds a watchlist (valid base within 15% of R or
  already a hit). Next scans re-check only that watchlist (fast, light on Yahoo / broker limits); a full scan
  repeats every hour and at 15:40. New hits get a NEW badge + a pop-up. The choice is remembered.

ORDER BLOCK TAB (dashboard: Order block) - your order_block_scanner.py, built in (same port, same Kite login)
  Market X-Ray, Order Block Charts, Liquidity Board for F&O stocks. Starts the first time you open the tab
  (first time Python installs flask, requests, kiteconnect - about a minute). Its files: ./order_block/
  (order_block_config.json + data/). Uses the Kite keys + today's login of the scanner when the API key is
  the same; its own keys/FYERS also work (Settings inside the tab). Kite redirect stays .../callback.

BROKER DATA (optional; Yahoo stays the default) - nothing extra to install, the scanner talks to the
FYERS / Kite / Shoonya web APIs directly.
  EASIEST: click the status pill (top right) -> Settings & login -> keys -> Save -> Log in -> Test, then pick the
  scan data source. Saved in broker_config.json.
  FYERS/Kite/Shoonya app redirect URL: http://127.0.0.1:8000/callback  (or paste the URL you land on after login)
  SHOONYA: OAuth login with Client ID (FA12345_U) + Secret code from trade.shoonya.com -> Profile -> API Key.
  Shoonya answers only from the IP whitelisted on that page (Settings shows this PC's IP). Shoonya has no
  multi-stock quote call: a full live scan with Shoonya = one call per stock (~4-5 min); history comes from Yahoo.
  Command line instead:
     python nse_breakout_scanner.py login --source fyers     # once a day (tokens expire daily)
     python nse_breakout_scanner.py test  --source fyers     # checks keys + token + a live quote
     python nse_breakout_scanner.py scan  --source kite --backfill broker   # 100% Kite data
  How it works: a local daily database (scanner_output/cache/db_<broker>.pkl). Yahoo fills old history
  fast (--backfill broker = broker only); the broker gives the live candle in market hours, today's final
  bar after 3:35 PM, and the NSE holiday calendar. FYERS Standard plan = 50 calls/min, 5000/day, so pure
  FYERS backfill of ~2000 stocks x 3y takes >1 day (it resumes). Daily FYERS use after that = ~45 calls.
  Filters: close > Rs 100 and day volume >= 2000 shares (--min-price / --min-volume / --min-turnover 1)
  Useful knobs: --high-lookback 250  --support-ema 50  --ema-tol 0.05  --near-pct 0.05

Output folder: ./scanner_output  (scan_YYYY-MM-DD.json/.csv, backtest.json, backtest_trades.csv, cache/)
Data: Yahoo Finance via yfinance (daily, split-adjusted, NOT dividend-adjusted -> matches TradingView/FYERS).
"""

import argparse
import base64
import csv
import functools
import hashlib
import io
import json
import logging
import math
import os
import re
import ssl
import sys
import threading
import time
import traceback
import types
import urllib.error
import urllib.request
import webbrowser
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from collections import deque
from datetime import date, datetime, timedelta, timezone
from datetime import time as dtime
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlencode, urlparse

import numpy as np
import pandas as pd

try:
    import yfinance as yf
except ImportError:  # checked again when a download is needed
    yf = None

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "scanner_output"
CACHE_DIR = OUT_DIR / "cache"

# ----------------------------------------------------------------------------------------------
# PARAMETERS (all overridable from the command line, see --help)
# ----------------------------------------------------------------------------------------------
P = dict(
    level="high",          # resistance from candle 'high' (wick) or 'body' (max of open/close)
    pivot_k=5,             # swing high = highest of +-5 bars
    min_base=15,           # bars between High-1 and breakout (min)
    max_base=250,          # bars between High-1 and breakout (max, ~1 year)
    pre_lookback=400,      # High-1 must be the highest of the previous 400 bars ...
    dom_tol=0.02,          # ... within 2%
    wick_tol=0.03,         # inside the base no wick may go >3% above R
    bo_buf=0.003,          # breakout = close > R * 1.003
    min_depth=0.08,        # pullback depth from R: 8% ...
    max_depth=0.40,        # ... to 40%
    support_ema=100,       # EMA that must hold the pullback
    ema_tol=0.04,          # pullback low may pierce the support EMA by up to 4%
    close_below_tol=0.01,  # a close counts as "below" only if >1% under the EMA
    max_closes_below=5,    # max such closes inside the base
    touch_tol=0.03,        # a later swing high within 3% of R counts as a re-test of R
    fresh_days=3,          # BREAKOUT if the first close above R is within the last 3 sessions
    retest_days=15,        # RETEST window after breakout
    retest_zone=0.03,      # retest = low of last 3 bars within 3% above R ...
    retest_hold=0.015,     # ... and close not more than 1.5% below R
    near_pct=0.04,         # NEAR = close within 4% below R
    stop_atr=1.0,          # stop = R - 1 x ATR14
    tp1_r=2.0,             # first target in R multiples
    max_risk_pct=10.0,     # risk above this % = extended (backtest skips it)
    max_hold=60,           # backtest: max bars in a trade
    min_price=100.0,       # close must be > Rs 100
    min_day_vol=2000,      # day volume (shares) on the scan / signal day >= 2000
    min_turnover_cr=0.0,   # optional 20-day avg traded value, Rs crore (0 = off)
    min_bars=60,           # allow young IPOs (BPL-type charts)
)

STATE = {"running": False, "job": "", "msg": "idle", "done": 0, "total": 0, "error": None, "finished_at": None}
STATE_LOCK = threading.Lock()


def log(msg):
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def set_state(**kw):
    with STATE_LOCK:
        STATE.update(kw)


def f2(x, nd=2):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return round(x, nd) if math.isfinite(x) else None


# ----------------------------------------------------------------------------------------------
# UNIVERSE
# ----------------------------------------------------------------------------------------------
NSE_LIST_URLS = [
    "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv",
    "https://archives.nseindia.com/content/equities/EQUITY_L.csv",
]
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def _parse_equity_csv(text):
    df = pd.read_csv(io.StringIO(text))
    df.columns = [c.strip().upper() for c in df.columns]
    df["SERIES"] = df["SERIES"].astype(str).str.strip()
    eq = df[df["SERIES"] == "EQ"]
    return dict(zip(eq["SYMBOL"].astype(str).str.strip(), eq["NAME OF COMPANY"].astype(str).str.strip()))


def fetch_nse_equity_list(source="yahoo"):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cache = OUT_DIR / "nse_equity_list.csv"
    for url in NSE_LIST_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/csv,*/*"})
            text = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
            names = _parse_equity_csv(text)
            if len(names) > 500:
                cache.write_text(text, encoding="utf-8")
                log(f"NSE EQ list downloaded: {len(names)} symbols")
                return names
        except Exception as e:
            log(f"NSE list download failed ({url.split('/')[2]}): {e}")
    if cache.exists():
        names = _parse_equity_csv(cache.read_text(encoding="utf-8"))
        log(f"Using cached NSE EQ list: {len(names)} symbols")
        return names
    if source in ("fyers", "kite"):
        try:
            return broker_universe(source)
        except Exception as e:
            log(f"{source} symbol list failed: {e}")
    txt = BASE_DIR / "symbols.txt"
    if txt.exists():
        syms = [s.strip().upper() for s in txt.read_text(encoding="utf-8").replace(",", "\n").split() if s.strip()]
        log(f"Using symbols.txt: {len(syms)} symbols")
        return {s: s for s in syms}
    raise SystemExit("Could not get the NSE symbol list. Put symbols (one per line) in symbols.txt next to this script.")


def load_universe(args):
    if getattr(args, "symbols", None):
        syms = [s.strip().upper().replace(".NS", "") for s in args.symbols.split(",") if s.strip()]
        return {s: s for s in syms}
    if getattr(args, "universe", None):
        raw = Path(args.universe).read_text(encoding="utf-8").replace(",", "\n").split()
        syms = [s.strip().upper().replace(".NS", "") for s in raw if s.strip()]
        return {s: s for s in syms}
    names = fetch_nse_equity_list(getattr(args, "source", "yahoo"))
    if getattr(args, "limit", None):
        names = dict(list(names.items())[: args.limit])
    return names


# ----------------------------------------------------------------------------------------------
# DATA (yfinance, batched, cached)
# ----------------------------------------------------------------------------------------------
def _clean(sub):
    if sub is None or len(sub) == 0:
        return None
    need = ["Open", "High", "Low", "Close", "Volume"]
    if any(c not in sub.columns for c in need):
        return None
    d = sub[need].copy().dropna(subset=["Open", "High", "Low", "Close"])
    if d.empty:
        return None
    idx = pd.to_datetime(d.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    d.index = idx.normalize()
    d = d[~d.index.duplicated(keep="last")].sort_index()
    d["Volume"] = d["Volume"].fillna(0)
    d = d[(d["High"] > 0) & (d["Low"] > 0) & (d["Close"] > 0)]
    return d.astype(float) if len(d) else None


YF_RANGES = {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"}


def _yf_batch(batch, period):
    out = {}
    kw = dict(interval="1d", group_by="ticker", auto_adjust=False, actions=False, threads=True, progress=False)
    if period in YF_RANGES:
        kw["period"] = period
    else:
        # "3y" etc. are not native Yahoo ranges: ask for explicit dates with the end 2 days ahead,
        # so the newest candle (today / last session) is never cut off.
        today = ist_now().date()
        kw["start"] = (today - timedelta(days=period_days(period))).isoformat()
        kw["end"] = (today + timedelta(days=2)).isoformat()
    try:
        df = yf.download(batch, **kw)
    except Exception as e:
        log(f"  batch error: {e}")
        return out
    if df is None or df.empty:
        return out
    if isinstance(df.columns, pd.MultiIndex):
        top = set(df.columns.get_level_values(0))
        for t in batch:
            if t in top:
                c = _clean(df[t])
                if c is not None:
                    out[t] = c
    elif len(batch) == 1:
        c = _clean(df)
        if c is not None:
            out[batch[0]] = c
    return out


def yahoo_fetch(tickers, period, quiet=False):
    """Yahoo daily bars for many tickers (batched, no cache)."""
    if yf is None:
        raise SystemExit("yfinance missing ->  pip install yfinance")
    out, B = {}, 100
    if not quiet:
        log(f"Downloading {len(tickers)} tickers ({period}) from Yahoo in batches of {B} ...")
    for k in range(0, len(tickers), B):
        batch = tickers[k:k + B]
        if not quiet:
            set_state(msg=f"Yahoo download {min(k + B, len(tickers))}/{len(tickers)}", done=k, total=len(tickers))
        got = _yf_batch(batch, period)
        miss = [t for t in batch if t not in got]
        if miss and len(miss) < len(batch):  # one retry for partial failures
            time.sleep(1.0)
            got.update(_yf_batch(miss, period))
        out.update(got)
        time.sleep(0.4)
    return out


def _yf_intraday_days(batch):
    """Daily OHLCV built from Yahoo 15-minute bars (last 5 sessions). Used only when Yahoo's daily
    candle for the latest session is late (it often is for NSE in the evening / next morning)."""
    out = {}
    try:
        df = yf.download(batch, period="5d", interval="15m", group_by="ticker", auto_adjust=False,
                         actions=False, threads=True, progress=False, prepost=False)
    except Exception as e:
        log(f"  intraday batch error: {e}")
        return out
    if df is None or df.empty:
        return out
    multi = isinstance(df.columns, pd.MultiIndex)
    top = set(df.columns.get_level_values(0)) if multi else set()
    need = ["Open", "High", "Low", "Close", "Volume"]
    for t in batch:
        if multi:
            if t not in top:
                continue
            sub = df[t]
        elif len(batch) == 1:
            sub = df
        else:
            continue
        if any(c not in sub.columns for c in need):
            continue
        d = sub[need].dropna(subset=["Open", "High", "Low", "Close"])
        d = d[(d[["Open", "High", "Low", "Close"]] > 0).all(axis=1)]
        if d.empty:
            continue
        idx = pd.to_datetime(d.index)
        if getattr(idx, "tz", None) is not None:
            idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
        d.index = idx.normalize()
        g = d.groupby(level=0)
        day = pd.DataFrame({"Open": g["Open"].first(), "High": g["High"].max(), "Low": g["Low"].min(),
                            "Close": g["Close"].last(), "Volume": g["Volume"].sum()}).astype(float)
        if len(day):
            out[t] = day
    return out


INTRA_TRY = {}


def intraday_fill(store, tickers, intra, quiet=False):
    """Stocks whose newest daily candle is older than the last session get it from 15-min bars.
    intra[t] = date of a candle built this way (refreshed while that session is still live)."""
    if yf is None:
        return 0
    now = ist_now()
    sess, live_now, ts = expected_session(now), market_open(now), time.time()
    todo = []
    for t in tickers:
        df = store.get(t)
        if df is None or not len(df):
            continue
        last = df.index[-1].date()
        behind = last < sess
        refresh_live = live_now and intra.get(t) == sess.isoformat() == last.isoformat()
        if (behind or refresh_live) and ts - INTRA_TRY.get(t, 0) > (50 if refresh_live else 240):
            todo.append(t)
    if not todo:
        return 0
    if not quiet:
        log(f"Latest daily candle missing on Yahoo for {len(todo)} stocks -> building it from 15-min bars")
    fixed = 0
    for k in range(0, len(todo), 100):
        batch = todo[k:k + 100]
        if not quiet:
            set_state(msg=f"Latest candle {min(k + 100, len(todo))}/{len(todo)}")
        for t in batch:
            INTRA_TRY[t] = ts
        for t, day in _yf_intraday_days(batch).items():
            df = store[t]
            last = df.index[-1].normalize()
            cut = last if intra.get(t) == last.date().isoformat() else last + pd.Timedelta(days=1)
            add = day[(day.index >= cut) & (day.index <= pd.Timestamp(sess))]
            if not len(add):
                continue
            store[t] = pd.concat([df[df.index < cut], add]).sort_index()
            intra[t] = add.index[-1].date().isoformat()
            fixed += 1
        time.sleep(0.4)
    if not quiet:
        log(f"  latest candle added for {fixed}/{len(todo)} stocks")
    return fixed


def merge_top(store, intra, t, new):
    """Merge a short daily top-up into store[t]. False -> overlapping closes disagree (split): refetch."""
    m = merge_bars(store[t], new)
    if m is None:
        return False
    store[t] = m
    if intra.get(t) and new is not None and pd.Timestamp(intra[t]) in new.index:
        intra.pop(t, None)  # Yahoo's real daily candle has arrived
    return True


def download(tickers, period, refresh=False, live=True):
    """Yahoo daily bars. Full history is downloaded once per day (cached); later scans the same day only
    re-download the last 5 days and merge them, so repeated / auto scans stay light."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE_DIR / f"ohlc_{period}.pkl"
    today = ist_now().date().isoformat()
    obj = {"day": today, "data": {}, "fresh": {}}
    if cache_file.exists() and not refresh:
        try:
            old = pd.read_pickle(cache_file)
            if isinstance(old, dict) and old.get("day") == today:
                obj = old
        except Exception:
            pass
    obj.setdefault("fresh", {})
    obj.setdefault("intra", {})
    store, fresh, intra, now = obj["data"], obj["fresh"], obj["intra"], time.time()
    need = [t for t in tickers if t not in store]
    if need:
        got = yahoo_fetch(need, period)
        store.update(got)
        fresh.update({t: now for t in got})
    if live:
        stale = [t for t in tickers if t in store and now - fresh.get(t, 0) > 60]
        if stale:
            log(f"Yahoo top-up: last 5 days for {len(stale)} tickers")
            redo = []
            for t, df in yahoo_fetch(stale, "5d").items():
                if merge_top(store, intra, t, df):
                    fresh[t] = now
                else:
                    redo.append(t)  # split / bonus -> full history again
            if redo:
                got = yahoo_fetch(redo, period)
                store.update(got)
                fresh.update({t: now for t in got})
                for t in got:
                    intra.pop(t, None)
        # Yahoo's daily candle for the last session is sometimes late -> build it from 15-min bars
        intraday_fill(store, [t for t in tickers if t in store], intra)
    try:
        pd.to_pickle(obj, cache_file)
    except Exception as e:
        log(f"cache save failed: {e}")
    data = {t: store[t] for t in tickers if t in store}
    newest = max((df.index[-1] for df in data.values() if len(df)), default=None)
    log(f"Data ready: {len(data)}/{len(tickers)} tickers" +
        (f" | newest candle {newest:%d %b %Y} (last session {expected_session():%d %b})" if newest is not None else ""))
    if len([t for t in data if not t.startswith("^")]) == 0:
        raise SystemExit("Yahoo Finance returned NO data - no internet, Yahoo blocked on this network, or rate-limited. "
                         "Try again in 10-15 min (add --refresh), check that https://finance.yahoo.com opens, "
                         "or use --source fyers / --source kite.")
    return data


# ----------------------------------------------------------------------------------------------
# BROKER DATA: FYERS API v3 / Zerodha Kite Connect
#   A local daily database (scanner_output/cache/db_<broker>.pkl) holds FINAL daily bars.
#   - Old history / missed days: Yahoo bulk (fast, default) or the broker itself (--backfill broker)
#   - Today's live candle + today's final bar after 3:35 PM: broker quotes (FYERS 50 / Kite 500 per call)
#   - Trading calendar (holidays): NIFTY 50 daily candles from the broker (1 call)
# ----------------------------------------------------------------------------------------------
IST = timezone(timedelta(hours=5, minutes=30))
MKT_OPEN, MKT_DONE = dtime(9, 15), dtime(15, 35)
CONFIG_FILE = BASE_DIR / "broker_config.json"
CONFIG_TEMPLATE = {
    "default_source": "yahoo",
    "fyers": {"client_id": "XXXXXXXXXX-100", "secret_key": "your_secret_key",
              "redirect_uri": "http://127.0.0.1:8000/callback"},
    "kite": {"api_key": "your_api_key", "api_secret": "your_api_secret"},
    "shoonya": {"client_id": "XXXXXXX_U", "secret_code": "your_secret_code", "ip": ""},
}
CFG_ENV = {
    "fyers": {"client_id": "FYERS_CLIENT_ID", "secret_key": "FYERS_SECRET_KEY", "redirect_uri": "FYERS_REDIRECT_URI"},
    "kite": {"api_key": "KITE_API_KEY", "api_secret": "KITE_API_SECRET"},
    "shoonya": {"client_id": "SHOONYA_CLIENT_ID", "secret_code": "SHOONYA_SECRET_CODE"},
}
SRC_NAMES = ("yahoo", "fyers", "kite", "shoonya")


class BrokerError(Exception):
    pass


class BrokerAuthError(BrokerError):
    pass


class BudgetExhausted(BrokerError):
    pass


def ist_now():
    return datetime.now(IST)


# NSE equity trading holidays (weekdays). Add next year's dates here when NSE publishes them.
NSE_HOLIDAYS = {
    "2026-01-15", "2026-01-26", "2026-03-03", "2026-03-26", "2026-03-31", "2026-04-03", "2026-04-14",
    "2026-05-01", "2026-05-28", "2026-06-26", "2026-09-14", "2026-10-02", "2026-10-20", "2026-11-10",
    "2026-11-24", "2026-12-25",
}


def is_session(d):
    """True when NSE trades on date d (weekday and not an exchange holiday)."""
    return d.weekday() < 5 and d.isoformat() not in NSE_HOLIDAYS


def expected_session(now=None):
    """Newest NSE session that has already opened: today after 09:15, otherwise the previous trading day."""
    now = now or ist_now()
    d = now.date()
    if not (is_session(d) and now.time() >= dtime(9, 15)):
        d -= timedelta(days=1)
        while not is_session(d):
            d -= timedelta(days=1)
    return d


def ykey(sym):
    return sym if sym.startswith("^") else f"{sym}.NS"


def period_days(period):
    if period == "max":
        return 365 * 25
    m = re.match(r"^(\d+)(d|wk|mo|y)$", period or "")
    if not m:
        return 3 * 366
    return int(m.group(1)) * {"d": 1, "wk": 7, "mo": 31, "y": 366}[m.group(2)] + 5


def yahoo_period(days):
    for p, d in (("1mo", 28), ("3mo", 88), ("6mo", 180), ("1y", 360), ("2y", 725), ("5y", 1820)):
        if days <= d:
            return p
    return "10y"


def _param(text, key):
    """Pull auth_code / request_token out of a pasted redirect URL (or accept the bare code)."""
    text = (text or "").strip()
    if "=" in text:
        qs = parse_qs(urlparse(text).query) or parse_qs(text.split("?", 1)[-1])
        if qs.get(key):
            return qs[key][0]
        raise BrokerError(f"'{key}' not found in the pasted URL")
    if not text:
        raise BrokerError("Nothing pasted")
    return text


def load_cfg(name):
    if not CONFIG_FILE.exists():
        CONFIG_FILE.write_text(json.dumps(CONFIG_TEMPLATE, indent=2), encoding="utf-8")
        log(f"Created {CONFIG_FILE.name} - fill in your {name} API keys there")
    cfg = dict(json.loads(CONFIG_FILE.read_text(encoding="utf-8")).get(name) or {})
    for k, env in CFG_ENV[name].items():
        if os.environ.get(env):
            cfg[k] = os.environ[env]
    missing = [k for k in CFG_ENV[name] if not cfg.get(k) or str(cfg[k]).startswith(("your_", "XXXX"))]
    if missing:
        raise BrokerError(f"Fill {', '.join(missing)} for '{name}' in {CONFIG_FILE}")
    return cfg


def _read_cfg_file():
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8")) if CONFIG_FILE.exists() else json.loads(json.dumps(CONFIG_TEMPLATE))
    except Exception:
        return json.loads(json.dumps(CONFIG_TEMPLATE))


def save_cfg(broker=None, values=None, default_source=None):
    """Write keys / default source to broker_config.json (empty values keep what is saved)."""
    cfg = _read_cfg_file()
    if broker:
        cur = dict(cfg.get(broker) or {})
        for k in CFG_ENV[broker]:
            v = str((values or {}).get(k) or "").strip()
            if v and not v.startswith("\u2022"):
                cur[k] = v
        if broker == "shoonya" and values and "ip" in values:      # optional: the IP whitelisted at Shoonya
            cur["ip"] = re.sub(r"[^0-9a-fA-F.:]", "", str(values.get("ip") or ""))[:45]
        cfg[broker] = cur
    if default_source in SRC_NAMES:
        cfg["default_source"] = default_source
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


def default_source():
    v = _read_cfg_file().get("default_source")
    return v if v in SRC_NAMES else "yahoo"


def cfg_public(current):
    """Config for the dashboard - secrets masked."""
    cfg = _read_cfg_file()

    def mask(v):
        v = str(v or "")
        return "" if not v or v.startswith(("your_", "XXXX")) else "\u2022\u2022\u2022\u2022" + v[-4:]

    def plain(v):
        v = str(v or "")
        return "" if v.startswith(("your_", "XXXX")) else v
    f, k, sh = cfg.get("fyers") or {}, cfg.get("kite") or {}, cfg.get("shoonya") or {}
    return {"current_source": current, "default_source": default_source(),
            "fyers": {"client_id": plain(f.get("client_id")), "secret_key": mask(f.get("secret_key")),
                      "redirect_uri": plain(f.get("redirect_uri"))},
            "kite": {"api_key": plain(k.get("api_key")), "api_secret": mask(k.get("api_secret"))},
            "shoonya": {"client_id": plain(sh.get("client_id")), "secret_code": mask(sh.get("secret_code")),
                        "ip": plain(sh.get("ip"))},
            "logged_in": {b: bool(load_token(b)) for b in ("fyers", "kite", "shoonya")},
            "users": {b: (POS["users"].get(b) or "") for b in ("fyers", "kite", "shoonya")},
            "public_ip": public_ip(), "ob_broker": tab_src("ob"), "hub": hub_public(),
            "redirect": "http://127.0.0.1:%s/callback" % (getattr(SERVER_ARGS, "port", 8000) or 8000),
            "config_file": str(CONFIG_FILE)}


def test_connection(name):
    """Returns (ok, message) - used by the dashboard button and the 'test' command."""
    try:
        src = make_source(name)
        if not load_token(name):
            return False, f"Not logged in to {src.label} today - click 'Login {src.label}' (tokens expire daily)."
        if not src.connect():
            return False, f"{src.label} rejected today's token ({getattr(src, 'why', '') or 'expired / revoked'}) - login again."
        q = src.quotes(["^NSEI"])
        if q.get("^NSEI"):
            n = q["^NSEI"]
            return True, f"{src.label} connected. NIFTY 50 = {n['close']} ({n['date']}). Data API is working."
        return False, f"Logged in, but the {src.label} quote call returned nothing - check the app's data permissions/plan."
    except BrokerError as e:
        return False, str(e)
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def _tok_file(name):
    return OUT_DIR / "tokens" / f"{name}.json"


def save_token(name, tok, **extra):
    f = _tok_file(name)
    f.parent.mkdir(parents=True, exist_ok=True)
    d = {"access_token": tok, "date": ist_now().date().isoformat()}
    d.update({k: v for k, v in extra.items() if v})
    f.write_text(json.dumps(d), encoding="utf-8")
    if "POS" in globals():
        POS["users"].pop(name, None)
        POS["wake"].set()


def token_info(name):
    """Today's saved login (dict with access_token + extras) or None."""
    f = _tok_file(name)
    if not f.exists():
        return None
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return None
    now = ist_now()
    if d.get("date") == now.date().isoformat() and d.get("access_token"):
        return d
    # Kite tokens live until 6 AM next day
    if name == "kite" and now.time() < dtime(6, 0) and d.get("date") == (now.date() - timedelta(days=1)).isoformat():
        return d
    return None


def load_token(name):
    d = token_info(name)
    return d.get("access_token") if d else None


def drop_token(name):
    _tok_file(name).unlink(missing_ok=True)
    if "POS" in globals():
        POS["users"].pop(name, None)
        POS["data"].pop(name, None)


_LIMITERS = {}
_LIM_LOCK = threading.Lock()


def shared_limiter(key, make):
    with _LIM_LOCK:
        if key not in _LIMITERS:
            _LIMITERS[key] = make()
        return _LIMITERS[key]


class RateLimiter:
    """Sliding-window limiter (per second / per minute) + optional persisted daily budget."""

    def __init__(self, per_sec, per_min=None, per_day=None, name=None, window=1.0):
        self.ps, self.pm, self.pd, self.win = per_sec, per_min, per_day, window
        self.sec, self.min = deque(), deque()
        self.lock = threading.Lock()
        self.file = (OUT_DIR / "tokens" / f"{name}_usage.json") if name else None
        self.day, self.count = ist_now().date().isoformat(), 0
        if self.file and self.file.exists():
            try:
                u = json.loads(self.file.read_text(encoding="utf-8"))
                if u.get("date") == self.day:
                    self.count = int(u.get("count", 0))
            except Exception:
                pass

    def _persist(self):
        if self.file:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            self.file.write_text(json.dumps({"date": self.day, "count": self.count}), encoding="utf-8")

    def left_today(self):
        return None if self.pd is None else max(0, self.pd - self.count)

    def wait(self):
        with self.lock:
            today = ist_now().date().isoformat()
            if today != self.day:
                self.day, self.count = today, 0
            if self.pd is not None and self.count >= self.pd:
                raise BudgetExhausted(f"daily API budget used ({self.count}/{self.pd})")
            while True:
                now = time.monotonic()
                while self.sec and now - self.sec[0] >= self.win:
                    self.sec.popleft()
                while self.min and now - self.min[0] >= 60.0:
                    self.min.popleft()
                if len(self.sec) < self.ps and (self.pm is None or len(self.min) < self.pm):
                    break
                w = (self.win - (now - self.sec[0])) if len(self.sec) >= self.ps else (60.0 - (now - self.min[0]))
                time.sleep(max(w, 0.02) + 0.02)
            self.sec.append(now)
            self.min.append(now)
            self.count += 1
            if self.count % 10 == 0:
                self._persist()


def _ssl_ctx():
    try:
        import certifi  # ships with requests/yfinance; fixes Mac certificate errors
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


SSL_CTX = _ssl_ctx()


def http_json(method, url, headers=None, params=None, data=None, json_body=None, timeout=30, raw=None):
    """Tiny stdlib HTTP client -> (status, parsed JSON or text). No broker SDK needed."""
    if params:
        url += ("&" if "?" in url else "?") + urlencode(params, doseq=True)
    hdr = {"User-Agent": UA, "Accept": "application/json, text/csv, */*"}
    hdr.update(headers or {})
    body = None
    if raw is not None:
        body = raw
    elif json_body is not None:
        body, hdr["Content-Type"] = json.dumps(json_body).encode("utf-8"), "application/json"
    elif data is not None:
        body, hdr["Content-Type"] = urlencode(data).encode("utf-8"), "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, headers=hdr, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as r:
            status, ctype, raw = r.status, r.headers.get("Content-Type", ""), r.read()
    except urllib.error.HTTPError as e:
        status, ctype, raw = e.code, (e.headers.get("Content-Type", "") if e.headers else ""), e.read()
    except (urllib.error.URLError, OSError) as e:
        raise BrokerError(f"Network error - cannot reach {urlparse(url).netloc} ({getattr(e, 'reason', e)}). "
                          f"Check your internet connection.")
    text = raw.decode("utf-8", "ignore")
    if "json" in ctype or text[:1] in ("{", "["):
        try:
            return status, json.loads(text)
        except ValueError:
            pass
    return status, text


FY_API, FY_DATA = "https://api-t1.fyers.in/api/v3", "https://api-t1.fyers.in/data"


class FyersSource:
    """FYERS API v3 over plain HTTPS (no fyers-apiv3 package needed).
    Standard plan Data API: 5/s, 50/min, 5000/day; history <= 366 days/call; quotes 50/call.
    Kept below that (4/s, 40/min, 4800/day) because >3 per-minute breaches = blocked for the day."""
    name, label, quote_batch = "fyers", "FYERS", 50

    def __init__(self):
        self.cfg = load_cfg("fyers")
        self.tok, self.why = None, ""
        self.lim = shared_limiter("fyers", lambda: RateLimiter(4, 40, 4800, name="fyers"))

    def _hdr(self):
        return {"Authorization": f"{self.cfg['client_id']}:{self.tok}", "version": "3"}

    def login_url(self):
        return FY_API + "/generate-authcode?" + urlencode({
            "client_id": self.cfg["client_id"], "redirect_uri": self.cfg["redirect_uri"],
            "response_type": "code", "state": "nsescanner"})

    def exchange_code(self, text):
        code = _param(text, "auth_code")
        app_hash = hashlib.sha256(f"{self.cfg['client_id']}:{self.cfg['secret_key']}".encode()).hexdigest()
        st, r = http_json("POST", FY_API + "/validate-authcode",
                          json_body={"grant_type": "authorization_code", "appIdHash": app_hash, "code": code})
        if not isinstance(r, dict) or not r.get("access_token"):
            msg = r.get("message") if isinstance(r, dict) else str(r)[:200]
            raise BrokerAuthError(f"FYERS login failed: {msg} (check App ID / Secret key / Redirect URL)")
        save_token("fyers", r["access_token"])
        log("FYERS login OK - token saved for today")

    def connect(self):
        self.tok = load_token("fyers")
        if not self.tok:
            return False
        st, r = http_json("GET", FY_API + "/profile", headers=self._hdr())
        ok = isinstance(r, dict) and r.get("s") == "ok"
        self.why = "" if ok else (r.get("message") if isinstance(r, dict) else f"HTTP {st}")
        return ok

    @staticmethod
    def ticker(sym):
        return "NSE:NIFTY50-INDEX" if sym == "^NSEI" else f"NSE:{sym}-EQ"

    def _call(self, path, params):
        r = {}
        for attempt in range(3):
            self.lim.wait()
            try:
                st, r = http_json("GET", FY_DATA + path, headers=self._hdr(), params=params)
            except BrokerError:
                if attempt == 2:
                    raise
                time.sleep(2)
                continue
            if not isinstance(r, dict):
                r = {"s": "error", "code": st, "message": str(r)[:200]}
            if r.get("s") in ("ok", "no_data"):
                return r
            code, msg = r.get("code"), str(r.get("message", ""))
            if st == 429 or code in (429, -429) or "limit" in msg.lower():
                if attempt:
                    raise BrokerError(f"FYERS rate limit again ({msg}) - stopping to avoid a day block")
                log(f"FYERS rate limit hit ({msg}) - pausing 65s")
                time.sleep(65)
                continue
            if st == 401 or code in (-8, -15, -16, -17) or "token" in msg.lower() or "authenticate" in msg.lower():
                raise BrokerAuthError(f"FYERS token rejected ({msg}) - login again")
            return r
        return r

    def history(self, sym, start, end):
        frames, cur_end = [], end
        while cur_end >= start:  # newest chunk first; stop when the stock's history runs out
            cur_start = max(start, cur_end - timedelta(days=364))
            r = self._call("/history", {"symbol": self.ticker(sym), "resolution": "D", "date_format": "1",
                                        "range_from": cur_start.isoformat(), "range_to": cur_end.isoformat(),
                                        "cont_flag": "1"})
            c = r.get("candles") or []
            if not c:
                if r.get("s") not in ("ok", "no_data"):
                    log(f"  FYERS {sym}: {r.get('message') or r}")
                break
            df = pd.DataFrame([x[:6] for x in c], columns=["ts", "Open", "High", "Low", "Close", "Volume"])
            frames.append(df)
            if datetime.fromtimestamp(int(df["ts"].min()), IST).date() > cur_start + timedelta(days=10):
                break  # listed after this chunk began -> nothing older
            cur_end = cur_start - timedelta(days=1)
        if not frames:
            return None
        df = pd.concat(frames)
        idx = pd.to_datetime(df["ts"].astype("int64"), unit="s", utc=True).dt.tz_convert("Asia/Kolkata")
        df.index = pd.DatetimeIndex(idx.dt.tz_localize(None).dt.normalize())
        return _clean(df.drop(columns="ts"))

    def quotes(self, syms):
        out = {}
        for k in range(0, len(syms), self.quote_batch):
            tick = {self.ticker(s): s for s in syms[k:k + self.quote_batch]}
            if len(syms) > 1:
                set_state(msg=f"FYERS quotes {min(k + self.quote_batch, len(syms))}/{len(syms)}")
            r = self._call("/quotes", {"symbols": ",".join(tick)})
            for d in r.get("d") or []:
                v = d.get("v") or {}
                s = tick.get(d.get("n")) or tick.get(v.get("symbol"))
                if d.get("s") != "ok" or not s:
                    continue
                tt = v.get("tt")
                qd = datetime.fromtimestamp(int(tt), IST).date() if tt else ist_now().date()
                out[s] = dict(date=qd, open=v.get("open_price"), high=v.get("high_price"), low=v.get("low_price"),
                              close=v.get("lp"), volume=v.get("volume") or 0, prev_close=v.get("prev_close_price"))
        return out

    def universe(self):
        st, text = http_json("GET", "https://public.fyers.in/sym_details/NSE_CM.csv")
        names = {}
        for row in str(text).splitlines():
            cols = row.split(",")
            tick = next((c for c in cols if re.match(r"^NSE:.+-EQ$", c)), None)
            if tick:
                names[tick[4:-3]] = cols[1] if len(cols) > 1 else tick[4:-3]
        return names


KITE_API, KITE_LOGIN = "https://api.kite.trade", "https://kite.zerodha.com/connect/login"


class KiteSource:
    """Zerodha Kite Connect over plain HTTPS (no kiteconnect package needed).
    Needs the paid Connect plan (historical included). Historical 3 req/s, quote 1 req/s (500/call)."""
    name, label, quote_batch = "kite", "Kite", 500

    def __init__(self):
        self.cfg = load_cfg("kite")
        self.tok, self.why, self.tokens, self.rows = None, "", {}, []
        self.hlim = shared_limiter("kite_hist", lambda: RateLimiter(3, window=1.15))
        self.qlim = shared_limiter("kite_quote", lambda: RateLimiter(1, window=1.15))

    def _hdr(self):
        h = {"X-Kite-Version": "3"}
        if self.tok:
            h["Authorization"] = f"token {self.cfg['api_key']}:{self.tok}"
        return h

    def login_url(self):
        return f"{KITE_LOGIN}?" + urlencode({"api_key": self.cfg["api_key"], "v": "3"})

    def exchange_code(self, text):
        rt = _param(text, "request_token")
        chk = hashlib.sha256((self.cfg["api_key"] + rt + self.cfg["api_secret"]).encode()).hexdigest()
        st, r = http_json("POST", KITE_API + "/session/token", headers={"X-Kite-Version": "3"},
                          data={"api_key": self.cfg["api_key"], "request_token": rt, "checksum": chk})
        tok = (r.get("data") or {}).get("access_token") if isinstance(r, dict) else None
        if not tok:
            msg = r.get("message") if isinstance(r, dict) else str(r)[:200]
            raise BrokerAuthError(f"Kite login failed: {msg} (check API key / secret; log in again - the code works once)")
        save_token("kite", tok)
        log("Kite login OK - token saved")

    def _req(self, lim, path, params=None):
        for attempt in range(4):
            lim.wait()
            try:
                st, r = http_json("GET", KITE_API + path, headers=self._hdr(), params=params)
            except BrokerError:
                if attempt == 3:
                    raise
                time.sleep(1.5 * (attempt + 1))
                continue
            if isinstance(r, dict) and (r.get("status") == "error" or r.get("error_type")):
                et, msg = r.get("error_type", ""), r.get("message", "")
                if et == "TokenException":
                    raise BrokerAuthError(f"Kite token rejected ({msg}) - login again")
                if et == "PermissionException":
                    raise BrokerError(f"Kite: {msg} - market data (quotes/history) needs the paid Kite Connect "
                                      f"plan (Rs 500/month), not the free Personal app")
                if (st == 429 or et == "NetworkException") and attempt < 3:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise BrokerError(f"Kite: {msg or r}")
            if st >= 400:
                if attempt == 3:
                    raise BrokerError(f"Kite HTTP {st}: {str(r)[:200]}")
                time.sleep(1.5 * (attempt + 1))
                continue
            return r.get("data") if isinstance(r, dict) else r
        raise BrokerError("Kite: too many retries")

    def connect(self):
        self.tok = load_token("kite")
        if not self.tok:
            return False
        try:
            self._req(self.qlim, "/user/profile")
        except BrokerError as e:
            self.why = str(e)
            log(f"Kite token check failed: {e}")
            return False
        self._load_instruments()
        return True

    def _load_instruments(self):
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        f = CACHE_DIR / f"kite_instruments_{ist_now().date().isoformat()}.json"
        if f.exists():
            rows = json.loads(f.read_text(encoding="utf-8"))
        else:
            text = self._req(self.hlim, "/instruments/NSE")
            rows = [{"t": int(r["instrument_token"]), "s": r["tradingsymbol"], "n": r.get("name") or "",
                     "it": r.get("instrument_type"), "seg": r.get("segment")}
                    for r in csv.DictReader(io.StringIO(str(text)))]
            f.write_text(json.dumps(rows), encoding="utf-8")
            for old in CACHE_DIR.glob("kite_instruments_*.json"):
                if old != f:
                    old.unlink(missing_ok=True)
        self.rows = rows
        self.tokens = {r["s"]: r["t"] for r in rows if r["seg"] == "NSE" and r["it"] == "EQ"}
        self.tokens["^NSEI"] = next((r["t"] for r in rows if r["s"] == "NIFTY 50"), 256265)

    @staticmethod
    def ticker(sym):
        return "NSE:NIFTY 50" if sym == "^NSEI" else f"NSE:{sym}"

    def history(self, sym, start, end):
        tok = self.tokens.get(sym)
        if tok is None:
            return None
        frames, cur_end = [], end
        while cur_end >= start:
            cur_start = max(start, cur_end - timedelta(days=1990))
            try:
                data = self._req(self.hlim, f"/instruments/historical/{tok}/day",
                                 {"from": f"{cur_start} 00:00:00", "to": f"{cur_end} 23:59:59",
                                  "continuous": 0, "oi": 0})
            except BrokerAuthError:
                raise
            except BrokerError as e:
                log(f"  Kite {sym}: {e}")
                break
            c = (data or {}).get("candles") or []
            if not c:
                break
            frames.append(pd.DataFrame([x[:6] for x in c], columns=["date", "Open", "High", "Low", "Close", "Volume"]))
            if pd.Timestamp(c[0][0]).date() > cur_start + timedelta(days=10):
                break
            cur_end = cur_start - timedelta(days=1)
        if not frames:
            return None
        df = pd.concat(frames)
        idx = pd.to_datetime(df["date"], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
        df.index = pd.DatetimeIndex(idx.dt.normalize())
        return _clean(df.drop(columns="date"))

    def quotes(self, syms):
        out = {}
        for k in range(0, len(syms), self.quote_batch):
            tick = {self.ticker(s): s for s in syms[k:k + self.quote_batch] if s in self.tokens}
            if not tick:
                continue
            if len(syms) > 1:
                set_state(msg=f"Kite quotes {min(k + self.quote_batch, len(syms))}/{len(syms)}")
            data = self._req(self.qlim, "/quote", {"i": list(tick)}) or {}
            for key, v in data.items():
                s = tick.get(key)
                if not s:
                    continue
                o = v.get("ohlc") or {}
                ts = v.get("last_trade_time") or v.get("timestamp")
                qd = pd.Timestamp(ts).date() if ts else ist_now().date()
                out[s] = dict(date=qd, open=o.get("open"), high=o.get("high"), low=o.get("low"),
                              close=v.get("last_price"), volume=v.get("volume") or 0, prev_close=o.get("close"))
        return out

    def universe(self):
        return {r["s"]: r["n"] or r["s"] for r in self.rows
                if r["seg"] == "NSE" and r["it"] == "EQ" and "-" not in r["s"]}

SH_HOST = "https://api.shoonya.com"
SH_API, SH_AUTH = SH_HOST + "/NorenWClientAPI", SH_HOST + "/OAuthlogin/authorize/oauth"
SH_MODE = {"m": "form"}                     # request style that works (learned on the first good call)
SH_INDEX = {"^NSEI": ("NSE", "26000"), "NIFTY": ("NSE", "26000"), "BANKNIFTY": ("NSE", "26009"),
            "FINNIFTY": ("NSE", "26037"), "MIDCPNIFTY": ("NSE", "26074"), "SENSEX": ("BSE", "1")}


def _sh_http(ep, jd, tok, mode):
    j = json.dumps(jd, separators=(",", ":"))
    hdr = {"Authorization": "Bearer " + tok} if tok else {}
    if mode == "json":
        raw, hdr["Content-Type"] = j.encode(), "application/json"
    else:
        raw, hdr["Content-Type"] = ("jData=" + j + (f"&jKey={tok}" if tok else "")).encode(), "text/plain"
    return http_json("POST", f"{SH_API}/{ep}", headers=hdr, raw=raw, timeout=20)


def sh_err(r):
    if isinstance(r, dict):
        return str(r.get("emsg") or r.get("message") or r.get("error") or r.get("stat") or r)[:200]
    return str(r)[:200] if r not in (None, "", []) else "empty reply"


def _sh_empty(r):
    return isinstance(r, dict) and "no data" in str(r.get("emsg", "")).lower()


def _sh_rows(r):
    """Shoonya lists sometimes hold JSON strings."""
    out = []
    for x in r if isinstance(r, list) else []:
        if isinstance(x, str):
            try:
                x = json.loads(x)
            except ValueError:
                continue
        if isinstance(x, dict):
            out.append(x)
    return out


def _sh_frame(r, daily):
    rows = []
    for x in _sh_rows(r):
        t = str(x.get("time") or "")
        try:
            ts = datetime.strptime(t, "%d-%b-%Y") if daily else datetime.strptime(t, "%d-%m-%Y %H:%M:%S")
        except ValueError:
            try:
                ts = datetime.strptime(t[:10], "%d-%m-%Y")
            except ValueError:
                continue
        try:
            rows.append((ts, float(x["into"]), float(x["inth"]), float(x["intl"]), float(x["intc"]),
                         float(x.get("intv") or x.get("v") or 0)))
        except (KeyError, TypeError, ValueError):
            continue
    if not rows:
        return None
    df = pd.DataFrame(rows, columns=["ts", "Open", "High", "Low", "Close", "Volume"]).sort_values("ts")
    df["d"] = df["ts"].dt.normalize()
    if daily:
        df = df.drop_duplicates("d", keep="last").set_index("d")
    else:
        df = df.groupby("d").agg(Open=("Open", "first"), High=("High", "max"), Low=("Low", "min"),
                                 Close=("Close", "last"), Volume=("Volume", "sum"))
    df.index = pd.DatetimeIndex(df.index)
    return _clean(df[["Open", "High", "Low", "Close", "Volume"]])


def http_bytes(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as r:
        return r.read()


class ShoonyaSource:
    """Shoonya (Finvasia) API over plain HTTPS - no SDK needed. Login: OAuth with Client ID + Secret code
    (once a day). Shoonya answers only from the IP whitelisted on your Shoonya API page.
    There is no multi-symbol quote call, so quotes are 1 call per symbol (kept to 8/s, 6 at a time)."""
    name, label, quote_batch = "shoonya", "Shoonya", 1

    def __init__(self):
        self.cfg = load_cfg("shoonya")
        self.tok, self.uid, self.actid, self.why = None, "", "", ""
        self.lim = shared_limiter("shoonya", lambda: RateLimiter(8, window=1.0))
        self.tokens, self.names = {}, {}
        self._use()

    def _use(self):
        info = token_info("shoonya") or {}
        self.tok = info.get("access_token")
        cid = str(self.cfg.get("client_id") or "")
        self.uid = info.get("uid") or re.sub(r"_U$", "", cid, flags=re.I)
        self.actid = info.get("actid") or self.uid

    def login_url(self):
        return SH_AUTH + "?" + urlencode({"client_id": self.cfg["client_id"]})

    def exchange_code(self, text):
        code = _param(text, "code")
        cid = self.cfg["client_id"]
        chk = hashlib.sha256((cid + self.cfg["secret_code"] + code).encode()).hexdigest()
        try:
            r = self._post("GenAcsTok", {"code": code, "checksum": chk}, auth=False)
        except BrokerError as e:
            r = {"emsg": str(e)}
        tok = (r.get("access_token") or r.get("susertoken")) if isinstance(r, dict) else None
        if not tok:
            raise BrokerAuthError(f"Shoonya login failed: {sh_err(r)} (check Client ID / Secret code - the code works "
                                  f"once; this PC's internet IP must be the one whitelisted on your Shoonya API page)")
        uid = r.get("uid") or r.get("actid") or re.sub(r"_U$", "", cid, flags=re.I)
        save_token("shoonya", tok, uid=uid, actid=r.get("actid") or uid)
        self._use()
        log("Shoonya login OK - token saved for today")

    def _post(self, ep, jd, auth=True):
        tok = self.tok if auth else None
        if auth and not tok:
            raise BrokerAuthError("Shoonya login needed (once a day)")
        modes = [SH_MODE["m"]] + [m for m in ("form", "json") if m != SH_MODE["m"]]
        first = None
        for k, mode in enumerate(modes):
            self.lim.wait()
            st, r = _sh_http(ep, jd, tok, mode)
            if _sh_empty(r):
                return []
            if isinstance(r, list) or (isinstance(r, dict) and r.get("stat") != "Not_Ok" and st < 400):
                if k:
                    SH_MODE["m"] = mode
                return r
            if first is None:
                first = (st, r)
            if ep == "GenAcsTok":
                break                         # the login code works once - don't spend it twice
        st, r = first
        msg = sh_err(r)
        low = msg.lower()
        if "whitelist" in low or re.search(r"\bip\b", low):
            raise BrokerError(f"Shoonya refused this PC's internet IP ({msg}) - check the IP whitelisted on your "
                              f"Shoonya API page (it must match this PC's IP)")
        if st in (401, 403) or any(w in low for w in ("session", "unauthor", "invalid token", "jkey", "access token",
                                                       "expired", "login")):
            raise BrokerAuthError(f"Shoonya: {msg} - log in again")
        raise BrokerError(f"Shoonya {ep}: {msg}")

    def connect(self):
        self._use()
        if not self.tok:
            return False
        try:
            self._post("Limits", {"uid": self.uid, "actid": self.actid})
        except BrokerError as e:
            self.why = str(e)
            log(f"Shoonya token check failed: {e}")
            return False
        self._load_master()
        return True

    def _load_master(self):
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        f = CACHE_DIR / f"shoonya_nse_{ist_now().date().isoformat()}.json"
        if f.exists():
            d = json.loads(f.read_text(encoding="utf-8"))
        else:
            d = {"tokens": {}, "names": {}}
            try:
                zf = zipfile.ZipFile(io.BytesIO(http_bytes(SH_HOST + "/NSE_symbols.txt.zip")))
                text = zf.read(zf.namelist()[0]).decode("utf-8", "ignore")
                delim = "|" if text.split("\n", 1)[0].count("|") > text.split("\n", 1)[0].count(",") else ","
                for r in csv.DictReader(io.StringIO(text), delimiter=delim):
                    r = {str(k).strip().lower(): str(v or "").strip() for k, v in r.items() if k}
                    ts, tok = r.get("tradingsymbol", ""), r.get("token", "")
                    if tok and ts.endswith("-EQ"):
                        d["tokens"][ts[:-3]] = tok
                        d["names"][ts[:-3]] = r.get("symbol") or ts[:-3]
                f.write_text(json.dumps(d), encoding="utf-8")
                for old in CACHE_DIR.glob("shoonya_nse_*.json"):
                    if old != f:
                        old.unlink(missing_ok=True)
            except Exception as e:
                log(f"Shoonya symbol list download failed ({type(e).__name__}: {e}) - looking symbols up one by one")
        self.tokens, self.names = d.get("tokens") or {}, d.get("names") or {}

    def _tok(self, sym):
        if sym in self.tokens:
            return self.tokens[sym]
        try:
            r = self._post("SearchScrip", {"uid": self.uid, "exch": "NSE", "stext": f"{sym}-EQ"})
            for v in (r.get("values") if isinstance(r, dict) else None) or []:
                if v.get("tsym") == f"{sym}-EQ":
                    self.tokens[sym] = v.get("token")
                    break
        except BrokerAuthError:
            raise
        except BrokerError:
            pass
        return self.tokens.get(sym)

    @staticmethod
    def ticker(sym):
        return "NSE:Nifty 50" if sym == "^NSEI" else f"NSE:{sym}-EQ"

    def history(self, sym, start, end):
        st_ep = int(datetime(start.year, start.month, start.day, tzinfo=IST).timestamp())
        en_ep = int(datetime(end.year, end.month, end.day, 23, 59, tzinfo=IST).timestamp())
        if sym not in SH_INDEX:
            try:
                df = _sh_frame(self._post("EODChartData", {"uid": self.uid, "sym": f"NSE:{sym}-EQ",
                                                           "from": str(st_ep), "to": str(en_ep)}), daily=True)
                if df is not None and len(df):
                    return df
            except BrokerAuthError:
                raise
            except BrokerError as e:
                log(f"  Shoonya {sym}: {e}")
        exch, tok = SH_INDEX.get(sym) or ("NSE", self._tok(sym))
        if not tok:
            return None
        try:
            return _sh_frame(self._post("TPSeries", {"uid": self.uid, "exch": exch, "token": str(tok), "st": str(st_ep),
                                                     "et": str(en_ep), "intrv": "240"}), daily=False)
        except BrokerAuthError:
            raise
        except BrokerError as e:
            log(f"  Shoonya {sym}: {e}")
            return None

    def quote(self, exch, tok):
        r = self._post("GetQuotes", {"uid": self.uid, "exch": exch, "token": str(tok)})
        return r if isinstance(r, dict) and r.get("lp") not in (None, "") else None

    def quotes(self, syms):
        out, errs, d0, n = {}, [], expected_session(ist_now()), [0]

        def num(r, k):
            try:
                v = float(r.get(k))
                return v if v else None
            except (TypeError, ValueError):
                return None

        def one(s):
            try:
                exch, tok = SH_INDEX.get(s) or ("NSE", self._tok(s))
                r = self.quote(exch, tok) if tok else None
                if r:
                    lp = num(r, "lp")
                    out[s] = dict(date=d0, open=num(r, "o") or lp, high=num(r, "h") or lp, low=num(r, "l") or lp,
                                  close=lp, volume=int(num(r, "v") or 0), prev_close=num(r, "c"))
            except BrokerAuthError as e:
                errs.append(e)
            except Exception:
                pass
            n[0] += 1
            if len(syms) > 1 and n[0] % 50 == 0:
                set_state(msg=f"Shoonya quotes {n[0]}/{len(syms)} (one call per stock)")

        with ThreadPoolExecutor(6) as ex:
            list(ex.map(one, syms))
        if errs and not out:
            raise errs[0]
        return out

    def universe(self):
        if not self.tokens:
            raise BrokerError("Shoonya symbol list (NSE_symbols.txt.zip) could not be downloaded")
        return {k: self.names.get(k) or k for k in self.tokens if "-" not in k}


SOURCES = {"fyers": FyersSource, "kite": KiteSource, "shoonya": ShoonyaSource}
# ============================================================ CENTRAL DATA HUB: one login per broker, one source per tab
# Every tab gets its data through here: the broker logins (Settings page), the per-tab data source, the shared rate
# limiters and one shared intraday-candle cache (SMC 1h/15m/5m and Order flow 5m use the same candles).
TAB_SRC_OK = {"smc": ("yahoo", "kite", "fyers", "shoonya"), "flow": ("yahoo", "kite", "fyers", "shoonya"),
              "idx": ("kite", "fyers", "shoonya"), "ob": ("kite", "fyers"), "radar": ("kite", "fyers", "nse")}
TAB_SRC_DEF = {"smc": "yahoo", "flow": "yahoo", "idx": "kite", "ob": "kite", "radar": "kite"}
IV_BROKER = {"kite": {"1h": "60minute", "15m": "15minute", "5m": "5minute"},
             "fyers": {"1h": "60", "15m": "15", "5m": "5"}, "shoonya": {"1h": "60", "15m": "15", "5m": "5"}}
IV_DAYS = {"1h": 182, "15m": 31, "5m": 7}
IDAY, IDAY_LOCK = {}, threading.Lock()


def _settings_read():
    try:
        return json.loads(_settings_file().read_text(encoding="utf-8"))
    except Exception:
        return {}


def tab_sources():
    d = _settings_read().get("sources") or {}
    out = {k: (d.get(k) if d.get(k) in TAB_SRC_OK[k] else TAB_SRC_DEF[k]) for k in TAB_SRC_OK}
    if "ob" not in d:                                       # first run: keep what the Order block tab used
        out["ob"] = ob_broker_now()
    out["scan"] = getattr(SERVER_ARGS, "source", None) or default_source()
    pos = d.get("pos")
    out["pos"] = [b for b in POS_BROKERS if b in pos] if isinstance(pos, list) else list(POS_BROKERS)
    out["condor"] = "kite"
    return out


def tab_src(tab):
    return tab_sources()[tab]


def tab_src_set(tab, val):
    if tab == "scan":
        if val not in SRC_NAMES:
            raise BrokerError(f"unknown source {val}")
        save_cfg(default_source=val)
        if SERVER_ARGS is not None:
            SERVER_ARGS.source = val
        return
    d = _settings_read()
    src = d.get("sources") or {}
    if tab == "pos":
        src["pos"] = [b for b in POS_BROKERS if b in (val or [])]
    elif tab in TAB_SRC_OK and val in TAB_SRC_OK[tab]:
        src[tab] = val
    else:
        raise BrokerError(f"{val} can't feed the {tab} tab")
    d["sources"] = src
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _settings_file().write_text(json.dumps(d), encoding="utf-8")
    if tab == "ob":
        ob_central(force=True)
    if tab == "idx":
        with IDX_LOCK:
            IDX.update(items=[], asof=None, error="", need_login=False)


def _finished(d, mins, now):
    """Session candles (09:15-15:30) that have closed, naive IST index."""
    d = d[~d.index.duplicated(keep="last")].sort_index()
    tm = d.index.hour * 60 + d.index.minute
    d = d[(tm >= 555) & (tm < 930)]
    close_dt = d.index.normalize() + pd.Timedelta(hours=15, minutes=30)
    end = (d.index + pd.Timedelta(minutes=mins)).where(d.index + pd.Timedelta(minutes=mins) < close_dt, close_dt)
    return d[end <= now]


def _iday_file(src, iv):
    return CACHE_DIR / f"intraday_{src}_{iv}.pkl"


def _iday_cache(src, iv):
    with IDAY_LOCK:
        c = IDAY.get((src, iv))
        if c is None:
            try:
                c = pd.read_pickle(_iday_file(src, iv))
            except Exception:
                c = {}
            IDAY[(src, iv)] = c
        return c


def intraday_data(names, iv, src_name, what="SMC"):
    """Completed intraday candles {yahoo-ticker: df} from the tab's data source. Broker candles are cached on disk
    and only the newest day is fetched again, so SMC and Order flow share them."""
    syms = list(names)
    if src_name == "yahoo":
        return smc_intraday([ykey(x) for x in syms], iv)
    src = make_source(src_name)
    if not src.connect():
        raise BrokerAuthError(f"{src.label} is not logged in today - log in on the Settings page (status button, top right)"
                              + (f": {src.why}" if getattr(src, "why", "") else ""))
    mins = SMC_INTRA[iv][1]
    now = ist_now().replace(tzinfo=None)
    today = now.date()
    first = today - timedelta(days=IV_DAYS[iv])
    cache = _iday_cache(src_name, iv)
    done, errs = [0], []

    def one(sym):
        try:
            old = cache.get(sym)
            st = first
            if old is not None and len(old) and old.index[-1].date() >= today - timedelta(days=4):
                st = old.index[-1].date()                    # refresh from the last cached day only
            df = src.intraday(sym, iv, st, today)
            if df is not None and len(df):
                if old is not None and len(old):
                    df = pd.concat([old[old.index < pd.Timestamp(st)], df])
                df = df[~df.index.duplicated(keep="last")].sort_index()
                cache[sym] = df[df.index >= pd.Timestamp(first)]
        except BrokerAuthError as e:
            errs.append(e)
        except Exception as e:
            log(f"  {src.label} {iv} {sym}: {e}")
        done[0] += 1
        if done[0] % 10 == 0 or done[0] == len(syms):
            set_state(msg=f"{src.label} {iv} candles {done[0]}/{len(syms)}", done=done[0], total=len(syms))

    log(f"{what}: {len(syms)} stocks, {iv} candles from {src.label} (cached, newest day refreshed)")
    with ThreadPoolExecutor({"kite": 3, "fyers": 1, "shoonya": 6}.get(src_name, 2)) as ex:
        list(ex.map(one, syms))
    if errs and not any(x in cache for x in syms):
        raise errs[0]
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        pd.to_pickle(dict(cache), _iday_file(src_name, iv))
    except Exception as e:
        log(f"intraday cache not saved: {e}")
    out = {}
    for x in syms:
        d = cache.get(x)
        if d is not None and len(d):
            d = _finished(d, mins, now)
            if len(d):
                out[ykey(x)] = d.astype(float)
    return out


def _iday_frame(rows):
    if not rows:
        return None
    df = pd.DataFrame(rows, columns=["ts", "Open", "High", "Low", "Close", "Volume"]).dropna()
    df.index = pd.DatetimeIndex(df.pop("ts"))
    df = df[(df[["Open", "High", "Low", "Close"]] > 0).all(axis=1)]
    return df.sort_index() if len(df) else None


def _kite_intraday(self, sym, iv, start, end):
    tok = self.tokens.get(sym)
    if tok is None:
        return None
    data = self._req(self.hlim, f"/instruments/historical/{tok}/{IV_BROKER['kite'][iv]}",
                     {"from": f"{start} 09:00:00", "to": f"{end} 15:35:00", "continuous": 0, "oi": 0}) or {}
    rows = []
    for c in data.get("candles") or []:
        t = pd.Timestamp(c[0])
        t = t.tz_convert("Asia/Kolkata").tz_localize(None) if t.tzinfo else t
        rows.append((t, c[1], c[2], c[3], c[4], c[5] if len(c) > 5 else 0))
    return _iday_frame(rows)


def _fyers_intraday(self, sym, iv, start, end):
    rows, a = [], start
    while a <= end:
        b = min(end, a + timedelta(days=99))
        r = self._call("/history", {"symbol": self.ticker(sym), "resolution": IV_BROKER["fyers"][iv], "date_format": "1",
                                    "range_from": a.isoformat(), "range_to": b.isoformat(), "cont_flag": "1"})
        for c in r.get("candles") or []:
            t = pd.Timestamp(int(c[0]), unit="s", tz="UTC").tz_convert("Asia/Kolkata").tz_localize(None)
            rows.append((t, c[1], c[2], c[3], c[4], c[5] if len(c) > 5 else 0))
        a = b + timedelta(days=1)
    return _iday_frame(rows)


def _shoonya_intraday(self, sym, iv, start, end):
    exch, tok = SH_INDEX.get(sym) or ("NSE", self._tok(sym))
    if not tok:
        return None
    st = int(datetime(start.year, start.month, start.day, 9, 0, tzinfo=IST).timestamp())
    et = int(datetime(end.year, end.month, end.day, 15, 35, tzinfo=IST).timestamp())
    rows = []
    for x in _sh_rows(self._post("TPSeries", {"uid": self.uid, "exch": exch, "token": str(tok), "st": str(st),
                                              "et": str(et), "intrv": IV_BROKER["shoonya"][iv]})):
        try:
            rows.append((datetime.strptime(str(x.get("time")), "%d-%m-%Y %H:%M:%S"), float(x["into"]), float(x["inth"]),
                         float(x["intl"]), float(x["intc"]), float(x.get("intv") or 0)))
        except (KeyError, TypeError, ValueError):
            continue
    return _iday_frame(rows)


KiteSource.intraday, FyersSource.intraday, ShoonyaSource.intraday = _kite_intraday, _fyers_intraday, _shoonya_intraday



DATA_INFO = {}


def make_source(name):
    if name not in SOURCES:
        raise BrokerError(f"unknown source '{name}' (use yahoo, fyers, kite or shoonya)")
    return SOURCES[name]()


def broker_universe(name):
    src = make_source(name)
    if name in ("kite", "shoonya") and not src.connect():
        raise BrokerAuthError(f"{src.label} login needed for its instrument list")
    names = src.universe()
    log(f"Using {src.label} symbol list: {len(names)} NSE EQ symbols")
    return names


def cli_login(name):
    src = make_source(name)
    url = src.login_url()
    print(f"\n1) Log in to {src.label} in the browser window (opening now):\n   {url}\n"
          f"2) After login you land on your redirect URL (the page may not load - that's fine).\n"
          f"3) Copy the FULL address from the browser bar and paste it here.\n", flush=True)
    webbrowser.open(url)
    src.exchange_code(input("Redirected URL: "))
    return src


class LocalDB:
    def __init__(self, name):
        self.file = CACHE_DIR / f"db_{name}.pkl"
        self.data, self.meta = {}, {}
        if self.file.exists():
            try:
                obj = pd.read_pickle(self.file)
                self.data, self.meta = obj["data"], obj["meta"]
            except Exception as e:
                log(f"Local database unreadable ({e}) - rebuilding")

    def put(self, s, df, from_req, synced):
        self.data[s] = df
        self.meta[s] = {"from_req": from_req.isoformat(), "synced": synced.isoformat()}

    def save(self):
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_suffix(".tmp")
        pd.to_pickle({"data": self.data, "meta": self.meta}, tmp)
        tmp.replace(self.file)


def merge_bars(old, new):
    """Append/overwrite bars. Returns None when overlapping closes differ >3% (split/bonus -> refetch)."""
    if new is None or not len(new):
        return old
    common = old.index.intersection(new.index)
    common = common[common < pd.Timestamp(ist_now().date())]  # today's bar is still moving
    if len(common):
        diff = float((old.loc[common, "Close"] / new.loc[common, "Close"] - 1).abs().max())
        if diff > 0.03:
            return None
    return pd.concat([old[~old.index.isin(new.index)], new]).sort_index()


def _quote_ok(q, s):
    return bool(q) and all((q.get(k) or 0) > 0 for k in ("open", "high", "low", "close")) and \
        (bool(q.get("volume")) or s.startswith("^"))


def _quote_row(q, d):
    return pd.DataFrame({"Open": [float(q["open"])], "High": [float(max(q["high"], q["close"]))],
                         "Low": [float(min(q["low"], q["close"]))], "Close": [float(q["close"])],
                         "Volume": [float(q["volume"] or 0)]}, index=pd.DatetimeIndex([pd.Timestamp(d)]))


def broker_data(src, names, period, args, live=True):
    """{'SYM.NS': df, '^NSEI': df} from the local database, refreshed through the broker."""
    set_state(msg=f"Connecting to {src.label}")
    if not src.connect():
        raise BrokerAuthError(f"{src.label} login needed - click 'Login {src.label}' on the dashboard "
                              f"or run:  python {Path(__file__).name} login --source {src.name}")
    db = LocalDB(src.name)
    now = ist_now()
    today = now.date()
    need_from = today - timedelta(days=period_days(period))
    syms = list(dict.fromkeys(list(names) + ["^NSEI"]))

    # 1) trading calendar from NIFTY sessions (1 call); today appears once the market has opened
    cal_df = src.history("^NSEI", today - timedelta(days=24), today)
    cal = sorted({d.date() for d in cal_df.index}) if cal_df is not None and len(cal_df) else \
        [d.date() for d in pd.bdate_range(end=today, periods=16)]
    done = now.time() >= MKT_DONE
    complete = [d for d in cal if d < today or done]
    last_c = complete[-1]
    live_now = today in cal and not done
    cut = pd.Timestamp(last_c)

    # 2) what does each symbol need?
    full, gaps, qfill = [], {}, {}
    for s in syms:
        m = db.meta.get(s)
        if s not in db.data or not m or m["from_req"] > need_from.isoformat():
            if m and m.get("empty_until", "") >= today.isoformat():
                continue  # provider had no data recently
            full.append(s)
        elif m["synced"] < last_c.isoformat():
            miss = [d for d in complete if d.isoformat() > m["synced"]]
            if len(miss) == 1:
                qfill[s] = miss[0]
            else:
                gaps[s] = date.fromisoformat(m["synced"])
    log(f"{src.label}: last complete session {last_c}, market {'LIVE' if live_now else 'closed'} | "
        f"new {len(full)}, gap-fill {len(gaps)}, quote-fill {len(qfill)}, up to date "
        f"{len(syms) - len(full) - len(gaps) - len(qfill)}")

    # 3) quotes: fill a single missing (closed) session, patch yesterday's quote-bar close, live candle
    quotes = {}
    if qfill or (live and live_now):
        quotes = src.quotes(syms if live else list(qfill))
    for s in syms:  # yesterday's bar came from a quote (LTP) -> replace close with the official prev close
        m, q = db.meta.get(s), quotes.get(s)
        if m and m.get("qbar") and q and q.get("prev_close") and q["date"].isoformat() > m["qbar"]:
            ts = pd.Timestamp(m["qbar"])
            df = db.data.get(s)
            if df is not None and ts in df.index:
                pc = float(q["prev_close"])
                df.loc[ts, "Close"] = pc
                df.loc[ts, "High"] = max(df.loc[ts, "High"], pc)
                df.loc[ts, "Low"] = min(df.loc[ts, "Low"], pc)
            m.pop("qbar", None)
    for s, d in qfill.items():
        q = quotes.get(s)
        if q and _quote_ok(q, s) and q["date"] == d:
            last_close = float(db.data[s]["Close"].iloc[-1])
            if q.get("prev_close") and abs(float(q["prev_close"]) / last_close - 1) > 0.03:
                full.append(s)  # split / bonus since last sync
                continue
            df = db.data[s]
            db.data[s] = pd.concat([df[df.index < pd.Timestamp(d)], _quote_row(q, d)])
            db.meta[s]["synced"], db.meta[s]["qbar"] = d.isoformat(), d.isoformat()
        else:
            gaps[s] = date.fromisoformat(db.meta[s]["synced"])

    # 4) history: Yahoo bulk first (fast), the broker for whatever is left
    def keep(df):
        return df[df.index <= cut] if df is not None else None

    full = list(dict.fromkeys(full))
    if full or gaps:
        use_yahoo = getattr(args, "backfill", "yahoo") == "yahoo" and yf is not None
        if use_yahoo:
            try:
                if full:
                    got = yahoo_fetch([ykey(s) for s in full], period)
                    for s in list(full):
                        df = keep(got.get(ykey(s)))
                        if df is not None and len(df):
                            db.put(s, df, need_from, min(last_c, df.index[-1].date()))
                            full.remove(s)
                if gaps:
                    yp = yahoo_period((today - min(gaps.values())).days + 10)
                    got = yahoo_fetch([ykey(s) for s in gaps], yp)
                    for s in list(gaps):
                        new = keep(got.get(ykey(s)))
                        if new is None or not len(new):
                            continue
                        merged = merge_bars(db.data[s], new)
                        if merged is None:
                            full.append(s)
                        else:
                            db.data[s] = merged
                            db.meta[s]["synced"] = min(last_c, merged.index[-1].date()).isoformat()
                            db.meta[s].pop("qbar", None)
                        gaps.pop(s)
            except SystemExit as e:
                log(f"Yahoo unavailable ({e}) - using {src.label} history only")
            except Exception as e:
                log(f"Yahoo backfill failed ({type(e).__name__}: {e}) - using {src.label} history only")
        jobs = [(s, None) for s in dict.fromkeys(full)] + list(gaps.items())
        if jobs:
            left = getattr(getattr(src, "lim", None), "left_today", lambda: None)()
            log(f"{src.label} history for {len(jobs)} symbols" + (f" (daily budget left: {left})" if left is not None else ""))
        try:
            for k, (s, d0) in enumerate(jobs):
                if k % 10 == 0:
                    set_state(msg=f"{src.label} history {k}/{len(jobs)}", done=k, total=len(jobs))
                if d0 is not None:
                    new = keep(src.history(s, d0 - timedelta(days=7), today))
                    merged = merge_bars(db.data[s], new) if new is not None else db.data[s]
                    if merged is not None:
                        db.data[s] = merged
                        db.meta[s]["synced"] = last_c.isoformat()
                        db.meta[s].pop("qbar", None)
                        continue
                df = keep(src.history(s, need_from, today))
                if df is not None and len(df):
                    db.put(s, df, need_from, last_c)
                else:
                    db.meta[s] = {"from_req": "9999", "synced": "0000",
                                  "empty_until": (today + timedelta(days=7)).isoformat()}
                    db.data.pop(s, None)
                if k % 100 == 99:
                    db.save()
        except BudgetExhausted as e:
            log(f"{src.label} {e}. Saved progress - run again tomorrow, or use --backfill yahoo.")
    db.save()

    # 5) output (+ today's live candle, kept in memory only)
    out, start_ts = {}, pd.Timestamp(need_from)
    for s in syms:
        df = db.data.get(s)
        if df is None or not len(df):
            continue
        df = df[df.index >= start_ts]
        q = quotes.get(s)
        if live and live_now and q and q["date"] == today and _quote_ok(q, s):
            df = pd.concat([df[df.index < pd.Timestamp(today)], _quote_row(q, today)])
        out[ykey(s)] = df
    log(f"{src.label} data ready: {len(out)} symbols" + (" (with live candle)" if live and live_now else ""))
    DATA_INFO.update(source=src.label, live=bool(live and live_now), last_session=last_c.isoformat())
    return out


def get_data(args, names, period, live=True):
    """Single entry point for scan/backtest data."""
    source = getattr(args, "source", "yahoo") or "yahoo"
    DATA_INFO.clear()
    DATA_INFO.update(source="Yahoo", live=False)
    if source == "yahoo":
        refresh = bool(getattr(args, "refresh", False))
        args.refresh = False  # --refresh applies to the first scan only
        return download([ykey(s) for s in names] + ["^NSEI"], period, refresh=refresh, live=live)
    src = make_source(source)
    try:
        return broker_data(src, names, period, args, live)
    except BrokerAuthError:
        if getattr(args, "interactive", False) and sys.stdin and sys.stdin.isatty():
            cli_login(source)
            return broker_data(make_source(source), names, period, args, live)
        raise


# ----------------------------------------------------------------------------------------------
# INDICATORS
# ----------------------------------------------------------------------------------------------
def _ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def _pivots(src, k):
    rm = pd.Series(src).rolling(2 * k + 1, center=True).max().to_numpy()
    return np.nonzero(src == rm)[0]  # NaN at edges -> right-edge highs are unconfirmed


def prepare(df):
    O, H, L, C, V = (df[c].to_numpy(dtype=float) for c in ["Open", "High", "Low", "Close", "Volume"])
    n = len(C)
    prev = np.r_[C[0], C[:-1]]
    tr = np.maximum(H - L, np.maximum(np.abs(H - prev), np.abs(L - prev)))
    e = {p: _ema(C, p) for p in (20, 50, 100, 200)}
    src = H if P["level"] == "high" else np.maximum(O, C)
    sp = P["support_ema"]
    sup_per = next((p for p in (sp, 50, 20) if p <= sp and n >= p * 1.2), 20)
    if sup_per not in e:
        e[sup_per] = _ema(C, sup_per)
    return dict(
        O=O, H=H, L=L, C=C, V=V, n=n, e=e, src=src, dates=df.index,
        atr=pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy(),
        piv=_pivots(src, P["pivot_k"]), piv3=_pivots(src, 3),
        vavg=pd.Series(V).rolling(20, min_periods=5).mean().shift(1).to_numpy(),
        turn=pd.Series(C * V).rolling(20, min_periods=5).mean().to_numpy(),
        sup_per=sup_per, sup=e[sup_per],
    )


def trend_ok(a, t):
    C, e = a["C"], a["e"]
    if a["n"] >= 120:
        return C[t] > e[50][t] > e[100][t]
    return C[t] > e[20][t] > e[50][t]


# ----------------------------------------------------------------------------------------------
# PATTERN DETECTION
# ----------------------------------------------------------------------------------------------
def detect(a, t, mode="scan"):
    """mode='scan' -> BREAKOUT / RETEST / NEAR on bar t.  mode='bt' -> only a first close above R on bar t."""
    H, L, C, src, Es = a["H"], a["L"], a["C"], a["src"], a["sup"]
    piv = a["piv"]
    ema_tol = P["ema_tol"] * (2 if a["n"] < 120 else 1)  # young listings: no real EMA100 yet -> looser
    cands = piv[(piv >= t - P["max_base"]) & (piv <= t - P["min_base"])]
    if len(cands) == 0 or not trend_ok(a, t):
        return None
    for i in cands:  # earliest first -> the longest valid base wins (true High-1)
        i = int(i)
        R = src[i]
        pre0 = max(0, i - P["pre_lookback"])
        if i > pre0:
            prior = src[pre0:i].max()
            if prior > R * (1 + P["dom_tol"]):
                continue  # not a major high
            R = max(R, prior)
        above = np.nonzero(C[i + 1:t + 1] > R * (1 + P["bo_buf"]))[0]
        b = i + 1 + int(above[0]) if len(above) else None
        if mode == "bt" and b != t:
            continue
        end = b if b is not None else t + 1
        if end - i < P["min_base"]:
            continue
        bs = slice(i + 1, end)
        if P["level"] == "high" and H[bs].max() > R * (1 + P["wick_tol"]):
            continue
        j = i + 1 + int(np.argmin(L[bs]))
        depth = (R - L[j]) / R
        if not (P["min_depth"] <= depth <= P["max_depth"]):
            continue
        if L[j] < Es[j] * (1 - ema_tol):
            continue  # support EMA broken
        closes_below = int(np.sum(C[bs] < Es[bs] * (1 - P["close_below_tol"])))
        if closes_below > P["max_closes_below"]:
            continue
        # ---- status ----
        if b is not None:
            ds = t - b
            if ds < P["fresh_days"]:
                if C[t] <= R:
                    continue  # breakout already failed
                status = "BREAKOUT"
            elif mode == "scan" and ds <= P["retest_days"]:
                recent_low = L[max(b + 1, t - 2):t + 1].min()
                if recent_low <= R * (1 + P["retest_zone"]) and C[t] >= R * (1 - P["retest_hold"]):
                    status = "RETEST"
                else:
                    continue
            else:
                continue
        else:
            if mode == "scan" and C[t] >= R * (1 - P["near_pct"]) and C[t] > a["e"][20][t]:
                status = "NEAR"
            else:
                continue
        touches, last = 0, i  # distinct re-tests of R: a swing high near R after a real dip (>=5%)
        for p in a["piv3"][(a["piv3"] > i + P["pivot_k"]) & (a["piv3"] < end)]:
            if src[p] >= R * (1 - P["touch_tol"]) and L[last:p].min() <= R * 0.95:
                touches, last = touches + 1, p
        return dict(i=i, j=j, b=b, R=float(R), depth=float(depth), status=status,
                    closes_below=closes_below, touches=touches, base_days=int(end - i))
    return None


# ----------------------------------------------------------------------------------------------
# TRADE PLAN + SCORE
# ----------------------------------------------------------------------------------------------
def support_label(a, j):
    L, e = a["L"], a["e"]
    best = None
    for p in (20, 50, 100, 200):
        if a["n"] < p * 1.2 and p != a["sup_per"]:
            continue
        d = (L[j] - e[p][j]) / e[p][j]
        if best is None or abs(d) < abs(best[1]):
            best = (p, d)
    p, d = best
    return f"EMA{p} {d * 100:+.1f}%"


def trade_plan(a, s, t):
    C, L = a["C"], a["L"]
    R, atr = s["R"], a["atr"][t]
    stop = R - P["stop_atr"] * atr
    entry = R * (1 + P["bo_buf"]) if s["status"] == "NEAR" else C[t]
    if entry - stop <= entry * 0.005:
        stop = entry * 0.98
    risk = entry - stop
    t1 = entry + P["tp1_r"] * risk
    mm = R + (R - L[s["j"]])
    t2 = mm if mm > t1 * 1.01 else entry + 3 * risk
    return entry, stop, t1, t2, risk / entry * 100


def score(a, s, t, vol_x, rs):
    C, H, L, e = a["C"], a["H"], a["L"], a["e"]
    sc = min(vol_x / 2.0, 1.0) * 25                                          # volume surge (2x = full)
    sc += 5 * sum([e[20][t] > e[50][t], e[50][t] > e[100][t],
                   e[100][t] > e[200][t], C[t] > e[200][t]])                  # EMA stack
    j = s["j"]
    dist = (L[j] - a["sup"][j]) / a["sup"][j]
    sc += 15 if dist <= 0.05 else (8 if dist <= 0.10 else 3)                   # pullback hugged the EMA
    sc += 10 if s["base_days"] >= 30 else (6 if s["base_days"] >= 20 else 3)  # base length
    sc += 10 if 0.12 <= s["depth"] <= 0.30 else 5                             # healthy depth
    bar = s["b"] if s["b"] is not None else t
    rng = H[bar] - L[bar]
    cp = (C[bar] - L[bar]) / rng if rng > 0 else 0.5
    sc += 10 if cp >= 0.7 else (5 if cp >= 0.5 else 0)                         # strong close
    if rs is not None:
        sc += 10 if rs > 10 else (6 if rs > 0 else 0)                          # beats NIFTY (3M)
    return int(round(sc))


def chart_payload(a, s):
    n = a["n"]
    start = max(0, min(s["i"] - 50, n - 180))
    sl = slice(start, n)
    ds = [d.strftime("%Y-%m-%d") for d in a["dates"][sl]]
    out = {"t": ds}
    for k, arr in (("o", a["O"]), ("h", a["H"]), ("l", a["L"]), ("c", a["C"])):
        out[k] = [f2(x) for x in arr[sl]]
    out["v"] = [int(x) for x in a["V"][sl]]
    for p in (20, 50, 100, 200):
        if n >= p * 1.2 or p == a["sup_per"]:
            out[f"e{p}"] = [f2(x) for x in a["e"][p][sl]]
    return out


def build_row(sym, name, a, s, nifty_c):
    t = a["n"] - 1
    C, V, dates = a["C"], a["V"], a["dates"]
    bar = s["b"] if s["b"] is not None and s["status"] == "BREAKOUT" else t
    va = a["vavg"][bar]
    vol_x = float(V[bar] / va) if va and va > 0 else 0.0
    rs = None
    if t >= 63 and nifty_c is not None:
        nc = nifty_c.reindex(dates, method="ffill").to_numpy()
        if np.isfinite(nc[t]) and np.isfinite(nc[t - 63]) and nc[t - 63] > 0:
            rs = ((C[t] / C[t - 63]) - (nc[t] / nc[t - 63])) * 100
    entry, stop, t1, t2, risk_pct = trade_plan(a, s, t)
    note = []
    if s["status"] == "BREAKOUT" and risk_pct > P["max_risk_pct"]:
        note.append("Extended: wait for retest of R")
    if s["status"] == "BREAKOUT" and vol_x < 1.2:
        note.append("Weak volume breakout")
    if a["n"] < 150:
        note.append(f"Young listing ({a['n']} bars): support checked on EMA{a['sup_per']}")
    if s["touches"] >= 1:
        note.append(f"R tested {s['touches'] + 1}x before")
    fd = lambda k: dates[k].strftime("%Y-%m-%d") if k is not None else None
    return dict(
        sym=sym, name=name, status=s["status"], score=score(a, s, t, vol_x, rs),
        close=f2(C[t]), chg=f2((C[t] / C[t - 1] - 1) * 100) if t else None,
        R=f2(s["R"]), dist=f2((C[t] / s["R"] - 1) * 100),
        h1_date=fd(s["i"]), low_date=fd(s["j"]), bo_date=fd(s["b"]),
        days_since_bo=(t - s["b"]) if s["b"] is not None else None,
        base_days=s["base_days"], depth=f2(s["depth"] * 100, 1), pullback_low=f2(a["L"][s["j"]]),
        support=support_label(a, s["j"]), touches=s["touches"], closes_below=s["closes_below"],
        vol_x=f2(vol_x), rs=f2(rs, 1), atr=f2(a["atr"][t]),
        turnover_cr=f2(a["turn"][t] / 1e7, 1),
        entry=f2(entry), stop=f2(stop), t1=f2(t1), t2=f2(t2), risk_pct=f2(risk_pct, 1),
        note=" | ".join(note), last_date=fd(t), chart=chart_payload(a, s),
    )


def liquid(a, t):
    if not (a["C"][t] > P["min_price"] and a["V"][t] >= P["min_day_vol"]):
        return False
    return P["min_turnover_cr"] <= 0 or (a["turn"][t] or 0) >= P["min_turnover_cr"] * 1e7


# ----------------------------------------------------------------------------------------------
# SCAN
# ----------------------------------------------------------------------------------------------
def nifty_info(df):
    if df is None or len(df) < 60:
        return None, None
    c = df["Close"]
    e20, e50 = c.ewm(span=20, adjust=False).mean(), c.ewm(span=50, adjust=False).mean()
    info = dict(close=f2(c.iloc[-1]), chg=f2((c.iloc[-1] / c.iloc[-2] - 1) * 100), ema20=f2(e20.iloc[-1]),
                ema50=f2(e50.iloc[-1]), above50=bool(c.iloc[-1] > e50.iloc[-1]),
                above20=bool(c.iloc[-1] > e20.iloc[-1]), date=c.index[-1].strftime("%Y-%m-%d"))
    return info, c


WATCH = {"day": None, "ts": 0, "syms": {}}  # stocks near a setup, refreshed by every full scan
WATCH_NEAR = 0.15                              # watchlist = valid base within 15% below R (or already a hit)


def near_watch(a, t):
    old = P["near_pct"]
    P["near_pct"] = WATCH_NEAR
    try:
        return detect(a, t, "scan") is not None
    finally:
        P["near_pct"] = old


def run_scan(args, quick=False):
    """Full scan of the whole universe, or quick=True: only the watchlist from today's full scan."""
    t0 = time.time()
    today = ist_now().date().isoformat()
    if quick and (WATCH["day"] != today or not WATCH["syms"]):
        quick = False
    kind = "quick" if quick else "full"
    set_state(running=True, job="scan", kind=kind, error=None,
              msg="Quick rescan of watchlist" if quick else "Loading symbol list", done=0, total=0)
    try:
        names = dict(WATCH["syms"]) if quick else load_universe(args)
        data = get_data(args, names, args.period or "3y", live=True)
        ninfo, nclose = nifty_info(data.get("^NSEI"))
        rows, scanned, total, watch = [], 0, len(names), {}
        set_state(msg="Scanning patterns", done=0, total=total)
        for k, (sym, name) in enumerate(names.items()):
            if k % 50 == 0:
                set_state(done=k, msg=f"Scanning {k}/{total}")
            df = data.get(f"{sym}.NS")
            if df is None or len(df) < P["min_bars"]:
                continue
            try:
                a = prepare(df)
                t = a["n"] - 1
                ok_liq = liquid(a, t)
                scanned += int(bool(ok_liq))
                s = detect(a, t, "scan")
                if s and ok_liq:
                    rows.append(build_row(sym, name, a, s, nclose))
                if not quick and a["C"][t] > P["min_price"] and (s or near_watch(a, t)):
                    watch[sym] = name
            except Exception as e:
                log(f"  {sym}: {e}")
        order = {"BREAKOUT": 0, "RETEST": 1, "NEAR": 2}
        rows.sort(key=lambda r: (order[r["status"]], -r["score"]))
        last = max((r["last_date"] for r in rows), default=datetime.now().strftime("%Y-%m-%d"))
        if not quick:
            WATCH.update(day=today, ts=time.time(), syms=watch)
        out = dict(scan_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"), data_date=last, kind=kind,
                   watch_size=len(WATCH["syms"]), source=DATA_INFO.get("source", "Yahoo"),
                   live=DATA_INFO.get("live", False),
                   universe=total, downloaded=len(data) - (1 if "^NSEI" in data else 0),
                   scanned_liquid=scanned, secs=round(time.time() - t0, 1), nifty=ninfo,
                   params={k: v for k, v in P.items()}, rows=rows,
                   counts={s: sum(r["status"] == s for r in rows) for s in order})
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        day = last
        (OUT_DIR / f"scan_{day}.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
        flat = pd.DataFrame([{k: v for k, v in r.items() if k != "chart"} for r in rows])
        flat.to_csv(OUT_DIR / f"scan_{day}.csv", index=False, encoding="utf-8")
        log(f"{kind.title()} scan done in {out['secs']}s: {scanned} liquid stocks -> "
            f"{out['counts']['BREAKOUT']} breakout, {out['counts']['RETEST']} retest, {out['counts']['NEAR']} near")
        for r in rows[:25]:
            log(f"  {r['status']:<8} {r['sym']:<14} score {r['score']:>3}  close {r['close']:>9}  R {r['R']:>9}  "
                f"vol {r['vol_x']}x  stop {r['stop']}  risk {r['risk_pct']}%")
        set_state(msg=f"Done: {len(rows)} setups", done=total, finished_at=time.time())
        return out
    except (SystemExit, BrokerError) as e:
        set_state(error=str(e), msg="Failed")
        log(str(e))
    except Exception as e:
        set_state(error=f"{type(e).__name__}: {e}", msg="Failed")
        traceback.print_exc()
    finally:
        set_state(running=False)


# ----------------------------------------------------------------------------------------------
# SMC SCANNER (dashboard tab "SMC"): bullish BOS / CHoCH, first retest of a bullish order block,
# first retest of a bullish FVG, new bullish FVG, bearish CHoCH warning. Daily / 1h / 15m / 5m bars.
# Mechanical rules, no look-ahead (a swing is only known `swing` bars after it formed).
# ----------------------------------------------------------------------------------------------
SMC_SETUPS = [("choch_bull", "Bullish CHoCH"), ("bos_bull", "Bullish BOS"), ("ob_retest", "OB retest"),
              ("fvg_retest", "FVG retest"), ("fvg_new", "New FVG"), ("choch_bear", "Bearish CHoCH")]
SMC_ORDER = {k: i for i, (k, _) in enumerate(SMC_SETUPS)}
_NI = "https://niftyindices.com/IndexConstituent/ind_%slist.csv"
SMC_LISTS = {
    "nifty50": _NI % "nifty50", "nifty100": _NI % "nifty100", "nifty200": _NI % "nifty200",
    "nifty500": _NI % "nifty500", "midcap150": _NI % "niftymidcap150", "smallcap250": _NI % "niftysmallcap250",
    "fno": "https://nsearchives.nseindia.com/content/fo/fo_mktlots.csv",
}
SMC_UNIVERSES = list(SMC_LISTS) + ["all", "breakout"]
SMC_INTRA = {"1h": ("6mo", 60), "15m": ("1mo", 15), "5m": ("5d", 5)}  # Yahoo: interval -> (period, minutes)
SMC_INDEX_ROWS = {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50", "SENSEX", "BANKEX"}
SMC_LOOKBACK = 300  # bars analysed per chart


def _parse_index_csv(text):
    """niftyindices constituents (Company Name,Industry,Symbol,...) or NSE fo_mktlots.csv -> {SYM: name}."""
    rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    if not rows:
        return {}
    hdr = [h.upper() for h in rows[0]]
    out = {}
    if "SYMBOL" in hdr and "COMPANY NAME" in hdr:
        si, ni = hdr.index("SYMBOL"), hdr.index("COMPANY NAME")
        for r in rows[1:]:
            if len(r) > si and r[si]:
                out[r[si].upper()] = r[ni] if len(r) > ni else r[si]
    elif len(hdr) > 1 and hdr[0].startswith("UNDERLYING") and hdr[1] == "SYMBOL":
        for r in rows[1:]:
            if len(r) > 1 and r[1] and r[1].upper() != "SYMBOL" and r[1].upper() not in SMC_INDEX_ROWS:
                out[r[1].upper()] = r[0].title()
    return out


def smc_universe(name, symbols=None, source="yahoo"):
    if symbols:
        syms = [s.strip().upper().replace(".NS", "") for s in re.split(r"[,\s]+", symbols) if s.strip()]
        return {s: s for s in syms}
    if name == "all":
        return fetch_nse_equity_list(source)
    if name == "breakout":  # the stocks in your latest breakout scan
        files = sorted(OUT_DIR.glob("scan_*.json"), reverse=True)
        if not files:
            raise SystemExit("No breakout scan saved yet - run the Breakout scan first, or pick another list.")
        rows = json.loads(files[0].read_text(encoding="utf-8")).get("rows") or []
        if not rows:
            raise SystemExit("Your latest breakout scan has no stocks - pick another list.")
        return {r["sym"]: r.get("name") or r["sym"] for r in rows}
    if name not in SMC_LISTS:
        raise SystemExit(f"Unknown stock list '{name}'")
    url, cache = SMC_LISTS[name], OUT_DIR / "lists" / f"{name}.csv"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/csv,*/*",
                                                   "Referer": "https://www.nseindia.com/"})
        text = urllib.request.urlopen(req, timeout=20, context=SSL_CTX).read().decode("utf-8-sig", "ignore")
        names = _parse_index_csv(text)
        if len(names) >= 10:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(text, encoding="utf-8")
            log(f"{name} list downloaded: {len(names)} stocks")
            return names
    except Exception as e:
        log(f"{name} list download failed: {e}")
    if cache.exists():
        names = _parse_index_csv(cache.read_text(encoding="utf-8-sig"))
        if names:
            log(f"Using saved {name} list: {len(names)} stocks")
            return names
    raise SystemExit(f"Could not download the {name} list. Open {url} in your browser, save the file as "
                     f"{cache} and run the SMC scan again.")


def smc_intraday(tickers, interval):
    """Completed intraday candles from Yahoo (naive IST index), session 09:15-15:30 only."""
    if yf is None:
        raise SystemExit("yfinance missing ->  pip install yfinance")
    period, mins = SMC_INTRA[interval]
    now = ist_now().replace(tzinfo=None)
    need, out, B = ["Open", "High", "Low", "Close", "Volume"], {}, 100
    log(f"Downloading {len(tickers)} tickers ({interval}, {period}) from Yahoo ...")
    for k in range(0, len(tickers), B):
        batch = tickers[k:k + B]
        set_state(msg=f"Yahoo {interval} download {min(k + B, len(tickers))}/{len(tickers)}", done=k, total=len(tickers))
        try:
            df = yf.download(batch, period=period, interval=interval, group_by="ticker", auto_adjust=False,
                             actions=False, threads=True, progress=False, prepost=False)
        except Exception as e:
            log(f"  batch error: {e}")
            continue
        if df is None or df.empty:
            continue
        multi = isinstance(df.columns, pd.MultiIndex)
        top = set(df.columns.get_level_values(0)) if multi else set()
        for t in batch:
            sub = df[t] if multi and t in top else (df if not multi and len(batch) == 1 else None)
            if sub is None or any(c not in sub.columns for c in need):
                continue
            d = sub[need].dropna(subset=["Open", "High", "Low", "Close"])
            d = d[(d[["Open", "High", "Low", "Close"]] > 0).all(axis=1)]
            if d.empty:
                continue
            idx = pd.to_datetime(d.index)
            if getattr(idx, "tz", None) is not None:
                idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
            d = d.copy()
            d.index = idx
            d = d[~d.index.duplicated(keep="last")].sort_index()
            tm = d.index.hour * 60 + d.index.minute
            d = d[(tm >= 9 * 60 + 15) & (tm < 15 * 60 + 30)]
            close_dt = d.index.normalize() + pd.Timedelta(hours=15, minutes=30)
            end = (d.index + pd.Timedelta(minutes=mins)).where(d.index + pd.Timedelta(minutes=mins) < close_dt, close_dt)
            d = d[end <= now]  # only candles that have finished
            d["Volume"] = d["Volume"].fillna(0)
            if len(d):
                out[t] = d.astype(float)
        time.sleep(0.4)
    return out


def _smc_swings(H, L, k):
    hs, ls = set(), set()
    for i in range(k, len(H) - k):
        if H[i] > max(H[i - k:i]) and H[i] >= max(H[i + 1:i + k + 1]):
            hs.add(i)
        if L[i] < min(L[i - k:i]) and L[i] <= min(L[i + 1:i + k + 1]):
            ls.add(i)
    return hs, ls


def _smc_structure(H, L, C, k):
    """Walk bars in order with only confirmed swings. A close through the last unbroken swing high (low)
    is a bullish (bearish) break: CHoCH if against the trend so far, BOS if with it."""
    hs, ls = _smc_swings(H, L, k)
    last_hi = last_lo = None
    trend, ev = None, []
    for j in range(len(C)):
        i = j - k
        if i in hs:
            last_hi = [H[i], i, False]
        if i in ls:
            last_lo = [L[i], i, False]
        if last_hi and not last_hi[2] and C[j] > last_hi[0]:
            ev.append(dict(kind="choch" if trend == "bear" else "bos", dir="bull", idx=j, level=last_hi[0], sw=last_hi[1]))
            last_hi[2], trend = True, "bull"
        if last_lo and not last_lo[2] and C[j] < last_lo[0]:
            ev.append(dict(kind="choch" if trend == "bull" else "bos", dir="bear", idx=j, level=last_lo[0], sw=last_lo[1]))
            last_lo[2], trend = True, "bear"
    return ev, last_hi, last_lo, trend


def _first_touch_now(H, L, C, start, top, bottom):
    """The LAST bar is the first after `start` to trade into [bottom, top], and it closed above bottom."""
    last = len(C) - 1
    if last <= start:
        return False
    if any(L[k] <= top for k in range(start + 1, last)):
        return False
    return L[last] <= top and C[last] > bottom


def find_smc(O, H, L, C, swing=2, recent=3, min_gap_pct=0.1):
    """-> (setups, info, events, zones). Indices refer to the arrays passed in."""
    ev, last_hi, last_lo, trend = _smc_structure(H, L, C, swing)
    last = len(C) - 1
    tags, info = [], dict(trend=trend, swing_high=last_hi[0] if last_hi else None,
                          swing_low=last_lo[0] if last_lo else None)
    for e in ev:
        if e["idx"] > last - recent:
            key = f"{e['kind']}_{e['dir']}"
            if key in SMC_ORDER and key not in tags:
                tags.append(key)
                if e["dir"] == "bull":
                    info["broke"] = e["level"]
    zones = {}
    for e in reversed([e for e in ev if e["dir"] == "bull"]):
        lo_i = min(range(e["sw"], e["idx"]), key=lambda x: L[x])
        k = next((b for b in range(lo_i, max(-1, lo_i - 6), -1) if C[b] < O[b]), lo_i)
        ob_lo, ob_hi = L[k], H[k]
        if any(C[x] < ob_lo for x in range(e["idx"], last)):
            continue  # a close went through it: dead
        if _first_touch_now(H, L, C, e["idx"], ob_hi, ob_lo):
            tags.append("ob_retest")
            zones["ob"] = dict(low=ob_lo, high=ob_hi, idx=k)
            info["stop"] = ob_lo
            break
    gaps = [dict(idx=i, low=H[i - 2], high=L[i]) for i in range(2, len(C))
            if L[i] > H[i - 2] and (L[i] - H[i - 2]) / C[i] * 100 >= min_gap_pct]
    for g in reversed(gaps):
        if _first_touch_now(H, L, C, g["idx"], g["high"], g["low"]):
            tags.append("fvg_retest")
            zones["fvg"] = g
            info.setdefault("stop", g["low"])
            break
    for g in reversed(gaps):
        if g["idx"] > last - recent and all(L[x] > g["high"] for x in range(g["idx"] + 1, last + 1)):
            tags.append("fvg_new")
            zones.setdefault("fvg", g)
            break
    return tags, info, ev, zones


def _fmt_vol(v):
    v = float(v or 0)
    return f"{v / 1e7:.2f}Cr" if v >= 1e7 else f"{v / 1e5:.2f}L" if v >= 1e5 else f"{v / 1e3:.1f}K" if v >= 1e3 else f"{v:.0f}"


def smc_drawings(O, H, L, C, V, swing, ev, trend, w0, tkey, idx, max_ob=3, max_fvg=4):
    """Everything the SMC chart draws, LuxAlgo / Flux style, clipped to the chart window [w0, n):
    structure lines (swing -> break, label BOS/CHoCH), swing labels (HH/HL/LH/LL), live order-block boxes
    (bull + bear, with volume), unfilled FVG boxes (bull + bear), Strong/Weak high and low lines."""
    n = len(C)
    T = lambda i: tkey(idx[max(i, w0)])
    out = dict(lines=[], swings=[], boxes=[], levels=[])
    for e in ev[-12:]:  # last 12 breaks, like LuxAlgo's "present" mode
        if e["idx"] >= w0:
            out["lines"].append(dict(t0=T(e["sw"]), t1=T(e["idx"]), p=f2(e["level"]), kind=e["kind"], dir=e["dir"]))
    hs, ls = _smc_swings(H, L, swing)
    hs = sorted(i for i in hs if i + swing < n)
    ls = sorted(i for i in ls if i + swing < n)
    for arr, src, up, dn, hi in ((hs, H, "HH", "LH", True), (ls, L, "HL", "LL", False)):
        lab = [dict(t=T(i), p=f2(src[i]), label=up if src[i] > src[q] else dn, hi=hi)
               for q, i in zip(arr, arr[1:]) if i >= w0]
        out["swings"] += lab[-8:]  # last 8 swing highs and 8 swing lows
    # order blocks (only those not broken by a close)
    obs = {"bull": [], "bear": []}
    seen = set()
    for e in reversed(ev):
        d = e["dir"]
        if len(obs[d]) >= max_ob:
            continue
        rng = range(e["sw"], e["idx"])
        if not len(rng):
            continue
        if d == "bull":
            x = min(rng, key=lambda j: L[j])
            k = next((b for b in range(x, max(-1, x - 6), -1) if C[b] < O[b]), x)
            dead = any(C[j] < L[k] for j in range(e["idx"], n))
        else:
            x = max(rng, key=lambda j: H[j])
            k = next((b for b in range(x, max(-1, x - 6), -1) if C[b] > O[b]), x)
            dead = any(C[j] > H[k] for j in range(e["idx"], n))
        if dead or (d, k) in seen:
            continue
        seen.add((d, k))
        vol = sum(V[k:min(k + 3, n)])
        tot = sum(V[max(0, k - 20):k + 1]) or 1
        obs[d].append(dict(t0=T(k), t1=None, lo=f2(L[k]), hi=f2(H[k]), type="ob", dir=d,
                           label=f"{_fmt_vol(vol)} ({vol / tot * 100:.0f}%)"))
    out["boxes"] += obs["bull"] + obs["bear"]
    # fair value gaps that are still open
    fv = {"bull": [], "bear": []}
    for i in range(n - 1, 1, -1):
        if L[i] > H[i - 2] and (L[i] - H[i - 2]) / C[i] * 100 >= 0.1 and len(fv["bull"]) < max_fvg:
            if all(L[j] > H[i - 2] for j in range(i + 1, n)):
                fv["bull"].append(dict(t0=T(i - 1), t1=None, lo=f2(H[i - 2]), hi=f2(L[i]), type="fvg", dir="bull", label="FVG"))
        if H[i] < L[i - 2] and (L[i - 2] - H[i]) / C[i] * 100 >= 0.1 and len(fv["bear"]) < max_fvg:
            if all(H[j] < L[i - 2] for j in range(i + 1, n)):
                fv["bear"].append(dict(t0=T(i - 1), t1=None, lo=f2(H[i]), hi=f2(L[i - 2]), type="fvg", dir="bear", label="FVG"))
        if len(fv["bull"]) >= max_fvg and len(fv["bear"]) >= max_fvg:
            break
    out["boxes"] = [b for b in out["boxes"]] + fv["bull"] + fv["bear"]
    if hs:
        i = hs[-1]
        out["levels"].append(dict(t0=T(i), p=f2(H[i]), dir="bear", label="Strong High" if trend == "bear" else "Weak High"))
    if ls:
        i = ls[-1]
        out["levels"].append(dict(t0=T(i), p=f2(L[i]), dir="bull", label="Strong Low" if trend == "bull" else "Weak Low"))
    return out


def smc_row(sym, name, df, interval, opts):
    df = df.iloc[-SMC_LOOKBACK:]
    O, H, L, C, V = (df[c].to_numpy(dtype=float).tolist() for c in ["Open", "High", "Low", "Close", "Volume"])
    n = len(C)
    if n < 4 * opts["swing"] + 20:
        return None
    tags, info, ev, zones = find_smc(O, H, L, C, opts["swing"], opts["recent"], opts["min_gap"])
    if not tags:
        return None
    daily = interval == "1d"
    tkey = (lambda ts: ts.strftime("%Y-%m-%d")) if daily else (lambda ts: int(pd.Timestamp(ts).timestamp()))
    idx = df.index
    close = C[-1]
    stop = info.get("stop")
    if stop is None and info.get("swing_low") is not None and info["swing_low"] < close:
        stop = info["swing_low"]
    if tags == ["choch_bear"]:
        stop = None  # warning only: no long plan
    entry = close
    risk = entry - stop if stop is not None else None
    if risk is not None and risk <= entry * 0.002:
        stop = risk = None
    w0 = max(0, n - 200)
    c_full = pd.Series(df["Close"].to_numpy(dtype=float))
    chart = {"t": [tkey(x) for x in idx[w0:]]}
    for k, arr in (("o", O), ("h", H), ("l", L), ("c", C)):
        chart[k] = [f2(x) for x in arr[w0:]]
    chart["v"] = [int(x) for x in V[w0:]]
    for p in (20, 50):
        chart[f"e{p}"] = [f2(x) for x in c_full.ewm(span=p, adjust=False).mean().to_numpy()[w0:]]
    events = [dict(time=tkey(idx[e["idx"]]), kind=e["kind"], dir=e["dir"], level=f2(e["level"]))
              for e in ev if e["idx"] >= w0][-8:]
    zz = {}
    for kz, z in zones.items():
        zz[kz] = dict(low=f2(z["low"]), high=f2(z["high"]), formed=tkey(idx[z["idx"]]) if z["idx"] >= w0 else None,
                      date=str(idx[z["idx"]])[:10 if daily else 16])
    vavg = float(np.mean(V[-20:])) if n >= 20 else float(np.mean(V))
    return dict(
        sym=sym, name=name, setups=sorted(tags, key=lambda x: SMC_ORDER[x]), rank=min(SMC_ORDER[x] for x in tags),
        close=f2(close), chg=f2((C[-1] / C[-2] - 1) * 100) if n > 1 else None, trend=info["trend"],
        broke=f2(info.get("broke")), swing_high=f2(info["swing_high"]), swing_low=f2(info["swing_low"]),
        ob=zz.get("ob"), fvg=zz.get("fvg"),
        zone_low=f2((zz.get("ob") or zz.get("fvg") or {}).get("low")),
        entry=f2(entry), stop=f2(stop), t1=f2(entry + 2 * risk) if risk else None,
        risk_pct=f2(risk / entry * 100, 1) if risk else None, avg_vol=int(vavg),
        last_date=str(idx[-1])[:16] if not daily else idx[-1].strftime("%Y-%m-%d"),
        events=events, chart=chart,
        draw=smc_drawings(O, H, L, C, V, opts["swing"], ev, info["trend"], w0, tkey, idx))


SMC_KEEP = 60          # SMC result files (.json, with charts) kept; the .csv tables are kept forever


def smc_tag(day, iv, universe):
    return f"{day}_{iv}_{re.sub(r'[^a-z0-9]', '', str(universe or 'custom').lower()) or 'custom'}"


def smc_files():
    """Saved SMC scans, newest day first: [{f, date, iv, u}]. Old names (smc_<date>_<iv>.json) still work."""
    out = []
    for f in OUT_DIR.glob("smc_*.json"):
        parts = f.stem[4:].split("_")
        if len(parts) >= 2 and re.match(r"^\d{4}-\d\d-\d\d$", parts[0]):
            out.append({"f": f.stem[4:], "date": parts[0], "iv": parts[1], "u": parts[2] if len(parts) > 2 else "",
                        "m": f.stat().st_mtime})
    out.sort(key=lambda x: (x["date"], x["m"]), reverse=True)
    return out


def smc_prune():
    for x in smc_files()[SMC_KEEP:]:
        (OUT_DIR / f"smc_{x['f']}.json").unlink(missing_ok=True)


def run_smc(args, opts=None):
    opts = dict(opts or {})
    t0 = time.time()
    iv = opts.get("interval", "1d")
    set_state(running=True, job="smc", kind="smc", error=None, msg="Loading stock list", done=0, total=0)
    try:
        names = smc_universe(opts.get("universe", "nifty200"), opts.get("symbols"), getattr(args, "source", "yahoo"))
        if iv == "1d":
            data = get_data(args, names, getattr(args, "period", None) or "3y", live=True)
        else:
            si = tab_src("smc")
            DATA_INFO.clear()
            DATA_INFO.update(source={"yahoo": "Yahoo"}.get(si) or POS_LABEL.get(si, si), live=False)
            data = intraday_data(names, iv, si, "SMC")
        rows, scanned, total = [], 0, len(names)
        cut = pd.Timestamp(opts["_auto_day"]) + pd.Timedelta(days=1) if opts.get("_auto_day") else None
        set_state(msg="Finding SMC setups", done=0, total=total)
        for k, (sym, name) in enumerate(names.items()):
            if k % 50 == 0:
                set_state(done=k, msg=f"SMC {k}/{total}")
            df = data.get(ykey(sym))
            if df is not None and cut is not None:
                df = df[df.index < cut]      # auto daily scan: exactly that session's close, no later candles
            if df is None or len(df) < 30:
                continue
            c, v = float(df["Close"].iloc[-1]), float(df["Volume"].iloc[-1])
            if c <= P["min_price"] or (iv == "1d" and v < P["min_day_vol"]):
                continue
            scanned += 1
            try:
                r = smc_row(sym, name, df, iv, opts)
                if r:
                    rows.append(r)
            except Exception as e:
                log(f"  {sym}: {e}")
        rows.sort(key=lambda r: (r["rank"], -(r["close"] or 0) * r["avg_vol"]))
        last = max((r["last_date"] for r in rows), default=ist_now().strftime("%Y-%m-%d"))
        out = dict(scan_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"), data_date=last, interval=iv,
                   universe_name=opts.get("universe") if not opts.get("symbols") else "custom",
                   universe=total, downloaded=len([t for t in data if not t.startswith("^")]),
                   scanned_liquid=scanned, secs=round(time.time() - t0, 1),
                   source=DATA_INFO.get("source", "Yahoo"), live=DATA_INFO.get("live", False),
                   opts={k: opts.get(k) for k in ("swing", "recent", "min_gap")}, rows=rows,
                   counts={k: sum(k in r["setups"] for r in rows) for k in SMC_ORDER})
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        tag = smc_tag(str(last)[:10], iv, out["universe_name"])
        out["file"] = tag
        (OUT_DIR / f"smc_{tag}.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
        pd.DataFrame([{k: v for k, v in r.items() if k not in ("chart", "events")} for r in rows]) \
            .to_csv(OUT_DIR / f"smc_{tag}.csv", index=False, encoding="utf-8")
        smc_prune()
        if opts.get("_auto_day"):
            AUTO.update(smc_last=opts["_auto_day"], smc_note="")
            save_auto()
        log(f"SMC scan ({iv}) done in {out['secs']}s: {scanned} liquid stocks -> {len(rows)} setups " +
            ", ".join(f"{out['counts'][k]} {lbl}" for k, lbl in SMC_SETUPS if out["counts"][k]))
        set_state(msg=f"SMC done: {len(rows)} setups", done=total, finished_at=time.time())
        return out
    except (SystemExit, BrokerError) as e:
        set_state(error=str(e), msg="Failed")
        log(str(e))
        if opts.get("_auto_day"):
            AUTO["smc_note"] = f"Auto SMC failed: {e}"[:160]
    except Exception as e:
        set_state(error=f"{type(e).__name__}: {e}", msg="Failed")
        traceback.print_exc()
    finally:
        set_state(running=False)


# ----------------------------------------------------------------------------------------------
# ORDER FLOW tab ("Follow the money"): every F&O stock on 5-minute candles of the latest session.
#   Flow  = sum over candles of (buy vol - sell vol) x typical price, where a candle's buy share is where it
#           closed inside its range (close-location value). Estimated, in Rs crore.
#   Sector flow = sum of its stocks. Buy / sell pressure = stocks with positive / negative flow.
#   Order blocks (5m): the last opposite candle before a displacement move of >= 1 ATR within 3 candles.
#           Live until a candle closes through it; "retested" once price trades back into it.
# Data: Yahoo 5-minute candles (finished candles only). Saved in scanner_output/flow_latest.json.
# ----------------------------------------------------------------------------------------------
FLOW_SECTOR = {
    "Information Technology": "IT", "Oil Gas & Consumable Fuels": "Oil & Gas", "Healthcare": "Pharma",
    "Automobile and Auto Components": "Auto", "Metals & Mining": "Metals", "Power": "Power", "Realty": "Realty",
    "Fast Moving Consumer Goods": "Consumer", "Consumer Durables": "Consumer", "Consumer Services": "Consumer",
    "Capital Goods": "Capital Goods", "Construction Materials": "Cement", "Chemicals": "Chemicals",
    "Telecommunication": "Telecom", "Construction": "Infra", "Services": "Services", "Textiles": "Textiles",
    "Media Entertainment & Publication": "Media", "Diversified": "Others", "Forest Materials": "Others",
}
FLOW_CAPMKTS = {"BSE", "MCX", "CDSL", "CAMS", "ANGELONE", "360ONE", "KFINTECH", "NUVAMA", "HDFCAMC", "NAM-INDIA",
                "IEX", "MOTILALOFS", "IIFL", "CDSL", "ABSLAMC", "UTIAMC", "POLICYBZR", "PAYTM"}
FLOW_INSURANCE = {"HDFCLIFE", "SBILIFE", "ICICIGI", "ICICIPRULI", "LICI", "STARHEALTH", "NIACL", "GICRE"}


def _index_industry(name="nifty500"):
    """{SYMBOL: Industry} from the niftyindices constituents file (downloaded / cached by smc_universe)."""
    try:
        smc_universe(name)
    except (SystemExit, Exception):
        pass
    f = OUT_DIR / "lists" / f"{name}.csv"
    out = {}
    if f.exists():
        rows = list(csv.reader(io.StringIO(f.read_text(encoding="utf-8-sig"))))
        if rows:
            hdr = [h.strip().upper() for h in rows[0]]
            if "SYMBOL" in hdr and "INDUSTRY" in hdr:
                si, ii = hdr.index("SYMBOL"), hdr.index("INDUSTRY")
                for r in rows[1:]:
                    if len(r) > max(si, ii):
                        out[r[si].strip().upper()] = r[ii].strip()
    return out


def flow_sector(sym, name, industry):
    if sym in FLOW_CAPMKTS:
        return "Cap Mkts"
    if sym in FLOW_INSURANCE:
        return "Insurance"
    if industry == "Financial Services":
        return "Bank" if re.search(r"\bbank\b", name or "", re.I) or sym.endswith("BANK") else "NBFC"
    return FLOW_SECTOR.get(industry, "Others")


def _flow_obs(O, H, L, C, V):
    """5-minute order blocks with status. -> list of dicts (newest last)."""
    n = len(C)
    if n < 6:
        return []
    prev = np.r_[C[0], C[:-1]]
    tr = np.maximum(H - L, np.maximum(np.abs(H - prev), np.abs(L - prev)))
    atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    vavg = max(float(np.mean(V)), 1.0)
    obs = []
    for i in range(1, n - 1):
        look = range(i + 1, min(n, i + 4))
        a = max(atr[i], 1e-9)
        up = max(C[j] for j in look) - H[i]
        dn = L[i] - min(C[j] for j in look)
        side = None
        if C[i] <= O[i] and C[i + 1] > O[i + 1] and up >= a:
            side, move = "buy", up
        elif C[i] >= O[i] and C[i + 1] < O[i + 1] and dn >= a:
            side, move = "sell", dn
        if not side:
            continue
        lo, hi = float(L[i]), float(H[i])
        end = min(n - 1, i + 3)
        status, rt, dead = "untested", None, None
        for k in range(i + 2, n):
            if (side == "buy" and C[k] < lo) or (side == "sell" and C[k] > hi):
                dead = k
                break
            if k > end - 1 and status == "untested" and ((side == "buy" and L[k] <= hi) or (side == "sell" and H[k] >= lo)):
                status, rt = "retested", k
        strength = (move / a) * (sum(V[j] for j in look) / len(look) / vavg)
        obs.append(dict(side=side, i=i, lo=f2(lo), hi=f2(hi), status=status, rt=rt, dead=dead, strength=f2(strength, 1)))
    return obs


def flow_stock(sym, name, sector, df):
    day0 = df.index[-1].normalize()
    day, prev = df[df.index >= day0], df[df.index < day0]
    if len(day) < 3:
        return None
    O, H, L, C, V = (day[c].to_numpy(dtype=float) for c in ["Open", "High", "Low", "Close", "Volume"])
    pc = float(prev["Close"].iloc[-1]) if len(prev) else float(O[0])
    rng = H - L
    clv = np.where(rng > 0, (C - L) / np.where(rng > 0, rng, 1), 0.5)
    tp = (H + L + C) / 3
    buy, sell = V * clv, V * (1 - clv)
    flow = float(np.sum((buy - sell) * tp) / 1e7)
    turnover = float(np.sum(V * tp) / 1e7)
    ltp = float(C[-1])
    obs = _flow_obs(O, H, L, C, V)
    live = [o for o in obs if o["dead"] is None]
    lb = [o for o in live if o["side"] == "buy"][-3:]
    ls = [o for o in live if o["side"] == "sell"][-3:]
    near = [abs(((o["lo"] + o["hi"]) / 2) / ltp - 1) * 100 for o in live if o["status"] == "untested"]
    lo_p, hi_p = float(L.min()), float(H.max())
    nb = 24
    vb, vs = [0.0] * nb, [0.0] * nb
    if hi_p > lo_p:
        for k in range(len(C)):
            b = min(nb - 1, int((tp[k] - lo_p) / (hi_p - lo_p) * nb))
            vb[b] += buy[k]
            vs[b] += sell[k]
    pick = lambda arr: (lambda o: None if o is None else dict(lo=o["lo"], hi=o["hi"], status=o["status"]))(arr[-1] if arr else None)
    return dict(
        sym=sym, name=name, sector=sector, ltp=f2(ltp), chg=f2((ltp / pc - 1) * 100), flow=f2(flow), turnover=f2(turnover),
        buy_ob=pick(lb), sell_ob=pick(ls), ob_strength=max([o["strength"] or 0 for o in live], default=0),
        near_untested=f2(min(near), 2) if near else None,
        obs=[dict(side=o["side"], i=o["i"], lo=o["lo"], hi=o["hi"], status=o["status"], rt=o["rt"]) for o in lb + ls],
        vp=dict(lo=f2(lo_p), hi=f2(hi_p), buy=[int(x) for x in vb], sell=[int(x) for x in vs]),
        bars=dict(t=[d.strftime("%H:%M") for d in day.index], o=[f2(x) for x in O], h=[f2(x) for x in H],
                  l=[f2(x) for x in L], c=[f2(x) for x in C]),
        session=day0.strftime("%Y-%m-%d"),
    )


def _flow_indices():
    out = []
    if yf is None:
        return out
    try:
        df = yf.download(["^NSEI", "^NSEBANK", "^INDIAVIX"], period="5d", interval="1d", group_by="ticker",
                         auto_adjust=False, actions=False, threads=True, progress=False)
    except Exception as e:
        log(f"index quotes failed: {e}")
        return out
    for t, lab in (("^NSEI", "NIFTY"), ("^NSEBANK", "BANKNIFTY"), ("^INDIAVIX", "India VIX")):
        try:
            c = df[t]["Close"].dropna() if isinstance(df.columns, pd.MultiIndex) else df["Close"].dropna()
            if len(c) >= 2:
                v = float(c.iloc[-1])
                d = dict(name=lab, value=f2(v), chg=f2((v / float(c.iloc[-2]) - 1) * 100))
                if lab == "India VIX":
                    d["tag"] = "High" if v >= 20 else "Elevated" if v >= 15 else "Calm"
                out.append(d)
        except Exception:
            pass
    return out


def run_flow(args, opts=None):
    t0 = time.time()
    set_state(running=True, job="flow", kind="flow", error=None, msg="Loading F&O list", done=0, total=0)
    try:
        names = smc_universe("fno", None, getattr(args, "source", "yahoo"))
        ind = _index_industry("nifty500")
        fsrc = tab_src("flow")
        set_state(msg="Downloading 5-minute candles")
        data = intraday_data(names, "5m", fsrc, "Order flow")
        stocks = []
        for k, (sym, name) in enumerate(names.items()):
            df = data.get(ykey(sym))
            if df is None or len(df) < 5:
                continue
            try:
                r = flow_stock(sym, name, flow_sector(sym, name, ind.get(sym, "")), df)
                if r:
                    stocks.append(r)
            except Exception as e:
                log(f"  {sym}: {e}")
        if not stocks:
            raise SystemExit(f"No 5-minute data came back from {'Yahoo' if fsrc == 'yahoo' else POS_LABEL[fsrc]} - try again in a few minutes.")
        sess = max(s["session"] for s in stocks)
        stocks = [s for s in stocks if s["session"] == sess]  # same session only
        secs = {}
        for s in stocks:
            g = secs.setdefault(s["sector"], dict(name=s["sector"], flow=0.0, chg=[], n=0, syms=[]))
            g["flow"] += s["flow"] or 0
            g["chg"].append(s["chg"] or 0)
            g["n"] += 1
            g["syms"].append(s["sym"])
        sectors = sorted([dict(name=g["name"], flow=f2(g["flow"]), chg=f2(sum(g["chg"]) / len(g["chg"])), n=g["n"],
                               syms=g["syms"]) for g in secs.values()], key=lambda g: -abs(g["flow"] or 0))
        top = [g for g in sectors if g["name"] != "Others"][:6]
        topn = {g["name"] for g in top}
        right = sorted([s for s in stocks if s["sector"] in topn], key=lambda s: -abs(s["flow"] or 0))[:6]
        net = sum(s["flow"] or 0 for s in stocks)
        tot = sum(abs(s["flow"] or 0) for s in stocks) or 1
        mood = int(round(50 + 50 * net / tot))
        now = ist_now()
        last_t = max(s["bars"]["t"][-1] for s in stocks)
        out = dict(
            asof=f"{sess} {last_t}", scan_time=now.strftime("%Y-%m-%d %H:%M:%S"), session=sess,
            market_open=market_open(now) and sess == now.date().isoformat(), n=len(stocks), secs=round(time.time() - t0, 1),
            mood=mood, mood_tag="Constructive" if mood >= 55 else "Cautious" if mood <= 45 else "Neutral",
            up=sum((s["chg"] or 0) > 0 for s in stocks), down=sum((s["chg"] or 0) < 0 for s in stocks),
            buy_pressure=sum((s["flow"] or 0) > 0 for s in stocks), sell_pressure=sum((s["flow"] or 0) < 0 for s in stocks),
            net_flow=f2(net, 0), indices=_flow_indices(), sectors=sectors, top=[g["name"] for g in top],
            right=[s["sym"] for s in right], stocks=stocks)
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        (OUT_DIR / "flow_latest.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
        log(f"Order flow done in {out['secs']}s: {len(stocks)} F&O stocks, net flow Rs {out['net_flow']} cr, "
            f"{out['buy_pressure']} buy / {out['sell_pressure']} sell pressure")
        set_state(msg=f"Order flow done: {len(stocks)} stocks", done=len(stocks), finished_at=time.time())
        return out
    except (SystemExit, BrokerError) as e:
        set_state(error=str(e), msg="Failed")
        log(str(e))
    except Exception as e:
        set_state(error=f"{type(e).__name__}: {e}", msg="Failed")
        traceback.print_exc()
    finally:
        set_state(running=False)


def smc_opts(body):
    """Validate dashboard input for an SMC scan."""
    u = str(body.get("universe") or "nifty200")
    iv = str(body.get("interval") or "1d")
    if u not in SMC_UNIVERSES:
        raise ValueError(f"unknown list {u}")
    if iv not in ("1d",) + tuple(SMC_INTRA):
        raise ValueError(f"unknown interval {iv}")
    sw = int(body.get("swing") or 2)
    syms = str(body.get("symbols") or "").strip()
    if syms and not re.match(r"^[A-Za-z0-9&\-_.,\s]{1,4000}$", syms):
        raise ValueError("symbols: letters, numbers, & - _ . and commas only")
    return dict(universe=u, interval=iv, swing=min(max(sw, 1), 5), recent=min(max(int(body.get("recent") or 3), 1), 10),
                min_gap=0.1, symbols=syms or None)


# ----------------------------------------------------------------------------------------------
# BACKTEST
# ----------------------------------------------------------------------------------------------
def simulate(a, t, s):
    O, H, L, C, E20, n = a["O"], a["H"], a["L"], a["C"], a["e"][20], a["n"]
    k0 = t + 1
    if k0 >= n:
        return None
    entry = O[k0]
    R = s["R"]
    stop = R - P["stop_atr"] * a["atr"][t]
    if entry <= stop:
        return None
    risk = entry - stop
    if risk / entry * 100 > P["max_risk_pct"]:
        return "extended"
    t1 = entry + P["tp1_r"] * risk
    pos, realized, cur, half = 1.0, 0.0, stop, False
    exit_idx, exit_px, reason = None, None, None
    last = min(n - 1, k0 + P["max_hold"])
    for k in range(k0, last + 1):
        if L[k] <= cur:  # stop first (conservative)
            px = O[k] if O[k] < cur else cur
            realized += pos * (px - entry) / risk
            pos, exit_idx, exit_px, reason = 0.0, k, px, ("breakeven" if half else "stop")
            break
        if not half and H[k] >= t1:
            px = O[k] if O[k] > t1 else t1
            realized += 0.5 * (px - entry) / risk
            pos, half, cur = 0.5, True, max(cur, entry)
        if C[k] < E20[k]:
            k2 = k + 1 if k + 1 < n else k
            px = O[k2] if k2 > k else C[k]
            realized += pos * (px - entry) / risk
            pos, exit_idx, exit_px, reason = 0.0, k2, px, "ema20"
            break
    if pos > 0:
        exit_idx, exit_px = last, C[last]
        realized += pos * (exit_px - entry) / risk
        reason = "time" if last < n - 1 else "open"
    return dict(entry=entry, stop=stop, risk_pct=risk / entry * 100, t1=t1, half=half,
                exit_idx=exit_idx, exit=exit_px, r=realized, reason=reason, hold=exit_idx - k0 + 1)


def summarize(trs):
    if not trs:
        return dict(trades=0)
    r = np.array([x["r"] for x in trs])
    order = np.argsort([x["entry_date"] for x in trs])
    cum = np.cumsum(r[order])
    dd = float(np.max(np.maximum.accumulate(np.r_[0, cum])[1:] - cum)) if len(cum) else 0.0
    streak = best = 0
    for v in r[order]:
        streak = streak + 1 if v <= 0 else 0
        best = max(best, streak)
    neg = -r[r < 0].sum()
    return dict(trades=len(r), win_rate=f2((r > 0).mean() * 100, 1), avg_r=f2(r.mean()),
                median_r=f2(np.median(r)), total_r=f2(r.sum(), 1),
                profit_factor=f2(r[r > 0].sum() / neg) if neg > 0 else None,
                max_dd_r=f2(dd, 1), max_losing_streak=int(best),
                hit_t1=f2(np.mean([x["half"] for x in trs]) * 100, 1),
                avg_hold=f2(np.mean([x["hold"] for x in trs]), 1),
                best_r=f2(r.max()), worst_r=f2(r.min()))


def run_backtest(args):
    t0 = time.time()
    set_state(running=True, job="backtest", error=None, msg="Loading symbol list", done=0, total=0)
    try:
        names = load_universe(args)
        period = args.period or "5y"
        data = get_data(args, names, period, live=False)
        nifty_ok = None
        if "^NSEI" in data:
            nc = data["^NSEI"]["Close"]
            nifty_ok = nc > nc.ewm(span=50, adjust=False).mean()
        trades, extended = [], 0
        total = len(names)
        for k, sym in enumerate(names):
            if k % 50 == 0:
                set_state(done=k, total=total, msg=f"Backtesting {k}/{total}")
            df = data.get(f"{sym}.NS")
            if df is None or len(df) < 260:
                continue
            try:
                a = prepare(df)
                C, n = a["C"], a["n"]
                prior_max = pd.Series(C).rolling(10).max().shift(1).to_numpy()
                cand = np.nonzero(C > prior_max)[0]
                warm = max(200, P["pre_lookback"] + P["min_base"])  # full High-1 lookback available
                cand = cand[(cand >= warm) & (cand < n - 1)]
                free = 0
                nok = nifty_ok.reindex(a["dates"], method="ffill").to_numpy() if nifty_ok is not None else None
                for t in cand:
                    if t < free or not liquid(a, t):
                        continue
                    s = detect(a, int(t), "bt")
                    if not s:
                        continue
                    res = simulate(a, int(t), s)
                    if res is None:
                        continue
                    if res == "extended":
                        extended += 1
                        continue
                    va = a["vavg"][t]
                    d = a["dates"]
                    trades.append(dict(
                        sym=sym, signal_date=d[t].strftime("%Y-%m-%d"), entry_date=d[t + 1].strftime("%Y-%m-%d"),
                        exit_date=d[res["exit_idx"]].strftime("%Y-%m-%d"), R_level=f2(s["R"]),
                        entry=f2(res["entry"]), stop=f2(res["stop"]), exit=f2(res["exit"]),
                        risk_pct=f2(res["risk_pct"], 1), r=round(float(res["r"]), 3), reason=res["reason"],
                        half=bool(res["half"]), hold=int(res["hold"]),
                        vol_x=f2(a["V"][t] / va) if va and va > 0 else None,
                        depth=f2(s["depth"] * 100, 1), base_days=s["base_days"],
                        nifty_up=bool(nok[t]) if nok is not None and nok[t] == nok[t] else None,
                        ret_pct=f2((res["exit"] / res["entry"] - 1) * 100, 1)))
                    free = res["exit_idx"] + 1
            except Exception as e:
                log(f"  {sym}: {e}")
        groups = {
            "All signals": trades,
            "NIFTY > EMA50": [x for x in trades if x["nifty_up"]],
            "Volume >= 1.5x": [x for x in trades if (x["vol_x"] or 0) >= 1.5],
            "NIFTY up + Vol >= 1.5x": [x for x in trades if x["nifty_up"] and (x["vol_x"] or 0) >= 1.5],
        }
        summary = {g: summarize(v) for g, v in groups.items()}
        years = sorted({x["entry_date"][:4] for x in trades})
        by_year = {y: summarize([x for x in trades if x["entry_date"].startswith(y)]) for y in years}
        eq = {}
        for x in sorted(trades, key=lambda z: z["exit_date"]):
            eq[x["exit_date"]] = eq.get(x["exit_date"], 0) + x["r"]
        cum, curve = 0.0, []
        for dte, v in eq.items():
            cum += v
            curve.append({"time": dte, "value": round(cum, 2)})
        out = dict(run_time=datetime.now().strftime("%Y-%m-%d %H:%M"), period=period, universe=len(names),
                   source=DATA_INFO.get("source", "Yahoo"),
                   secs=round(time.time() - t0, 1), skipped_extended=extended, summary=summary, by_year=by_year,
                   equity=curve, params=dict(P), trades=sorted(trades, key=lambda z: z["entry_date"], reverse=True))
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        (OUT_DIR / "backtest.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
        pd.DataFrame(trades).to_csv(OUT_DIR / "backtest_trades.csv", index=False, encoding="utf-8")
        log(f"Backtest done in {out['secs']}s  ({extended} extended breakouts skipped)")
        for g, sm in summary.items():
            if sm.get("trades"):
                log(f"  {g:<24} trades {sm['trades']:>5}  win {sm['win_rate']:>5}%  avgR {sm['avg_r']:>5}  "
                    f"PF {sm['profit_factor']}  maxDD {sm['max_dd_r']}R  hold {sm['avg_hold']}d")
        set_state(msg=f"Backtest done: {len(trades)} trades", finished_at=time.time())
        return out
    except (SystemExit, BrokerError) as e:
        set_state(error=str(e), msg="Failed")
        log(str(e))
    except Exception as e:
        set_state(error=f"{type(e).__name__}: {e}", msg="Failed")
        traceback.print_exc()
    finally:
        set_state(running=False)


# ----------------------------------------------------------------------------------------------
# LOCALHOST DASHBOARD
# ----------------------------------------------------------------------------------------------
SERVER_ARGS = None
AUTO = {"mode": "manual", "interval": "5", "next_run": None, "last_run": None, "last_kind": None,
        "last_eod": None, "note": "",
        "smc_auto": False, "smc_opts": None, "smc_last": None, "smc_try": 0.0, "smc_note": ""}
SMC_AUTO_AT = (15, 45)   # daily SMC scan after the close (after the Breakout EOD scan at 15:40)
INTERVALS = ("3", "5", "15", "eod")
FULL_EVERY = 3600  # auto mode: full scan of every stock at least once an hour, watchlist rescans in between


def _settings_file():
    return OUT_DIR / "settings.json"


def load_auto():
    try:
        d = json.loads(_settings_file().read_text(encoding="utf-8"))
        if d.get("auto_mode") in ("manual", "auto"):
            AUTO["mode"] = d["auto_mode"]
        if str(d.get("auto_interval")) in INTERVALS:
            AUTO["interval"] = str(d["auto_interval"])
        AUTO["smc_auto"] = bool(d.get("smc_auto"))
        if isinstance(d.get("smc_opts"), dict):
            AUTO["smc_opts"] = d["smc_opts"]
        AUTO["smc_last"] = d.get("smc_last")
    except Exception:
        pass


def save_auto():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        d = json.loads(_settings_file().read_text(encoding="utf-8"))
    except Exception:
        d = {}
    d.update(auto_mode=AUTO["mode"], auto_interval=AUTO["interval"], smc_auto=AUTO["smc_auto"],
             smc_opts=AUTO["smc_opts"], smc_last=AUTO["smc_last"])
    _settings_file().write_text(json.dumps(d), encoding="utf-8")


def smc_due_session(now):
    """The session whose daily SMC scan should exist by now (today after 15:45, else the previous session)."""
    d = now.date()
    if is_session(d) and (now.hour, now.minute) >= SMC_AUTO_AT:
        return d
    d -= timedelta(days=1)
    while not is_session(d):
        d -= timedelta(days=1)
    return d


def smc_auto_opts():
    o = dict(AUTO.get("smc_opts") or {})
    try:
        return smc_opts(o or {"universe": "nifty200", "interval": "1d", "swing": 2})
    except (ValueError, TypeError):
        return smc_opts({"universe": "nifty200", "interval": "1d", "swing": 2})


def smc_auto_tick(now):
    """Daily SMC scan: once per session after 15:45, or at start-up if the last session's scan is missing."""
    if not AUTO.get("smc_auto") or STATE["running"]:
        return
    due = smc_due_session(now).isoformat()
    if AUTO.get("smc_last") == due or time.time() - AUTO.get("smc_try", 0) < 1800:
        return
    opts = smc_auto_opts()
    u = opts.get("universe") if not opts.get("symbols") else "custom"
    f = OUT_DIR / f"smc_{smc_tag(due, opts['interval'], u)}.json"
    closed = _at(date.fromisoformat(due), 15, 30).timestamp()
    if f.exists() and f.stat().st_mtime >= closed:
        AUTO["smc_last"] = due              # you already ran it by hand after that session closed
        save_auto()
        return
    AUTO["smc_try"] = time.time()
    if start_job(functools.partial(run_smc, opts=dict(opts, _auto_day=due)), SERVER_ARGS):
        log(f"Auto SMC scan for {due} started ({opts['universe']}, {opts['interval']}, swing {opts['swing']})")


def _at(d, hh, mm):
    return datetime(d.year, d.month, d.day, hh, mm, tzinfo=IST)


def _next_weekday(d):
    """Next NSE trading day after d (skips weekends and exchange holidays)."""
    d += timedelta(days=1)
    while not is_session(d):
        d += timedelta(days=1)
    return d


def market_open(now=None):
    now = now or ist_now()
    return is_session(now.date()) and dtime(9, 15) <= now.time() < dtime(15, 30)


def next_auto_time(now, interval, last_eod=None):
    """3/5/15 min: clock-aligned slots 09:15-15:30 (Mon-Fri) + a final post-close scan at 15:40.
    eod: 15:40 every weekday (runs at once if switched on after 15:40 and today's EOD scan is missing)."""
    d, wd = now.date(), is_session(now.date())
    if interval == "eod":
        t = _at(d, 15, 40)
        if wd and now < t:
            return t
        if wd and last_eod != d.isoformat():
            return now
        return _at(_next_weekday(d), 15, 40)
    m = int(interval)
    fm = ((9 * 60 + 15) // m + 1) * m  # first slot after the open: 09:18 / 09:20 / 09:30
    if not wd or now >= _at(d, 15, 40):
        nd = _next_weekday(d)
        return _at(nd, fm // 60, fm % 60)
    if now < _at(d, fm // 60, fm % 60):
        return _at(d, fm // 60, fm % 60)
    nxt = (now.hour * 60 + now.minute) // m * m + m
    if nxt <= 15 * 60 + 30:
        return _at(d, nxt // 60, nxt % 60)
    return _at(d, 15, 40)


def auto_public():
    a = dict(AUTO)
    a["next_run"] = int(a["next_run"] * 1000) if a["next_run"] else None
    a["last_run"] = int(a["last_run"] * 1000) if a["last_run"] else None
    a["market_open"] = market_open()
    a["session"] = expected_session().isoformat()
    now = ist_now()
    nd = now.date() if (is_session(now.date()) and (now.hour, now.minute) < SMC_AUTO_AT) else _next_weekday(now.date())
    a["smc_next"] = int(_at(nd, *SMC_AUTO_AT).timestamp() * 1000)
    a["smc_due"] = smc_due_session(now).isoformat()
    a.pop("smc_try", None)
    a["watch_size"] = len(WATCH["syms"]) if WATCH["day"] == ist_now().date().isoformat() else 0
    return a


def set_auto(mode=None, interval=None):
    was_mode, was_iv = AUTO["mode"], AUTO["interval"]
    if mode in ("manual", "auto"):
        AUTO["mode"] = mode
    if interval is not None and str(interval) in INTERVALS:
        AUTO["interval"] = str(interval)
    AUTO["note"] = ""
    now = ist_now()
    if AUTO["mode"] == "auto":
        switched_on = was_mode != "auto" or was_iv != AUTO["interval"]
        if switched_on and AUTO["interval"] != "eod" and market_open(now):
            AUTO["next_run"] = now.timestamp()  # start right away during market hours
        else:
            AUTO["next_run"] = next_auto_time(now, AUTO["interval"], AUTO["last_eod"]).timestamp()
    else:
        AUTO["next_run"] = None
    save_auto()
    log(f"Scan mode: {AUTO['mode'].upper()}" + (f" every {AUTO['interval']} min" if AUTO["mode"] == "auto"
                                                 and AUTO["interval"] != "eod" else
                                                 " at EOD (15:40)" if AUTO["mode"] == "auto" else ""))
    return auto_public()


def auto_loop():
    while True:
        time.sleep(4)
        try:
            if AUTO["mode"] != "auto":
                smc_auto_tick(ist_now())
                continue
            now = ist_now()
            if AUTO["next_run"] is None:
                AUTO["next_run"] = next_auto_time(now, AUTO["interval"], AUTO["last_eod"]).timestamp()
                continue
            if now.timestamp() < AUTO["next_run"] or STATE["running"]:
                if now.timestamp() < AUTO["next_run"] - 60:
                    smc_auto_tick(now)       # never start the SMC scan right before a breakout slot
                continue
            err = STATE.get("error") or ""
            if "daily API budget" in err:
                nd = _next_weekday(now.date())
                AUTO["next_run"] = _at(nd, 9, 20).timestamp()
                AUTO["note"] = "Broker daily API limit reached - auto resumes next session"
                continue
            is_eod = AUTO["interval"] == "eod" or now.time() >= dtime(15, 35)
            full = (is_eod or WATCH["day"] != now.date().isoformat() or not WATCH["syms"]
                    or time.time() - WATCH["ts"] > FULL_EVERY)
            fn = run_scan if full else functools.partial(run_scan, quick=True)
            if start_job(fn, SERVER_ARGS):
                AUTO.update(last_run=time.time(), last_kind="full" if full else "quick", note="")
                if is_eod:
                    AUTO["last_eod"] = now.date().isoformat()
                AUTO["next_run"] = next_auto_time(now + timedelta(seconds=30), AUTO["interval"],
                                                  AUTO["last_eod"]).timestamp()
                log(f"Auto scan started ({'full' if full else 'watchlist'}) - next at "
                    f"{datetime.fromtimestamp(AUTO['next_run'], IST):%a %H:%M}")
        except Exception as e:
            log(f"auto scheduler: {e}")


LIVE_CACHE, LIVE_SRC = {}, {}
LIVE_LOCK = threading.Lock()


def _live_source(name):
    with LIVE_LOCK:
        src, tok = LIVE_SRC.get(name), load_token(name)
        if src is None or getattr(src, "tok", None) != tok:
            src = make_source(name)
            if not src.connect():
                raise BrokerAuthError(f"{src.label} login needed for the live chart (Data button)")
            LIVE_SRC[name] = src
        return src


LIVE_HIST, LIVE_INTRA = {}, {}


def _yahoo_latest(sym):
    """One stock from Yahoo: full history once a day, then a 5-day top-up + 15-min fallback per refresh."""
    t, day = ykey(sym), ist_now().date().isoformat()
    h = LIVE_HIST.get(t)
    store = {t: h[1]} if h and h[0] == day else {}
    if store:
        top = yahoo_fetch([t], "5d", quiet=True).get(t)
        if top is not None and not merge_top(store, LIVE_INTRA, t, top):
            store = {}
    if not store:
        df = yahoo_fetch([t], "3y", quiet=True).get(t)
        if df is None or not len(df):
            return None
        store = {t: df}
        LIVE_INTRA.pop(t, None)
    intraday_fill(store, [t], LIVE_INTRA, quiet=True)
    LIVE_HIST[t] = (day, store[t])
    return store[t]


def live_chart(sym, h1=None):
    """Latest daily candles for one stock (today's live candle in market hours) + EMAs, chart format."""
    source = getattr(SERVER_ARGS, "source", "yahoo") or "yahoo"
    now = ist_now()
    today, sess = now.date(), expected_session(now)
    hit = LIVE_CACHE.get((source, sym))
    if hit and time.time() - hit[0] < 30:
        df, used = hit[1], hit[2]
    else:
        df, used = None, "Yahoo"
        try:
            df = _yahoo_latest(sym)
        except (Exception, SystemExit) as e:
            log(f"live chart {sym}: Yahoo failed ({e})")
            df = None
        if source in SOURCES:
            src = _live_source(source)
            if df is None or not len(df):
                df, used = src.history(sym, today - timedelta(days=period_days("3y")), today), src.label
            if df is not None and len(df):
                q = src.quotes([sym]).get(sym)
                last = df.index[-1].date()
                if q and _quote_ok(q, sym) and is_session(q["date"]) and q["date"] <= sess and (
                        q["date"] > last or (q["date"] == today and market_open(now))):
                    # broker quote = today's live candle, or the last session's candle if Yahoo has not got it yet
                    df = pd.concat([df[df.index < pd.Timestamp(q["date"])], _quote_row(q, q["date"])])
                    used = f"{used} + {src.label} quote" if used != src.label else used
        if df is None or len(df) < 30:
            raise BrokerError(f"No price data for {sym} from {used}")
        LIVE_CACHE[(source, sym)] = (time.time(), df, used)
    a = prepare(df)
    i = a["n"] - 180
    if h1:
        k = int(a["dates"].searchsorted(pd.Timestamp(h1)))
        if k < a["n"]:
            i = k
    out = chart_payload(a, {"i": i})
    if LIVE_INTRA.get(ykey(sym)) == out["t"][-1] and "quote" not in used:
        used += " (last candle from 15-min data)"
    out.update(asof=now.strftime("%Y-%m-%d %H:%M"), source=used, market_open=market_open(now),
               session=sess.isoformat(), last=out["t"][-1])
    return out


# ----------------------------------------------------------------------------------------------
# COMPANY DATA for the chart panel: quarterly results, shareholding pattern, key ratios.
# Source: Screener.in public company page (consolidated, else standalone); Yahoo as a fallback.
# Fetched only when you click a stock, cached for the day in scanner_output/cache/fund/.
# ----------------------------------------------------------------------------------------------
FUND_MEM = {}
FUND_LOCK = threading.Lock()


class _ScreenerParser(HTMLParser):
    """Pulls every <table> (tagged with the <section id> and last <div id> it sits in) and the
    top-ratios list (<ul id="top-ratios">) out of a Screener company page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.ratios = [], []
        self.sec = self.div = None
        self.cur = self.row = self.cell = None
        self.in_ratios, self.li, self.mode = False, None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "section" and a.get("id"):
            self.sec = a["id"]
        if tag == "div" and a.get("id"):
            self.div = a["id"]
        if tag == "ul" and a.get("id") == "top-ratios":
            self.in_ratios = True
        elif tag == "li" and self.in_ratios:
            self.li, self.mode = {"name": [], "value": []}, None
        elif tag == "span" and self.li is not None:
            cls = a.get("class") or ""
            if "name" in cls.split():
                self.mode = "name"
            elif "value" in cls.split():
                self.mode = "value"
        if tag == "table":
            self.cur = {"sec": self.sec, "div": self.div, "rows": []}
        elif tag == "tr" and self.cur is not None:
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(_ftxt("".join(self.cell)))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.cur is not None and any(self.row):
                self.cur["rows"].append(self.row)
            self.row = None
        elif tag == "table" and self.cur is not None:
            self.tables.append(self.cur)
            self.cur = None
        elif tag == "li" and self.li is not None:
            n, v = _ftxt("".join(self.li["name"])), _ftxt("".join(self.li["value"]))
            if n:
                self.ratios.append([n, v])
            self.li = None
        elif tag == "ul" and self.in_ratios:
            self.in_ratios = False

    def handle_data(self, d):
        if self.cell is not None:
            self.cell.append(d)
        if self.li is not None and self.mode:
            self.li[self.mode].append(d)


def _ftxt(s):
    s = re.sub(r"\s+", " ", (s or "").replace("\xa0", " ")).strip()
    return re.sub(r"\s*\+$", "", s).strip()


def _screener_table(t):
    rows = t["rows"]
    if len(rows) < 2:
        return None
    cols = rows[0][1:]
    body = [[r[0], r[1:1 + len(cols)]] for r in rows[1:] if r and r[0] and r[0] != "Raw PDF"]
    filled = [b for b in body if any(x for x in b[1])]
    return {"cols": cols, "rows": body} if cols and filled else None


def screener_fund(sym):
    base = "https://www.screener.in/company/" + quote(sym, safe="") + "/"
    last_err = None
    for basis, url in (("Consolidated", base + "consolidated/"), ("Standalone", base)):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html",
                                                       "Accept-Language": "en-IN,en;q=0.9"})
            with urllib.request.urlopen(req, timeout=20, context=SSL_CTX) as r:
                page = r.read().decode("utf-8", "ignore")
        except urllib.error.HTTPError as e:
            last_err = f"Screener HTTP {e.code}"
            if e.code == 404:
                break
            continue
        except Exception as e:
            last_err = f"Screener: {getattr(e, 'reason', e)}"
            break
        p = _ScreenerParser()
        p.feed(page)
        qt = next((t for t in p.tables if t["sec"] == "quarters"), None)
        res = _screener_table(qt) if qt else None
        if res is None:
            last_err = "no quarterly results on Screener"
            continue  # consolidated page empty -> try standalone
        sh = [t for t in p.tables if t["sec"] == "shareholding"]
        sht = next((t for t in sh if t["div"] == "quarterly-shp"), sh[0] if sh else None)
        hold = _screener_table(sht) if sht else None
        return dict(source="Screener", basis=basis, url=url, ratios=p.ratios[:9], results=res, holding=hold)
    raise BrokerError(last_err or "Screener page not found")


def yahoo_fund(sym):
    if yf is None:
        raise BrokerError("yfinance missing")
    tk = yf.Ticker(ykey(sym))
    q = tk.quarterly_income_stmt
    if q is None or q.empty:
        raise BrokerError("Yahoo has no quarterly results for this stock")
    q = q[sorted(q.columns)][-8:]
    cols = [pd.Timestamp(c).strftime("%b %Y") for c in q.columns]

    def row(label, keys, div=1e7, pct=False, nd=0):
        k = next((k for k in keys if k in q.index), None)
        if k is None:
            return None
        vals = []
        for v in q.loc[k].tolist():
            vals.append("" if v is None or not math.isfinite(float(v)) else
                        (f"{float(v):,.2f}" if div == 1 else f"{float(v) / div:,.{nd}f}"))
        return [label, vals]
    rows = [r for r in (row("Sales", ["Total Revenue", "Operating Revenue"]),
                        row("Operating Profit", ["Operating Income", "EBIT"]),
                        row("Net Profit", ["Net Income", "Net Income Common Stockholders"]),
                        row("EPS in Rs", ["Diluted EPS", "Basic EPS"], div=1)) if r]
    hold = None
    try:
        mh = tk.major_holders
        if mh is not None and len(mh):
            names = {"insidersPercentHeld": "Promoters / insiders", "institutionsPercentHeld": "Institutions"}
            hr = []
            for k, lab in names.items():
                if k in mh.index:
                    hr.append([lab, [f"{float(mh.loc[k].iloc[0]) * 100:.2f}%"]])
            hold = {"cols": ["Latest"], "rows": hr} if hr else None
    except Exception:
        pass
    return dict(source="Yahoo", basis="", url=f"https://finance.yahoo.com/quote/{ykey(sym)}/financials",
                ratios=[], results={"cols": cols, "rows": rows}, holding=hold)


# ----------------------------------------------------------------------------------------------
# DELIVERY DATA (chart panel): NSE full bhavcopy sec_bhavdata_full_DDMMYYYY.csv, one file per session
# (all stocks: traded qty, delivered qty, delivery %). Each day is downloaded once and kept small in
# scanner_output/cache/deliv/<date>.json, so any stock's last 15 sessions load instantly after that.
# NSE publishes a day's file in the evening (~6 PM), so today's row appears after that.
# ----------------------------------------------------------------------------------------------
DELIV_URLS = ("https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{d}.csv",
              "https://archives.nseindia.com/products/content/sec_bhavdata_full_{d}.csv")
DELIV_MEM = {}
DELIV_LOCK = threading.Lock()
DELIV_MISS = {}  # date -> time we found no file yet (retry after 30 min)


def _num(x):
    try:
        return float(str(x).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _parse_deliv(text):
    """sec_bhavdata_full csv -> {SYMBOL: [close, traded_qty, deliv_qty, deliv_pct, series]}; EQ preferred."""
    out = {}
    rd = csv.reader(io.StringIO(text))
    hdr = [h.strip().upper() for h in next(rd, [])]
    need = ("SYMBOL", "SERIES", "CLOSE_PRICE", "TTL_TRD_QNTY", "DELIV_QTY", "DELIV_PER")
    if not all(k in hdr for k in need):
        raise BrokerError("NSE delivery file has an unexpected layout")
    ix = {k: hdr.index(k) for k in need}
    for r in rd:
        if len(r) <= max(ix.values()):
            continue
        sym, ser = r[ix["SYMBOL"]].strip().upper(), r[ix["SERIES"]].strip().upper()
        if ser not in ("EQ", "BE", "BZ", "SM", "ST") or (sym in out and out[sym][4] == "EQ"):
            continue
        out[sym] = [_num(r[ix["CLOSE_PRICE"]]), _num(r[ix["TTL_TRD_QNTY"]]), _num(r[ix["DELIV_QTY"]]),
                    _num(r[ix["DELIV_PER"]]), ser]
    return out


def deliv_day(d):
    """Delivery table for one session (dict) or None when NSE has no file for it (yet)."""
    key = d.isoformat()
    with DELIV_LOCK:
        if key in DELIV_MEM:
            return DELIV_MEM[key]
    f = CACHE_DIR / "deliv" / f"{key}.json"
    if f.exists():
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            with DELIV_LOCK:
                DELIV_MEM[key] = data
            return data
        except Exception:
            pass
    if time.time() - DELIV_MISS.get(key, 0) < 1800:
        return None
    text, last = None, None
    for u in DELIV_URLS:
        try:
            req = urllib.request.Request(u.format(d=d.strftime("%d%m%Y")),
                                         headers={"User-Agent": UA, "Accept": "text/csv,*/*", "Referer": "https://www.nseindia.com/"})
            with urllib.request.urlopen(req, timeout=25, context=SSL_CTX) as r:
                text = r.read().decode("utf-8", "ignore")
            break
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code == 404:
                break
        except Exception as e:
            last = str(getattr(e, "reason", e))
    if not text or "SYMBOL" not in text[:200].upper():
        DELIV_MISS[key] = time.time()
        if last and "404" not in last:
            raise BrokerError(f"NSE delivery file for {d:%d %b} could not be downloaded ({last})")
        return None
    data = _parse_deliv(text)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    with DELIV_LOCK:
        DELIV_MEM[key] = data
    for old in sorted((CACHE_DIR / "deliv").glob("*.json"))[:-40]:  # keep ~2 months
        old.unlink(missing_ok=True)
    return data


def delivery_hist(sym, n=15):
    """Last n sessions of delivery data for one stock, newest first, + 15-session averages."""
    sym = sym.upper()
    d, days, errs = expected_session(), [], []
    while len(days) < n + 3:  # a few spare sessions: today's file is out only in the evening
        days.append(d)
        d -= timedelta(days=1)
        while not is_session(d):
            d -= timedelta(days=1)
    from concurrent.futures import ThreadPoolExecutor

    def get(day):
        try:
            return day, deliv_day(day)
        except BrokerError as e:
            errs.append(str(e))
            return day, None
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(get, days))
    rows = []
    for day, tab in got:
        if not tab or sym not in tab:
            continue
        c, q, dq, dp, ser = tab[sym]
        rows.append(dict(date=day.isoformat(), close=c, qty=q, dqty=dq, dpct=dp, series=ser))
    rows = rows[:n]
    if not rows:
        if errs:
            raise BrokerError(errs[0])
        raise BrokerError(f"No NSE delivery data for {sym} in the last {n} sessions")
    for i, r in enumerate(rows):  # % change vs the previous session we have
        p = rows[i + 1]["close"] if i + 1 < len(rows) else None
        r["chg"] = f2((r["close"] / p - 1) * 100) if r["close"] and p else None
    dq = [r["dqty"] for r in rows if r["dqty"]]
    avg_dq = sum(dq) / len(dq) if dq else None
    for r in rows:
        r["dx"] = f2(r["dqty"] / avg_dq) if r["dqty"] and avg_dq else None
    dps = [r["dpct"] for r in rows if r["dpct"] is not None]
    return dict(sym=sym, rows=rows, avg_dpct=f2(sum(dps) / len(dps)) if dps else None, avg_dqty=int(avg_dq) if avg_dq else None,
                avg_qty=int(sum(r["qty"] or 0 for r in rows) / len(rows)), missing_latest=rows[0]["date"] != expected_session().isoformat(),
                note=errs[0] if errs else "")


def company_fund(sym):
    day = ist_now().date().isoformat()
    with FUND_LOCK:
        hit = FUND_MEM.get(sym)
    if hit and hit.get("day") == day:
        return hit
    f = CACHE_DIR / "fund" / f"{re.sub(r'[^A-Z0-9_-]', '_', sym)}.json"
    try:
        old = json.loads(f.read_text(encoding="utf-8"))
        if old.get("day") == day:
            with FUND_LOCK:
                FUND_MEM[sym] = old
            return old
    except Exception:
        old = None
    errs = []
    out = None
    for fn in (screener_fund, yahoo_fund):
        try:
            out = fn(sym)
            break
        except Exception as e:
            errs.append(str(e))
    if out is None:
        if old:  # yesterday's copy beats nothing
            old["stale"] = True
            return old
        raise BrokerError(" | ".join(errs) or "no company data")
    out.update(day=day, sym=sym, fetched=ist_now().strftime("%d %b %H:%M"))
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(out), encoding="utf-8")
    except Exception:
        pass
    with FUND_LOCK:
        FUND_MEM[sym] = out
    return out


# ----------------------------------------------------------------------------------------------
# STARRED stocks (watch later): ☆ on any Breakout / SMC row. Saved in scanner_output/starred.json.
# ----------------------------------------------------------------------------------------------
STAR_LOCK = threading.Lock()


def _star_file():
    return OUT_DIR / "starred.json"


def stars_load():
    try:
        d = json.loads(_star_file().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def stars_set(sym, on, info=None):
    sym = str(sym or "").strip().upper()
    if not re.match(r"^[A-Z0-9&\-_.]{1,25}$", sym):
        raise ValueError("bad symbol")
    with STAR_LOCK:
        d = stars_load()
        if on:
            i = info if isinstance(info, dict) else {}
            num = lambda v: f2(v) if v not in (None, "") else None  # noqa: E731
            d[sym] = {"sym": sym, "name": str(i.get("name") or sym)[:80], "from": str(i.get("from") or "")[:12],
                      "date": ist_now().date().isoformat(), "time": ist_now().strftime("%H:%M"),
                      "price": num(i.get("price")), "setup": str(i.get("setup") or "")[:80],
                      "entry": num(i.get("entry")), "stop": num(i.get("stop")), "note": str(i.get("note") or "")[:200]}
        else:
            d.pop(sym, None)
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        tmp = _star_file().with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=1), encoding="utf-8")
        tmp.replace(_star_file())
        return d


def start_job(fn, args):
    with STATE_LOCK:
        if STATE["running"]:
            return False
        STATE["running"] = True
    threading.Thread(target=fn, args=(args,), daemon=True).start()
    return True


# ============================================================ live index ticker (Kite only)
INDEX_KEYS = [("NIFTY", "NIFTY 50", "NSE:NIFTY 50"), ("BANKNIFTY", "BANK NIFTY", "NSE:NIFTY BANK"),
              ("SENSEX", "SENSEX", "BSE:SENSEX")]
IDX = {"items": [], "asof": None, "error": "", "need_login": False, "last_req": 0.0, "running": False}
IDX_LOCK = threading.Lock()
IDX_EVERY = 5          # seconds between Kite calls during market hours (60 s outside market hours)


IDX_FY = {"NIFTY": "NSE:NIFTY50-INDEX", "BANKNIFTY": "NSE:NIFTYBANK-INDEX", "SENSEX": "BSE:SENSEX-INDEX"}


def _idx_fetch():
    """NIFTY / BANK NIFTY / SENSEX from the source chosen for live indices (Settings page)."""
    sn = tab_src("idx")
    lbl = POS_LABEL[sn]
    tok = load_token(sn)
    if not tok:
        raise BrokerAuthError(f"Log in to {lbl} for live NIFTY / BANK NIFTY / SENSEX")
    src = make_source(sn)       # raises if that broker's keys are not saved yet
    src.tok = tok
    q = {}
    if sn == "kite":
        data = src._req(src.qlim, "/quote/ohlc", {"i": [k for _, _, k in INDEX_KEYS]}) or {}
        for key, _, ik in INDEX_KEYS:
            v = data.get(ik) or {}
            o = v.get("ohlc") or {}
            q[key] = (v.get("last_price"), o.get("close"), o.get("open"), o.get("high"), o.get("low"))
    elif sn == "fyers":
        r = src._call("/quotes", {"symbols": ",".join(IDX_FY.values())})
        back = {v: k for k, v in IDX_FY.items()}
        for d in r.get("d") or []:
            v = d.get("v") or {}
            if back.get(d.get("n")):
                q[back[d["n"]]] = (v.get("lp"), v.get("prev_close_price"), v.get("open_price"), v.get("high_price"), v.get("low_price"))
    else:
        for key in ("NIFTY", "BANKNIFTY", "SENSEX"):
            v = src.quote(*SH_INDEX[key]) or {}
            f = lambda k: _f(v.get(k)) or None
            q[key] = (f("lp"), f("c"), f("o"), f("h"), f("l"))
    items = []
    for key, name, _ in INDEX_KEYS:
        ltp, prev, o, h, lo = q.get(key) or (None, None, None, None, None)
        it = {"key": key, "name": name, "ltp": ltp, "prev": prev, "open": o, "high": h, "low": lo}
        if ltp is not None and prev:
            it["chg"], it["pct"] = round(ltp - prev, 2), round((ltp / prev - 1) * 100, 2)
        items.append(it)
    return items


def _idx_loop():
    while True:
        if time.time() - IDX["last_req"] > 30:      # nobody has the dashboard open -> stop calling Kite
            with IDX_LOCK:
                IDX["running"] = False
            return
        t0 = time.time()
        try:
            items = _idx_fetch()
            with IDX_LOCK:
                IDX.update(items=items, asof=ist_now().strftime("%H:%M:%S"), error="", need_login=False)
        except BrokerAuthError as e:
            with IDX_LOCK:
                IDX.update(error=str(e), need_login=True)
        except Exception as e:
            with IDX_LOCK:
                IDX.update(error=str(e), need_login=False)
        try:
            condor_sync_token()
            ob_central()
        except Exception:
            pass
        wait = (IDX_EVERY * (2 if tab_src("idx") == "fyers" else 1)) if market_open() else 60
        if IDX["need_login"]:
            wait = 10                                # just watching for a fresh login
        time.sleep(max(0.5, wait - (time.time() - t0)))


def indices_public():
    with IDX_LOCK:
        IDX["last_req"] = time.time()
        if not IDX["running"]:
            IDX["running"] = True
            threading.Thread(target=_idx_loop, daemon=True).start()
        return {"items": IDX["items"], "asof": IDX["asof"], "error": IDX["error"], "need_login": IDX["need_login"],
                "market_open": market_open(), "source": POS_LABEL[tab_src("idx")],
                "every": (IDX_EVERY * (2 if tab_src("idx") == "fyers" else 1)) if market_open() else 60}


# ============================================================ Iron Condor desk as a dashboard tab
# The Iron Condor Desk (iron_condor_desk.py, built separately) is stored INSIDE this file (CONDOR_DESK_B64 at the
# bottom) and served under /condor/ by this server: one port, one Kite login and one Kite rate limit.
# Its own data stays next to this script: condor_config.json, condor_data/ (history, paper trades, alerts log).
CONDOR_FILE = BASE_DIR / "iron_condor_desk.py"   # only used as the desk's __file__ (its data folder = this folder)
CONDOR = {"mod": None, "err": "", "login_at": 0.0}
CONDOR_LOCK = threading.RLock()
CONDOR_SHIM = r"""<script>/* runs inside the scanner's Iron Condor tab: keep every call under /condor/ */
(function(){var P='/condor',f=window.fetch.bind(window);
window.fetch=function(u,o){if(typeof u==='string'&&u.charAt(0)==='/'&&u.indexOf(P+'/')!==0)u=P+u;return f(u,o)};
document.addEventListener('click',function(e){var a=e.target&&e.target.closest?e.target.closest('a[href^="/"]'):null;if(!a)return;
 var h=a.getAttribute('href');if(h.indexOf(P+'/')!==0){h=P+h;a.setAttribute('href',h)}
 if(/\/login/.test(h)&&window.top!==window)a.target='_top'},true);})();</script>"""


def _kite_key(cfg_key):
    k = str(cfg_key or "").strip()
    return "" if (not k or k.startswith(("your_", "XXXX"))) else k


def _condor_share_limits(mod):
    """The desk's Kite client uses the scanner's limiters: Kite allows 1 quote / 3 history calls per second
    per app, and both tools (plus the index ticker) run in one process with one login."""
    K = getattr(mod, "Kite", None)
    if K is None or getattr(K, "_scanner_shared", False):
        return
    orig = K.__init__

    def init(self, *a, **k):
        orig(self, *a, **k)
        if hasattr(self, "qlim"):
            self.qlim = shared_limiter("kite_quote", lambda: RateLimiter(1, window=1.15))
        if hasattr(self, "hlim"):
            self.hlim = shared_limiter("kite_hist", lambda: RateLimiter(3, window=1.15))
    K.__init__ = init
    K._scanner_shared = True

CONDOR_OTHER = ("fyers", "shoonya")          # Kite positions the desk reads itself


def _condor_rows(b):
    """Fresh FYERS / Shoonya positions for the Iron Condor desk (reuses the Positions tab's data, max 60 s old)."""
    if b not in tab_src("pos") or not all(broker_ready(b)):
        return []
    st = POS["data"].setdefault(b, {})
    if time.time() - st.get("at", 0) > 60 or not st.get("ok"):
        try:
            POS_FETCH[b](st, False, False)
            st.update(ok=True, err="", at=time.time())
        except BrokerAuthError as e:
            st.update(ok=False, err=str(e), auth=True, at=time.time())
            return []
        except Exception as e:
            st.update(ok=False, err=f"{type(e).__name__}: {e}"[:220], at=time.time())
            return []
    return list(st.get("positions") or [])


def _condor_kite_fmt(db, r):
    """One FYERS / Shoonya position row -> Kite-style row with the matching Kite NFO symbol (None if not found)."""
    if not r.get("qty"):
        return None
    base = dict(quantity=int(r["qty"]), average_price=r.get("avg") or 0, last_price=r.get("ltp"), pnl=r.get("pnl"),
                product=r.get("prd"))
    und, typ = r.get("und"), r.get("typ")
    if typ == "EQ":
        return dict(base, tradingsymbol=und, exchange="NSE") if und in db.opts else None
    try:
        exp = date.fromisoformat(r.get("exp") or "")
    except ValueError:
        return None
    if typ == "FUT":
        f = db.fut(und, exp)
        return dict(base, tradingsymbol=f["ts"], exchange=f.get("ex") or "NFO") if f and f["exp"].month == exp.month else None
    if typ not in ("CE", "PE") or r.get("strike") is None or und not in db.opts:
        return None
    K = float(r["strike"])
    exps = db.expiries(und)
    cands = [e for e in exps if e == exp] or [e for e in exps if (e.year, e.month) == (exp.year, exp.month)][-1:]
    for e in cands:
        rec = (db.opts[und][e].get(K) or {}).get(typ)
        if rec:
            return dict(base, tradingsymbol=rec["ts"], exchange=rec.get("ex") or "NFO")
    return None


def _condor_why(ex, in_nfo, has_opts):
    ex = ex.upper()
    if ex in ("NSE", "BSE"):
        return "shares - this tab tracks F&O positions only" if not has_opts else "shares with no option position on the same stock"
    if ex in ("BFO", "BCD"):
        return "BSE F&O contract not found in today's SENSEX / BANKEX list (expired?)"
    if ex == "NFO" and not in_nfo:
        return "not in today's NSE F&O list (expired contract?)"
    if ex and ex != "NFO":
        return f"{ex} contract - not NSE F&O"
    return "could not match it to an NSE F&O contract"


def _condor_multi_broker(mod):
    """Iron Condor 'Live positions': Kite (read by the desk) + FYERS + Shoonya (from the scanner's logins)."""
    E = getattr(mod, "Engine", None)
    if E is None or getattr(E, "_scanner_multi", False):
        return
    orig_bg, orig_bm = E.build_groups, E.build_monitor

    def build_groups(self, pos):
        groups = orig_bg(self, pos)
        if getattr(self.src, "demo", False) or not self.db:
            self._scanner_note = None
            return groups
        note = {"at": ist_now().strftime("%H:%M:%S"), "brokers": [], "hidden": []}
        shown = {L["ts"] for g in groups if g.get("src") == "kite" for L in g["legs"]}
        n_open = 0
        for p in pos or []:
            if not p.get("quantity"):
                continue
            n_open += 1
            ts, ex = str(p.get("tradingsymbol") or ""), str(p.get("exchange") or "")
            if ts in shown:
                continue
            note["hidden"].append({"b": "kite", "sym": ts, "why": _condor_why(ex, ts in self.db.by_ts, ts in self.db.opts)})
        note["brokers"].append({"b": "kite", "label": "Kite", "open": n_open, "shown": len(shown), "state": "ok"})
        use = tab_src("pos")
        for b in CONDOR_OTHER:
            conf, li = broker_ready(b)
            if b not in use or not (conf and li):
                note["brokers"].append({"b": b, "label": POS_LABEL[b], "state": "off" if b not in use else
                                        ("no keys" if not conf else "not logged in")})
                continue
            rows, miss, src_rows = [], [], [r for r in _condor_rows(b) if r.get("qty")]
            st = POS["data"].get(b) or {}
            for r in src_rows:
                k = _condor_kite_fmt(self.db, r)
                if k:
                    rows.append((k, r))
                else:
                    t = r.get("typ")
                    why = ("shares - this tab tracks F&O positions only" if t == "EQ" else
                           _condor_why(str(r.get("exch") or ""), False, False))
                    note["hidden"].append({"b": b, "sym": r.get("disp") or r.get("tsym"), "why": why})
                    if t in ("CE", "PE", "FUT"):
                        miss.append(r.get("tsym") or "")
            key = (b, tuple(sorted(miss)))
            if miss and key not in CONDOR.setdefault("miss_logged", set()):
                CONDOR["miss_logged"].add(key)
                log(f"Iron Condor tab: {POS_LABEL[b]} position(s) not in the NSE F&O list, shown only in Positions: {', '.join(miss)}")
            extra = []
            if rows:
                saved = self.journal
                self.journal = {"paper": [], "credit_override": saved.get("credit_override") or {}}
                try:
                    extra = orig_bg(self, [k for k, _ in rows])
                finally:
                    self.journal = saved
                for g in extra:
                    g["gid"] = b + g["gid"][len("kite"):] if g["gid"].startswith("kite:") else f"{b}:{g['gid']}"
                    g["src"] = b
                groups += extra
            got = {L["ts"] for g in extra for L in g["legs"]}
            for k, r in rows:
                if k["tradingsymbol"] not in got:
                    note["hidden"].append({"b": b, "sym": r.get("disp") or r.get("tsym"),
                                           "why": "shares with no option position on the same stock"})
            note["brokers"].append({"b": b, "label": POS_LABEL[b], "open": len(src_rows), "shown": len(got),
                                    "state": "ok" if st.get("ok") else (st.get("err") or "loading")})
        self._scanner_note = note
        return groups

    def build_monitor(self, groups, *a, **k):
        out = orig_bm(self, groups, *a, **k)
        for m in out:
            if m.get("src") in CONDOR_OTHER:
                bp = [L.get("kite_pnl") for L in m.get("legs") or [] if L.get("kite_pnl") is not None]
                m["kite_pnl"] = round(sum(bp), 2) if bp else None
        return out
    orig_ps = E.public_state

    def public_state(self):
        out = orig_ps(self)
        out["broker_note"] = getattr(self, "_scanner_note", None)
        return out
    E.build_groups, E.build_monitor, E.public_state, E._scanner_multi = build_groups, build_monitor, public_state, True


# Small changes applied to the built-in desk's source when it loads: SENSEX / BANKEX (BSE F&O) positions are
# monitored in its "Live positions" too. A change whose text is not found (a newer desk) is skipped with a note.
CONDOR_SRC_PATCHES = (
    ('"MIDCPNIFTY": "NIFTY MID SELECT", "NIFTYNXT50": "NIFTY NEXT 50"}',
     '"MIDCPNIFTY": "NIFTY MID SELECT", "NIFTYNXT50": "NIFTY NEXT 50", "SENSEX": "SENSEX", "BANKEX": "BANKEX"}\n'
     'BSE_IDX = ("SENSEX", "BANKEX")'),
    ('"type": t, "lot": int(float(r.get("lot_size") or 1))}',
     '"type": t, "lot": int(float(r.get("lot_size") or 1)), "ex": str(r.get("exchange") or "NFO")}'),
    ('    return "NSE:" + INDEX_SPOT.get(name, name)\n',
     '    return ("BSE:" if name in BSE_IDX else "NSE:") + INDEX_SPOT.get(name, name)\n\n\n'
     'def qkey(db, ts):\n    rec = db.by_ts.get(ts) if db else None\n    return ((rec or {}).get("ex") or "NFO") + ":" + ts\n'),
    ('        self.db = InstrumentDB(rows["NFO"], rows["NSE"])\n',
     '        bfo = []\n'
     '        try:                                   # SENSEX / BANKEX options + futures (BSE F&O)\n'
     '            p = DATA / f"instruments_BFO_{d}.csv"\n'
     '            if p.exists():\n'
     '                bfo = list(csv.DictReader(io.StringIO(p.read_text(encoding="utf-8"))))\n'
     '            else:\n'
     '                log("Downloading BFO instrument list (SENSEX / BANKEX) ...")\n'
     '                bfo = [r for r in self.src.instruments("BFO") if str(r.get("name") or "").strip(\'"\') in BSE_IDX]\n'
     '                if bfo:\n'
     '                    with p.open("w", newline="", encoding="utf-8") as f:\n'
     '                        w = csv.DictWriter(f, fieldnames=list(bfo[0].keys()))\n'
     '                        w.writeheader()\n'
     '                        w.writerows(bfo)\n'
     '                for old in DATA.glob("instruments_BFO_*.csv"):\n'
     '                    if old != p:\n'
     '                        old.unlink(missing_ok=True)\n'
     '        except KiteAuthError:\n'
     '            raise\n'
     '        except Exception as e:\n'
     '            log(f"BFO instrument list not loaded ({e}) - SENSEX / BANKEX positions will not show")\n'
     '        for r in bfo:\n'
     '            r["exchange"] = "BFO"\n'
     '        self.db = InstrumentDB(rows["NFO"] + bfo, rows["NSE"])\n'),
    ('["NFO:" + f["ts"] for f in futs.values() if f]', '[qkey(self.db, f["ts"]) for f in futs.values() if f]'),
    ('                chain_keys.append("NFO:" + L["ts"])\n', '                chain_keys.append(qkey(self.db, L["ts"]))\n'),
    ('            if p.get("exchange") != "NFO":\n', '            if p.get("exchange") not in ("NFO", "BFO"):\n'),
    ('q.get(("NSE:" if L["type"] == "EQ" else "NFO:") + L["ts"])', 'q.get("NSE:" + L["ts"] if L["type"] == "EQ" else qkey(self.db, L["ts"]))'),
    ('self.src.quote(["NFO:" + x["ts"] for x in need])', 'self.src.quote([qkey(self.db, x["ts"]) for x in need])'),
    ('q_price(q.get("NFO:" + x["ts"]))[3]', 'q_price(q.get(qkey(self.db, x["ts"])))[3]'),
)


def _condor_patch_src(src):
    miss = 0
    for a, b in CONDOR_SRC_PATCHES:
        if src.count(a) == 1:
            src = src.replace(a, b)
        else:
            miss += 1
    if miss:
        log(f"Iron Condor desk: {miss} SENSEX/BANKEX change(s) did not fit this desk version - BSE F&O may not show")
    return src


def condor_module():
    """Start the built-in Iron Condor Desk once (Kite mode; Demo can be chosen in its Settings)."""
    with CONDOR_LOCK:
        if CONDOR["mod"] is not None:
            return CONDOR["mod"]
        try:
            src = _condor_patch_src(zlib.decompress(base64.b64decode("".join(CONDOR_DESK_B64))).decode("utf-8"))
            mod = types.ModuleType("iron_condor_desk")
            mod.__file__ = str(CONDOR_FILE)
            sys.modules["iron_condor_desk"] = mod
            exec(compile(src, "iron_condor_desk.py", "exec"), mod.__dict__)
            port = getattr(SERVER_ARGS, "port", 8000) or 8000
            mod.PORT, mod.REDIRECT_URL = port, f"http://127.0.0.1:{port}/callback"   # served by this scanner
            _condor_share_limits(mod)
            _condor_multi_broker(mod)
            mod.ENGINE = mod.Engine(demo=False)
            CONDOR.update(mod=mod, err="")
            log(f"Iron Condor desk started ({CONDOR_DESK_VERSION}) -> tab 'Iron condor'")
        except Exception as e:
            sys.modules.pop("iron_condor_desk", None)
            CONDOR["err"] = f"{type(e).__name__}: {e}"
            log(f"Iron Condor desk could not start: {CONDOR['err']}")
            traceback.print_exc()
            return None
    try:
        condor_sync_token()
    except Exception as e:
        log(f"Iron Condor token sync: {e}")
    return CONDOR["mod"]


def _condor_engine():
    mod = CONDOR.get("mod")
    return getattr(mod, "ENGINE", None) if mod else None


def condor_sync_token():
    """One Kite login for both tabs: copy the newer access token to the other side (same API key only)."""
    eng = _condor_engine()
    src = getattr(eng, "src", None) if eng else None
    if src is None or getattr(src, "demo", False):
        return
    try:
        kc = load_cfg("kite")
        sk = _kite_key(kc.get("api_key"))
    except Exception:
        kc, sk = {}, ""
    if not sk:
        return
    if _kite_key(getattr(src, "api_key", "")) != sk:      # central: the desk always uses the Settings page's Kite app
        src.api_key = sk
        if hasattr(src, "api_secret"):
            src.api_secret = kc.get("api_secret")
        src.token = None
        log("Iron Condor tab now uses the Kite keys from Settings")
    mod = CONDOR["mod"]
    stok, ctok = load_token("kite"), getattr(src, "token", None)
    if not stok and not ctok or stok == ctok:
        return
    tfile = getattr(mod, "TOKEN_FILE", None)
    s_m = _tok_file("kite").stat().st_mtime if (stok and _tok_file("kite").exists()) else 0
    c_m = tfile.stat().st_mtime if (ctok and tfile is not None and tfile.exists()) else 0
    if stok and (not ctok or s_m >= c_m):
        src.token = stok
        if tfile is not None:
            tfile.parent.mkdir(parents=True, exist_ok=True)
            tfile.write_text(json.dumps({"access_token": stok, "user": getattr(src, "user", "") or "",
                                         "saved_at": ist_now().isoformat()}), encoding="utf-8")
        if getattr(eng, "error", ""):
            eng.error = ""
        if hasattr(eng, "kick"):
            eng.kick.set()
        log("Kite login shared with the Iron Condor tab")
    elif ctok:
        save_token("kite", ctok)
        log("Kite login from the Iron Condor tab shared with the scanner")


def condor_login_url():
    """Kite login started from the Iron Condor tab (keys of the scanner if they are the same app)."""
    CONDOR["login_at"] = time.time()
    eng = _condor_engine()
    try:
        kc = load_cfg("kite")
    except Exception:
        kc = {}
    ck = _kite_key(getattr(getattr(eng, "src", None), "api_key", "")) if eng else ""
    if _kite_key(kc.get("api_key")) and (not ck or ck == _kite_key(kc.get("api_key"))):
        return KiteSource().login_url()
    return eng.login_url() if eng and hasattr(eng, "login_url") else None


CONDOR_CENTRAL_SHIM = r"""<script>/* Iron Condor tab: the Kite login + keys live on the scanner's Settings page only */
(function(){if(window.top===window)return;
function goSet(){try{top.setView('set')}catch(e){}}window.__goSet=goSet;
document.addEventListener('DOMContentLoaded',function(){
 var b=document.getElementById('bLogin');if(b){b.textContent='Log in (scanner Settings)';b.setAttribute('href','#');b.removeAttribute('target');
  b.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();goSet()},true)}
 var oS=window.rSettings;if(oS)window.rSettings=function(){oS.apply(this,arguments);var sec=document.querySelector('#t-settings .sec');if(!sec)return;
  var demo=(typeof S!=='undefined'&&S&&S.mode==='demo');
  sec.innerHTML='<h2>1 · Kite login – one login for the whole scanner</h2>'+
   '<p class="note" style="margin:0 0 10px">This tab uses the same Kite API key and the same daily login as every other tab. '+
   'Keys, Log in and Log out are on the scanner\'s <b>Settings</b> page (the status button at the top right). Nothing to enter here.</p>'+
   '<div style="display:flex;gap:8px;flex-wrap:wrap"><button class="pri" onclick="__goSet()">Open scanner Settings</button><span class="sp"></span>'+
   '<button onclick="setMode(\''+(demo?'kite':'demo')+'\')">'+(demo?'Switch to real Kite data':'Try demo market (no login)')+'</button></div>'};
 var oP=window.rPos;if(oP)window.rPos=function(){oP.apply(this,arguments);var N=(typeof S!=='undefined'&&S)?S.broker_note:null,el=document.getElementById('t-positions');if(!N||!el)return;
  var E=function(x){return String(x==null?'':x).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
  var bs=N.brokers.map(function(x){var c=x.state==='ok'?'ok':(x.state==='off'?'':'bad');var t=x.state==='ok'?(x.open+' open · '+x.shown+' shown here'):x.state==='off'?'not ticked in Settings → Positions':E(x.state);
   return '<span class="chip '+c+'" title="'+E(x.label+': '+t)+'"><b>'+E(x.label)+'</b> '+t+'</span>'}).join(' ');
  var h='<div class="sec" style="padding:10px 14px;margin:0 0 12px"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><b>Brokers</b>'+bs+'<span class="sp"></span><span class="mut" style="font-size:12px">checked '+E(N.at)+' · <a href="#" style="color:var(--bl)" onclick="refreshNow();return false">check again now</a></span></div>';
  if(N.hidden.length)h+='<div class="mut" style="margin-top:8px;font-size:12px"><b>Open but not shown in this tab ('+N.hidden.length+')</b> – they are in the scanner\'s Positions tab:<ul style="margin:4px 0 0;padding-left:18px">'+
   N.hidden.map(function(x){return '<li><b style="color:var(--t)">'+E(x.sym)+'</b> ('+E(({kite:'Kite',fyers:'FYERS',shoonya:'Shoonya'})[x.b]||x.b)+') – '+E(x.why)+'</li>'}).join('')+'</ul></div>';
  el.insertAdjacentHTML('afterbegin',h+'</div>')};
 var oE=window.empty;if(oE)window.empty=function(){if(typeof S!=='undefined'&&S&&!S.logged_in)return '<div class="sec"><h2>Not connected</h2><p>Log in to Kite once on the scanner '+
   '<a href="#" style="color:var(--bl)" onclick="__goSet();return false">Settings page</a> – every tab uses that login. Or try the <b>Demo market</b> in this tab\'s Settings.</p></div>';return oE.apply(this,arguments)};
});})();</script>"""


CONDOR_PAGE_FIX = (
    ("${m.src=='paper'?'PAPER':'Kite'}", "${m.src=='paper'?'PAPER':({kite:'Kite',fyers:'FYERS',shoonya:'Shoonya'})[m.src]||m.src}"),
    ("sect('Your Kite positions',live.length,'– real trades from your Kite account')",
     "sect('Your broker positions',live.length,'– real trades from Kite, FYERS and Shoonya (accounts ticked in scanner Settings → Positions)')"),
    ("<span>Kite: ${rs(m.kite_pnl)}</span>", "<span>${({kite:'Kite',fyers:'FYERS',shoonya:'Shoonya'})[m.src]||'Broker'}: ${rs(m.kite_pnl)}</span>"),
    ("'No open option positions in Kite.'", "'No open option positions at Kite, FYERS or Shoonya.'"),
    ("Your Kite F&O option positions appear here automatically", "Your F&O option positions from Kite, FYERS and Shoonya appear here automatically"),
)


def condor_page(page):
    for a, b in CONDOR_PAGE_FIX:
        page = page.replace(a, b)
    page = page.replace('href="/login"', 'href="/condor/login" target="_top"')
    i = page.find("<head>")
    shim = THEME_SHIM + CONDOR_SHIM + CONDOR_CENTRAL_SHIM + CONDOR_LIGHT
    return page[:i + 6] + shim + page[i + 6:] if i >= 0 else shim + page


def condor_missing_page():
    err = (CONDOR.get("err") or "not started").replace("&", "&amp;").replace("<", "&lt;")
    return ("<!doctype html><html><head><meta charset='utf-8'><title>Iron Condor</title></head>"
            "<body style='background:#0a0e16;color:#e6e9ef;font:14px Segoe UI,Arial;padding:40px'>"
            "<h2>Iron Condor desk could not start</h2><p style='color:#f87171'>" + err + "</p>"
            "<p>Close the scanner window and start it again. If this stays, send a screenshot of the black "
            "scanner window.</p></body></html>")


_CONDOR_CLS = {}


def condor_dispatch(h, method):
    """Serve /condor/... with the desk's own request handler (path prefix removed)."""
    u = urlparse(h.path)
    if u.path == "/condor":
        h.send_response(302)
        h.send_header("Location", "/condor/")
        h.end_headers()
        return
    mod = condor_module()
    sub = h.path[len("/condor"):] or "/"
    if mod is None:
        if method == "POST":
            return h._send(503, json.dumps({"ok": False, "error": "Iron Condor desk not loaded"}))
        return h._send(200, condor_missing_page(), "text/html; charset=utf-8")
    sp = urlparse(sub).path
    if method == "GET" and sp in ("/", "/index.html") and isinstance(getattr(mod, "PAGE", None), str):
        return h._send(200, condor_page(mod.PAGE), "text/html; charset=utf-8")
    if method == "GET" and sp == "/login":
        url = condor_login_url()
        h.send_response(303)
        h.send_header("Location", url or "/condor/#settings")
        h.end_headers()
        return
    cls = _CONDOR_CLS.get(id(mod))
    if cls is None:
        base = mod.Handler

        class Mounted(base):
            def send_header(self, k, v):
                if k.lower() == "location" and str(v).startswith("/") and not str(v).startswith("/condor/"):
                    v = "/condor" + str(v)
                return BaseHTTPRequestHandler.send_header(self, k, v)
        cls = _CONDOR_CLS[id(mod)] = Mounted
    orig_cls, orig_path = h.__class__, h.path
    try:
        h.path, h.__class__ = sub, cls
        getattr(h, "do_" + method)()
    finally:
        h.__class__, h.path = orig_cls, orig_path
    if method == "POST" and sp in ("/api/settings", "/api/mode"):
        try:
            condor_sync_token()          # keys / login always come back to the scanner's Settings page
        except Exception as e:
            log(f"Iron Condor token sync: {e}")


# ============================================================ Order Block scanner as a dashboard tab
# order_block_scanner.py (built separately; Flask + kiteconnect / fyers-apiv3) is stored INSIDE this file
# (OB_B64 at the bottom). It runs in this process and its Flask app is mounted under /ob/ - one port,
# one Kite login, one Kite rate limit. Its files live in the "order_block" folder next to this script
# (order_block_config.json, data/). It starts the first time you open the "Order block" tab.
OB_DIR = BASE_DIR / "order_block"
OB = {"mod": None, "err": "", "loading": False, "login_at": 0.0, "login_broker": "", "tried": None}
OB_LOCK = threading.Lock()
THEME_SHIM = (r"""<script>(function(){var d=document.documentElement;try{var t=localStorage.getItem('nse-theme')||'dark';"""
              r"""d.dataset.theme=t;localStorage.setItem('ob-theme',t)}catch(e){}if(window.top!==window)d.classList.add('embedded')})()</script>""")
OB_SETTINGS_SHIM = (r"""<script>(function(){if(window.top===window)return;function go(){try{top.setView('set')}catch(e){}"""
                    r"""setTimeout(function(){location.hash='#xray'},0)}if(location.hash==='#settings')go();"""
                    r"""window.addEventListener('hashchange',function(){if(location.hash==='#settings')go()});})()</script>""")
OB_SHIM = (THEME_SHIM + OB_SETTINGS_SHIM + CONDOR_SHIM.replace("P='/condor'", "P='/ob'").replace("Iron Condor tab", "Order Block tab") +
           "<style>html.embedded .top>.status,html.embedded .top>#themeBtn,html.embedded #nav a[data-tab=settings]{display:none!important}"
           "html:not(.embedded) .scn{display:none}</style>")
OB_SCN_NOTE = ('<p class="note scn">Broker keys, the daily Kite / FYERS / Shoonya logins and the scan data source are on the '
               '<a href="#" style="color:var(--blue);font-weight:600" onclick="try{top.setView(\'set\')}catch(e){};return false">'
               'Settings page</a> (click the status button at the top right).</p>')
# light theme for the Iron Condor desk (it is dark-only by itself); the dashboard's theme switch sets data-theme
CONDOR_LIGHT = r"""<style>
html[data-theme=light]{--bg:#eef2f5;--p:#ffffff;--p2:#f6f8fa;--b:#e2e8ee;--t:#0d1620;--m:#6c7a89;--g:#0f9f6e;--r:#e2475b;--y:#b7791f;--bl:#1f6feb;--pu:#7c3aed;color-scheme:light}
html[data-theme=light] .chip.ok{border-color:#bfe8d3}html[data-theme=light] .chip.bad{border-color:#f6cfd5}html[data-theme=light] .chip.warn{border-color:#f1dca8}
html[data-theme=light] button.pri,html[data-theme=light] .btn.pri{color:#fff}
html[data-theme=light] .err{background:#fdeef0;border-color:#f6cfd5;color:#b3263a}
html[data-theme=light] .v.TRADE,html[data-theme=light] .v.SAFE{background:#e3f6ec}html[data-theme=light] .v.WATCH{background:#fbf0d6}
html[data-theme=light] .v.SKIP,html[data-theme=light] .v.NOSETUP{background:#eef2f6}html[data-theme=light] .v.AVOID,html[data-theme=light] .v.ACT{background:#fdeef0}
html[data-theme=light] .v.BOOK{background:#e6f0fd}
html[data-theme=light] .bar{background:linear-gradient(90deg,#f8d7dc 0,#f8d7dc var(--a),#fbe9c2 var(--a),#fbe9c2 var(--b2),#cdeedd var(--b2),#cdeedd var(--c),#fbe9c2 var(--c),#fbe9c2 var(--d),#f8d7dc var(--d))}
html[data-theme=light] .mk{background:#0d162066}html[data-theme=light] .mk.s{background:#0d1620}html[data-theme=light] .mk.s i{color:#0d1620}
html[data-theme=light] .guid,html[data-theme=light] [style*="background:#101826"]{background:#eef5ff!important;border-color:#cfe0f5!important}
html[data-theme=light] .ch .atm td{background:#e6effc}html[data-theme=light] .ch .cond td.k{background:#ede4fb}
html[data-theme=light] [style*="background:#0d1117ee"]{background:#ffffffee!important}
html[data-theme=light] [style*="background:#ffffff08"]{background:#0d16200a!important}
html[data-theme=light] svg [stroke="#fff"]{stroke:#0d1620}html[data-theme=light] svg [fill="#fff"]{fill:#0d1620}
html[data-theme=light] svg [stroke="#ffffff80"]{stroke:#0d162080}html[data-theme=light] svg [stroke="#ffffff0d"]{stroke:#0d162014}
html[data-theme=light] svg [fill="#ffffff08"]{fill:#0d16200a}
html[data-theme=light] #toast .al{box-shadow:0 6px 20px rgba(16,24,40,.18)}
html[data-theme=light] [style*="background:#1c2a3d"]{background:#e6effc!important}html[data-theme=light] [style*="background:#2a1f45"]{background:#ede4fb!important}
html[data-theme=light] [style*="background:#ffffff0a"]{background:#0d16200d!important}html[data-theme=light] svg [stroke="#ffffff40"]{stroke:#0d162040}
</style>"""


def ob_module(start=True):
    """The Order Block module once it is running; starts loading it in the background the first time."""
    with OB_LOCK:
        if OB["mod"] is not None or OB["loading"] or not start:
            return OB["mod"]
        OB["loading"], OB["err"] = True, ""
    threading.Thread(target=_ob_load, daemon=True).start()
    return None


def _ob_share_limits(mod):
    for cls_name, pairs in (("KiteBroker", (("hist_rl", "kite_hist", lambda: RateLimiter(3, window=1.15)),
                                             ("quote_rl", "kite_quote", lambda: RateLimiter(1, window=1.15)))),
                            ("FyersBroker", (("rl", "fyers", lambda: RateLimiter(4, 40, 4800, name="fyers")),))):
        K = getattr(mod, cls_name, None)
        if K is None or getattr(K, "_scanner_shared", False):
            continue
        orig = K.__init__

        def init(self, *a, _orig=orig, _pairs=pairs, **k):
            _orig(self, *a, **k)
            for attr, key, make in _pairs:
                if hasattr(self, attr):
                    setattr(self, attr, shared_limiter(key, make))
        K.__init__ = init
        K._scanner_shared = True


def _ob_load():
    try:
        log("Starting the Order Block scanner (first time: installs flask, requests and the broker library) ...")
        OB_DIR.mkdir(parents=True, exist_ok=True)
        src = zlib.decompress(base64.b64decode("".join(OB_B64))).decode("utf-8")
        mod = types.ModuleType("order_block_scanner")
        mod.__file__ = str(OB_DIR / "order_block_scanner.py")
        sys.modules["order_block_scanner"] = mod
        exec(compile(src, "order_block_scanner.py", "exec"), mod.__dict__)
        for hd in logging.getLogger().handlers:       # its details go to order_block/data/app.log;
            if type(hd) is logging.StreamHandler:     # the black window only shows warnings / errors
                hd.setLevel(logging.WARNING)
        mod.cfg["port"] = getattr(SERVER_ARGS, "port", 8000) or 8000      # redirect URL shown = this scanner
        if not mod.cfg.get("kite_api_key"):                                  # reuse the scanner's Kite keys
            try:
                kc = load_cfg("kite")
                mod.cfg.update(kite_api_key=kc["api_key"], kite_api_secret=kc["api_secret"])
                mod.save_cfg(mod.cfg)
                log("Order Block: using the Kite keys from broker_config.json")
            except Exception:
                pass
        if not mod.cfg.get("fyers_client_id"):                               # ... and the FYERS keys
            try:
                fc = load_cfg("fyers")
                mod.cfg.update(fyers_client_id=fc["client_id"], fyers_secret_key=fc["secret_key"])
                mod.save_cfg(mod.cfg)
            except Exception:
                pass
        mod.store.cfg = mod.cfg
        _ob_share_limits(mod)
        OB.update(mod=mod, err="")
        log(f"Order Block scanner ready ({OB_VERSION}) -> tab 'Order block'")
        ob_central()
    except BaseException as e:      # pip failures raise CalledProcessError / SystemExit
        sys.modules.pop("order_block_scanner", None)
        msg = f"{type(e).__name__}: {e}"
        if "CalledProcessError" in msg or "pip" in msg.lower():
            msg += (" - Python could not install flask / requests / kiteconnect. Open Command Prompt and run: "
                    "python -m pip install flask requests kiteconnect   then start the scanner again.")
        OB["err"] = msg
        log(f"Order Block scanner could not start: {msg}")
    finally:
        OB["loading"] = False


def _ob_session(mod):
    try:
        d = json.loads(Path(mod.SESSION).read_text())
        return d if d.get("date") == mod.today() else {}
    except Exception:
        return {}


def _ob_same_app(mod, b):
    """The Order Block tab and the scanner use the same Kite app / FYERS app -> one login for both."""
    try:
        c = load_cfg(b)
    except Exception:
        return False
    if b == "kite":
        k = _kite_key(c.get("api_key"))
        return bool(k) and k == _kite_key(mod.cfg.get("kite_api_key"))
    if b == "fyers":
        k = str(c.get("client_id") or "").strip()
        return bool(k) and k == str(mod.cfg.get("fyers_client_id") or "").strip()
    return False


OB_RULE_SKIP = ("broker", "port", "kite_api_key", "kite_api_secret", "fyers_client_id", "fyers_secret_key")
OB_RULE_LBL = {"quote_seconds": "Quote refresh (seconds)", "min_rr": "Minimum R:R to highlight",
               "board_size": "Stocks per side on the board", "picks_per_side": "Picks per side",
               "sector_cap": "Max picks from one sector", "event_pct": "Event-risk fall (%)"}


def ob_central(force=False):
    """The Order block tab is fed centrally: broker = its source on the Settings page, keys + daily login = the
    Settings page's. Connects by itself whenever that broker is logged in; retries a failed start every 2 min."""
    mod = OB.get("mod")
    if mod is None:
        return False
    bn = tab_src("ob")
    lbl = POS_LABEL[bn]
    changed = mod.cfg.get("broker") != bn
    mod.cfg["broker"] = bn
    for b, pairs in (("kite", (("api_key", "kite_api_key"), ("api_secret", "kite_api_secret"))),
                     ("fyers", (("client_id", "fyers_client_id"), ("secret_key", "fyers_secret_key")))):
        try:
            c = load_cfg(b)
        except Exception:
            continue
        for ck, ok in pairs:
            if c.get(ck) and mod.cfg.get(ok) != c[ck]:
                mod.cfg[ok] = c[ck]
                changed = True
    if changed:
        mod.save_cfg(mod.cfg)
        mod.store.cfg = mod.cfg
    stok = load_token(bn)
    if not stok:                                   # adopt a login made earlier from the tab itself
        sess = _ob_session(mod)
        if sess.get("broker") == bn and sess.get("token"):
            save_token(bn, sess["token"])
            stok = sess["token"]
    b = mod.store.broker
    st = mod.store.status or {}
    state = st.get("state")
    if not stok:
        OB["why"] = f"{lbl} is not logged in today - log in on the Settings page (status button, top right)."
        if state == "idle":
            st["msg"] = "Not connected. " + OB["why"]
        return False
    OB["why"] = ""
    same = b is not None and getattr(b, "name", "") == bn and OB.get("conn_tok") == stok
    if same and state not in ("idle", "error"):
        return False                               # running on the current login
    if same and state == "error" and not force and time.time() - OB.get("retry_at", 0) < 120:
        return False
    kb = mod.make_broker(bn)
    kb.use_token(stok)
    mod.save_session(bn, stok)
    OB.update(conn_tok=stok, tried=stok, retry_at=time.time())
    mod.store.connect(kb)
    log(f"Order block tab connected with the {lbl} login from Settings")
    return True


ob_sync_token = ob_central                         # older call sites


def ob_status():
    mod = OB.get("mod")
    if mod is None:
        return {"loaded": False, "loading": OB.get("loading", False), "err": OB.get("err", ""),
                "state": "off", "msg": OB.get("err") or ("Starting ..." if OB.get("loading") else "Not started yet")}
    st = mod.store.status or {}
    return {"loaded": True, "state": st.get("state"), "msg": OB.get("why") or st.get("msg") or "",
            "progress": st.get("progress"), "total": st.get("total"), "source": st.get("source"), "demo": st.get("demo")}


def ob_rules():
    mod = OB.get("mod")
    if mod is None:
        return None
    dc = getattr(mod, "DEFAULT_CFG", {}) or {}
    out = []
    for k, dv in dc.items():
        if k in OB_RULE_SKIP or any(w in k for w in ("secret", "api_key", "client_id", "token")) or isinstance(dv, (dict, list)):
            continue
        out.append({"k": k, "label": OB_RULE_LBL.get(k) or k.replace("_", " ").capitalize(), "v": mod.cfg.get(k, dv),
                    "type": "bool" if isinstance(dv, bool) else "num" if isinstance(dv, (int, float)) else "text"})
    return out


def ob_rules_save(vals):
    mod = OB.get("mod")
    if mod is None:
        raise BrokerError("The Order block tab isn't running yet")
    ok = {r["k"] for r in ob_rules()}
    body = {k: v for k, v in (vals or {}).items() if k in ok}
    with mod.app.test_client() as c:               # its own /api/config does the saving (and anything it needs)
        r = c.post("/api/config", json=body)
    if r.status_code != 200:
        raise BrokerError(f"Order block didn't accept the rules (HTTP {r.status_code})")
    return ob_rules()


def ob_broker_now():
    mod = OB.get("mod")
    if mod is not None:
        return mod.cfg.get("broker") or "kite"
    try:
        return json.loads((OB_DIR / "order_block_config.json").read_text(encoding="utf-8")).get("broker") or "kite"
    except Exception:
        return "kite"


def ob_set_broker(bn):
    tab_src_set("ob", bn)
    return {"ok": True, "msg": f"Order block uses {POS_LABEL[bn]}" + (" - connecting." if load_token(bn) else
                                                                     f" - log in to {POS_LABEL[bn]} above.")}


def ob_login_url(name):
    """Login started on the Order Block tab (opens the whole window: brokers can't be shown in a frame)."""
    mod = OB.get("mod")
    OB.update(login_at=time.time(), login_broker=name)
    if name in ("kite", "fyers"):
        mod.pending["broker"] = None
        return make_source(name).login_url()         # central login: the Settings page's app
    b = mod.make_broker(name)
    mod.pending["broker"] = b
    return b.login_url()


def ob_finish_login(q):
    """Kite / FYERS sent you back to /callback after a login that started on the Order Block tab."""
    mod = OB["mod"]
    args = {k: (v[0] if isinstance(v, list) else v) for k, v in q.items()}
    b = mod.pending.get("broker") or mod.make_broker("kite" if "request_token" in args else "fyers")
    token = b.finish_login(args)
    mod.save_session(b.name, token)
    mod.store.connect(b)
    if b.name in ("kite", "fyers") and _ob_same_app(mod, b.name):
        save_token(b.name, token)


def _ob_page(text):
    return ("<!doctype html><html><head><meta charset='utf-8'><title>Order Block</title>" + text +
            "</head><body style='background:#0a0e16;color:#e6e9ef;font:14px Segoe UI,Arial;padding:40px'>")


def ob_wait_page():
    if OB["err"]:
        err = OB["err"].replace("&", "&amp;").replace("<", "&lt;")
        return (_ob_page("") + "<h2>Order Block scanner could not start</h2><p style='color:#f87171'>" + err +
                "</p><p><a style='color:#7fb0ff' href='/ob/?retry=1'>Try again</a></p></body></html>")
    return (_ob_page("<script>setTimeout(function(){location.reload()},3000)</script>") + "<h2>Starting the Order Block scanner ...</h2>"
            "<p style='color:#8a94a6'>The very first time Python installs flask, requests and the broker library "
            "(about 30-60 s). This page refreshes by itself.</p></body></html>")


def _ob_wsgi(h, app, method, sub):
    pu = urlparse(sub)
    n = int(h.headers.get("Content-Length") or 0)
    body = h.rfile.read(n) if n else b""
    env = {"REQUEST_METHOD": method, "SCRIPT_NAME": "/ob", "PATH_INFO": unquote(pu.path) or "/",
           "QUERY_STRING": pu.query, "SERVER_NAME": "127.0.0.1",
           "SERVER_PORT": str(getattr(SERVER_ARGS, "port", 8000) or 8000), "SERVER_PROTOCOL": "HTTP/1.1",
           "REMOTE_ADDR": "127.0.0.1", "CONTENT_TYPE": h.headers.get("Content-Type", ""),
           "CONTENT_LENGTH": str(len(body)), "wsgi.version": (1, 0), "wsgi.url_scheme": "http",
           "wsgi.input": io.BytesIO(body), "wsgi.errors": sys.stderr, "wsgi.multithread": True,
           "wsgi.multiprocess": False, "wsgi.run_once": False}
    for k, v in h.headers.items():
        key = "HTTP_" + k.upper().replace("-", "_")
        if key not in ("HTTP_CONTENT_TYPE", "HTTP_CONTENT_LENGTH"):
            env[key] = v
    got, out = {}, []

    def start_response(status, headers, exc_info=None):
        got["status"], got["headers"] = status, headers
        return out.append
    result = app(env, start_response)
    try:
        for chunk in result:
            out.append(chunk)
    finally:
        if hasattr(result, "close"):
            result.close()
    data = b"".join(out)
    h.send_response(int(got["status"].split()[0]))
    for k, v in got["headers"]:
        lk = k.lower()
        if lk in ("content-length", "connection", "transfer-encoding"):
            continue
        if lk == "location":
            lu = urlparse(v)
            if (not lu.netloc or lu.hostname in ("127.0.0.1", "localhost")) and lu.path.startswith("/") \
                    and not lu.path.startswith("/ob/"):
                v = "/ob" + lu.path + (("?" + lu.query) if lu.query else "") + (("#" + lu.fragment) if lu.fragment else "")
        h.send_header(k, v)
    h.send_header("Content-Length", str(len(data)))
    h.end_headers()
    h.wfile.write(data)


def ob_dispatch(h, method):
    host = (h.headers.get("Host") or "").split(":")[0]
    if host not in ("127.0.0.1", "localhost"):
        return h._send(403, '{"error":"forbidden"}')
    if method == "POST":       # block other websites from posting to the local page
        org = h.headers.get("Origin") or ""
        if org and urlparse(org).hostname not in ("127.0.0.1", "localhost"):
            return h._send(403, '{"error":"forbidden"}')
    u = urlparse(h.path)
    if u.path == "/ob":
        h.send_response(302)
        h.send_header("Location", "/ob/")
        h.end_headers()
        return
    if "retry=1" in u.query and OB["err"]:
        OB["err"] = ""
    mod = ob_module()
    if mod is None:
        if method == "POST":
            return h._send(503, '{"error":"Order Block scanner is starting"}')
        return h._send(200, ob_wait_page(), "text/html; charset=utf-8")
    sub = h.path[len("/ob"):] or "/"
    sp = urlparse(sub).path
    try:
        if method == "GET" and sp in ("/", "/index.html"):
            page = mod.INDEX_HTML.replace('"/static/', '"/ob/static/')
            note = "<p class=\"note\">Broker logins expire every day, so log in once each morning before 09:15.</p>"
            page = page.replace(note, note + OB_SCN_NOTE, 1)
            i = page.find("<head>")
            page = page[:i + 6] + OB_SHIM + page[i + 6:] if i >= 0 else OB_SHIM + page
            return h._send(200, page, "text/html; charset=utf-8")
        if method == "GET" and sp == "/static/app.js":
            js = mod.APP_JS.replace('location.href = "/login?broker="', 'top.location.href = "/ob/login?broker="')
            js = js.replace('b = "Not connected. Go to Settings → enter your Kite or FYERS API details → Log in.";', 'b = st.msg || "Not connected.";')
            js = js.replace("Not connected. Go to Settings →", "Not connected. Click the status button at the top right →")
            return h._send(200, js, "application/javascript; charset=utf-8")
        if method == "GET" and sp == "/login":
            name = (parse_qs(urlparse(sub).query).get("broker") or [mod.cfg.get("broker", "kite")])[0]
            name = name if name in ("kite", "fyers") else "kite"
            try:
                loc = ob_login_url(name)
            except Exception as e:
                return h._send(200, _ob_page("") + f"<h2>Login not possible</h2><p style='color:#f87171'>"
                               f"{str(e).replace('<', '&lt;')}</p><p><a style='color:#7fb0ff' href='/#ob'>Back</a>"
                               "</p></body></html>", "text/html; charset=utf-8")
            h.send_response(303)
            h.send_header("Location", loc)
            h.end_headers()
            return
        if sp in ("/callback", "/kite/callback", "/fyers/callback"):
            h.send_response(303)
            h.send_header("Location", "/callback" + (("?" + urlparse(sub).query) if urlparse(sub).query else ""))
            h.end_headers()
            return
        if method == "POST" and sp == "/api/disconnect":
            OB["tried"] = load_token("kite")     # you logged out of the tab: don't reconnect it by itself
        return _ob_wsgi(h, mod.app, method, sub)
    except (BrokenPipeError, ConnectionResetError):
        pass


# ============================================================ LIVE POSITIONS (Kite + FYERS + Shoonya, read-only)
# Polls each logged-in broker every 5 s while the Positions tab (or a position alert) is in use. Never places orders.
POS = {"use": list(("kite", "fyers", "shoonya")), "seen": 0.0, "hseen": 0.0, "wake": threading.Event(), "data": {}, "users": {}, "spot": {}, "spot_at": 0.0,
       "prev": {}, "prev_day": None, "curve": [], "curve_day": None, "curve_at": 0.0, "curve_saved": 0.0,
       "lock": threading.Lock(), "running": False}
POS_BROKERS = ("kite", "fyers", "shoonya")
POS_LABEL = {"kite": "Kite", "fyers": "FYERS", "shoonya": "Shoonya"}
POS_ALERT_DEF = {"target": {"on": False, "v": 25000}, "stop": {"on": False, "v": 10000}, "leg": {"on": False, "v": 5000},
                 "near": {"on": False, "v": 0.5}, "trail": {"on": False, "v": 30}}
MONS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
_RX_KF = re.compile(r"^(?P<u>[A-Z0-9&\-]+?)(?P<yy>\d{2})(?:(?P<mon>JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)|"
                    r"(?P<m>[1-9OND])(?P<dd>\d{2}))(?:(?P<fut>FUT)|(?P<k>\d+(?:\.\d+)?)(?P<o>CE|PE))$")
_RX_SH = re.compile(r"^(?P<u>[A-Z0-9&\-]+?)(?P<dd>\d{2})(?P<mon>JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)"
                    r"(?P<yy>\d{2})(?:(?P<o>[CP])(?P<k>\d+(?:\.\d+)?)|(?P<fut>F))$")
_IDX_SPOT = {"NIFTY": "NIFTY", "BANKNIFTY": "BANKNIFTY", "SENSEX": "SENSEX"}
_SPOT_KITE = {"NIFTY": "NSE:NIFTY 50", "BANKNIFTY": "NSE:NIFTY BANK", "FINNIFTY": "NSE:NIFTY FIN SERVICE",
              "MIDCPNIFTY": "NSE:NIFTY MID SELECT", "SENSEX": "BSE:SENSEX", "BANKEX": "BSE:BANKEX"}
_SPOT_FY = {"NIFTY": "NSE:NIFTY50-INDEX", "BANKNIFTY": "NSE:NIFTYBANK-INDEX", "FINNIFTY": "NSE:FINNIFTY-INDEX",
            "MIDCPNIFTY": "NSE:MIDCPNIFTY-INDEX", "SENSEX": "BSE:SENSEX-INDEX", "BANKEX": "BSE:BANKEX-INDEX"}


def _f(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else 0.0
    except (TypeError, ValueError):
        return 0.0


def _i(v):
    return int(round(_f(v)))


def _last_wd(y, m, wd):
    d = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    while d.weekday() != wd:
        d -= timedelta(days=1)
    return d


def parse_instr(tsym, exch, broker):
    """-> und, typ (CE/PE/FUT/EQ), strike, exp (YYYY-MM-DD or ''), disp, sub."""
    s = str(tsym or "").upper().split(":")[-1].strip()
    ex = str(exch or "").upper()
    for suf in ("-EQ", "-BE", "-BZ", "-SM", "-ST"):
        if s.endswith(suf):
            return dict(und=s[:-len(suf)], typ="EQ", strike=None, exp="", disp=s[:-len(suf)], sub=ex or "NSE")
    m = (_RX_SH if broker == "shoonya" else _RX_KF).match(s)
    if not m:
        eq = ex in ("NSE", "BSE") and broker != "fyers" or broker == "fyers" and "-" not in s and not re.search(r"\d", s)
        return dict(und=s, typ="EQ" if eq else "OTH", strike=None, exp="", disp=s, sub=ex)
    g = m.groupdict()
    yy = 2000 + int(g["yy"])
    try:
        if g.get("mon") and g.get("dd"):                      # Shoonya: full date in the symbol
            exp = date(yy, MONS.index(g["mon"]) + 1, int(g["dd"]))
        elif g.get("mon"):                                    # monthly: last Tuesday (NSE) / Thursday (BSE)
            exp = _last_wd(yy, MONS.index(g["mon"]) + 1, 3 if ex in ("BFO", "BSE") else 1)
        else:                                                 # weekly: Y M DD
            exp = date(yy, {"O": 10, "N": 11, "D": 12}.get(g["m"]) or int(g["m"]), int(g["dd"]))
    except ValueError:
        exp = None
    typ = "FUT" if g.get("fut") else ("CE" if g["o"] in ("CE", "C") else "PE")
    k = float(g["k"]) if g.get("k") else None
    sub = f"{exp.day:02d} {MONS[exp.month - 1]}" if exp else ""
    disp = f"{g['u']} FUT" if typ == "FUT" else f"{g['u']} {k:g} {typ}"
    return dict(und=g["u"], typ=typ, strike=k, exp=exp.isoformat() if exp else "", disp=disp, sub=sub)


def broker_ready(b):
    try:
        load_cfg(b)
    except Exception:
        return False, False
    return True, bool(load_token(b))


def _prev_cache():
    d = ist_now().date().isoformat()
    if POS["prev_day"] != d:
        POS["prev"], POS["prev_day"] = {}, d
    return POS["prev"]


def _pos_row(b, exch, tsym, prd, qty, avg, ltp, prev, pnl, real, unreal, bq, sq, tok=""):
    info = parse_instr(tsym, exch, b)
    return dict(b=b, key=f"{b}|{exch}|{tsym}|{prd}", tsym=tsym, exch=exch, prd=prd, qty=qty, avg=round(avg, 2),
                ltp=round(ltp, 2), prev=round(prev, 2) if prev else None, pnl=round(pnl, 2), real=round(real, 2),
                unreal=round(unreal, 2), bq=bq, sq=sq, tok=str(tok or ""), **info)


# ---- Kite
def _kite_pos(st, want_m, want_h):
    src = KiteSource()
    src.tok = load_token("kite")
    lim = shared_limiter("kite_port", lambda: RateLimiter(3, window=1.0))
    if not POS["users"].get("kite"):
        POS["users"]["kite"] = str((src._req(lim, "/user/profile") or {}).get("user_id") or "")
    d = src._req(lim, "/portfolio/positions") or {}
    rows = []
    for p in d.get("net") or []:
        rows.append(_pos_row("kite", p.get("exchange"), p.get("tradingsymbol"), p.get("product"), _i(p.get("quantity")),
                             _f(p.get("average_price")), _f(p.get("last_price")), _f(p.get("close_price")), _f(p.get("pnl")),
                             _f(p.get("realised")), _f(p.get("unrealised")), _i(p.get("buy_quantity")),
                             _i(p.get("sell_quantity"))))
    st["positions"] = rows
    if want_m:
        e = (src._req(lim, "/user/margins") or {}).get("equity") or {}
        used = _f((e.get("utilised") or {}).get("debits"))
        avail = _f(e.get("net"))
        st["margin"], st["marg_at"] = {"used": round(used), "avail": round(avail), "total": round(used + avail)}, time.time()
    if want_h:
        hs = []
        for h in src._req(lim, "/portfolio/holdings") or []:
            q = _i(h.get("quantity")) + _i(h.get("t1_quantity"))
            ltp, prev = _f(h.get("last_price")), _f(h.get("close_price"))
            hs.append(dict(b="kite", sym=h.get("tradingsymbol"), exch=h.get("exchange"), qty=q, avg=_f(h.get("average_price")),
                           ltp=ltp, prev=prev or None, pnl=round(_f(h.get("pnl")), 2),
                           day=round((ltp - prev) * q, 2) if prev else None))
        st["holdings"], st["hold_at"] = hs, time.time()


# ---- FYERS
def _fy_get(src, path):
    lim = shared_limiter("fyers_trade", lambda: RateLimiter(3, 90))
    lim.wait()
    stc, r = http_json("GET", FY_API + path, headers=src._hdr())
    if not isinstance(r, dict):
        raise BrokerError(f"FYERS {path}: HTTP {stc}")
    if r.get("s") != "ok":
        msg = str(r.get("message") or r)
        if stc == 401 or r.get("code") in (-8, -15, -16, -17) or "token" in msg.lower() or "authenticate" in msg.lower():
            raise BrokerAuthError(f"FYERS token rejected ({msg}) - log in again")
        raise BrokerError(f"FYERS {path}: {msg}")
    return r


def _fy_prev(src, syms):
    pc = _prev_cache()
    miss = [x for x in dict.fromkeys(syms) if ("fyers", x) not in pc]
    for k in range(0, len(miss), 50):
        try:
            r = src._call("/quotes", {"symbols": ",".join(miss[k:k + 50])})
            for d in r.get("d") or []:
                v = d.get("v") or {}
                pc[("fyers", d.get("n") or v.get("symbol"))] = _f(v.get("prev_close_price")) or None
        except BrokerAuthError:
            raise
        except BrokerError:
            pass
        for x in miss[k:k + 50]:
            pc.setdefault(("fyers", x), None)


def _fyers_pos(st, want_m, want_h):
    src = FyersSource()
    src.tok = load_token("fyers")
    if not POS["users"].get("fyers"):
        POS["users"]["fyers"] = str((_fy_get(src, "/profile").get("data") or {}).get("fy_id") or "")
    r = _fy_get(src, "/positions")
    ps = r.get("netPositions") or []
    _fy_prev(src, [p.get("symbol") for p in ps if p.get("symbol")])
    pc, rows = _prev_cache(), []
    prdm = {"INTRADAY": "MIS", "MARGIN": "NRML", "CNC": "CNC", "CO": "CO", "BO": "BO", "MTF": "MTF"}
    for p in ps:
        sym = p.get("symbol") or ""
        rows.append(_pos_row("fyers", sym.split(":")[0], sym, prdm.get(p.get("productType"), p.get("productType") or ""),
                             _i(p.get("netQty")), _f(p.get("netAvg")) or _f(p.get("avgPrice")), _f(p.get("ltp")),
                             pc.get(("fyers", sym)), _f(p.get("pl")), _f(p.get("realized_profit")),
                             _f(p.get("unrealized_profit")), _i(p.get("buyQty")), _i(p.get("sellQty"))))
    st["positions"] = rows
    if want_m:
        lim = {str(x.get("title") or "").lower(): _f(x.get("equityAmount")) for x in _fy_get(src, "/funds").get("fund_limit") or []}
        total, used = lim.get("total balance", 0.0), lim.get("utilized amount", 0.0)
        avail = lim.get("available balance", total - used)
        st["margin"], st["marg_at"] = {"used": round(used), "avail": round(avail), "total": round(total or used + avail)}, time.time()
    if want_h:
        hl = _fy_get(src, "/holdings").get("holdings") or []
        _fy_prev(src, [h.get("symbol") for h in hl if h.get("symbol")])
        hs = []
        for h in hl:
            sym = h.get("symbol") or ""
            q, ltp, prev = _i(h.get("quantity")), _f(h.get("ltp")), pc.get(("fyers", sym))
            hs.append(dict(b="fyers", sym=parse_instr(sym, "NSE", "fyers")["und"], exch=sym.split(":")[0], qty=q,
                           avg=_f(h.get("costPrice")), ltp=ltp, prev=prev, pnl=round(_f(h.get("pl")), 2),
                           day=round((ltp - prev) * q, 2) if prev else None))
        st["holdings"], st["hold_at"] = hs, time.time()


# ---- Shoonya
def _sh_prev(src, pairs):
    pc = _prev_cache()
    for exch, tok in dict.fromkeys(pairs):
        if ("shoonya", exch, tok) in pc or not tok:
            continue
        try:
            q = src.quote(exch, tok)
            pc[("shoonya", exch, tok)] = (_f(q.get("c")) or None) if q else None
        except BrokerAuthError:
            raise
        except BrokerError:
            pc[("shoonya", exch, tok)] = None


def _shoonya_pos(st, want_m, want_h):
    src = ShoonyaSource()
    if not src.tok:
        raise BrokerAuthError("Shoonya login needed")
    POS["users"]["shoonya"] = src.uid
    ps = [p for p in _sh_rows(src._post("PositionBook", {"uid": src.uid, "actid": src.actid})) if p.get("stat", "Ok") == "Ok"]
    _sh_prev(src, [(p.get("exch"), p.get("token")) for p in ps])
    pc, rows = _prev_cache(), []
    prdm = {"I": "MIS", "M": "NRML", "C": "CNC", "H": "CO", "B": "BO", "F": "MTF"}
    for p in ps:
        real, unreal = _f(p.get("rpnl")), _f(p.get("urmtom"))
        rows.append(_pos_row("shoonya", p.get("exch"), p.get("tsym"), p.get("s_prdt_ali") or prdm.get(p.get("prd"), p.get("prd") or ""),
                             _i(p.get("netqty")), _f(p.get("netavgprc")) or _f(p.get("netupldprc")) or _f(p.get("upldprc")),
                             _f(p.get("lp")), pc.get(("shoonya", p.get("exch"), p.get("token"))), real + unreal, real, unreal,
                             _i(p.get("daybuyqty")) + _i(p.get("cfbuyqty")), _i(p.get("daysellqty")) + _i(p.get("cfsellqty")),
                             p.get("token")))
    st["positions"] = rows
    if want_m:
        r = src._post("Limits", {"uid": src.uid, "actid": src.actid})
        r = r if isinstance(r, dict) else {}
        total = _f(r.get("cash")) + _f(r.get("payin")) + _f(r.get("collateral"))
        used = _f(r.get("marginused"))
        st["margin"], st["marg_at"] = {"used": round(used), "avail": round(total - used), "total": round(total)}, time.time()
    if want_h:
        hs = []
        for h in _sh_rows(src._post("Holdings", {"uid": src.uid, "actid": src.actid, "prd": "C"})):
            et = (h.get("exch_tsym") or [{}])
            et = next((x for x in et if x.get("exch") == "NSE"), et[0])
            q = (_i(h.get("btstqty")) + _i(h.get("holdqty")) + _i(h.get("brkcolqty")) + _i(h.get("unplgdqty")) +
                 _i(h.get("benqty")) + max(_i(h.get("npoadqty")), _i(h.get("dpqty"))) - _i(h.get("usedqty")))
            if q <= 0:
                continue
            ltp, prev = 0.0, None
            try:
                qt = src.quote(et.get("exch"), et.get("token"))
                ltp, prev = (_f(qt.get("lp")), _f(qt.get("c")) or None) if qt else (0.0, None)
            except BrokerAuthError:
                raise
            except BrokerError:
                pass
            avg = _f(h.get("upldprc"))
            hs.append(dict(b="shoonya", sym=parse_instr(et.get("tsym"), "NSE", "shoonya")["und"], exch=et.get("exch"), qty=q,
                           avg=avg, ltp=ltp, prev=prev, pnl=round((ltp - avg) * q, 2) if ltp and avg else 0.0,
                           day=round((ltp - prev) * q, 2) if prev and ltp else None))
        st["holdings"], st["hold_at"] = hs, time.time()


POS_FETCH = {"kite": _kite_pos, "fyers": _fyers_pos, "shoonya": _shoonya_pos}


def pos_spots():
    """Spot of every option / future underlying (for 'how far is spot from my short strike')."""
    unds = sorted({r["und"] for st in POS["data"].values() for r in st.get("positions") or []
                   if r["typ"] in ("CE", "PE", "FUT") and r["qty"]})
    if not unds:
        return
    now = time.time()
    sp = POS["spot"]
    for it in IDX.get("items") or []:                       # live indices row (Kite, every 5 s)
        u = _IDX_SPOT.get(it.get("key"))
        if u and it.get("ltp"):
            sp[u] = it["ltp"]
    try:
        if load_token("kite"):
            src = KiteSource()
            src.tok = load_token("kite")
            keys = {(_SPOT_KITE.get(u) or f"NSE:{u}"): u for u in unds}
            d = src._req(src.qlim, "/quote/ltp", {"i": list(keys)}) or {}
            for k, v in d.items():
                if keys.get(k) and v.get("last_price"):
                    sp[keys[k]] = v["last_price"]
        elif load_token("fyers") and now - POS["spot_at"] > 15:
            src = FyersSource()
            src.tok = load_token("fyers")
            keys = {(_SPOT_FY.get(u) or f"NSE:{u}-EQ"): u for u in unds}
            r = src._call("/quotes", {"symbols": ",".join(keys)})
            for d in r.get("d") or []:
                v = d.get("v") or {}
                if keys.get(d.get("n")) and v.get("lp"):
                    sp[keys[d.get("n")]] = v["lp"]
        elif load_token("shoonya"):
            src = ShoonyaSource()
            for u in unds:
                exch, tok = SH_INDEX.get(u) or ("NSE", None)
                if not tok:
                    if not src.tokens:
                        src._load_master()
                    tok = src.tokens.get(u)
                q = src.quote(exch, tok) if tok else None
                if q and _f(q.get("lp")):
                    sp[u] = _f(q.get("lp"))
        POS["spot_at"] = now
    except Exception as e:
        log(f"positions: spot price - {e}")


def _curve_file(day):
    return OUT_DIR / "positions" / f"pnl_{day}.json"


def pos_curve_add(total):
    now = ist_now()
    day = now.date().isoformat()
    if POS["curve_day"] != day:
        try:
            POS["curve"] = json.loads(_curve_file(day).read_text(encoding="utf-8"))
        except Exception:
            POS["curve"] = []
        POS["curve_day"] = day
    if total is None or not market_open(now) or time.time() - POS["curve_at"] < 15:
        return
    POS["curve_at"] = time.time()
    t = (now.hour * 60 + now.minute - 555) * 60 + now.second          # seconds since 09:15
    POS["curve"].append([t, round(total)])
    if time.time() - POS["curve_saved"] > 60:
        try:
            _curve_file(day).parent.mkdir(parents=True, exist_ok=True)
            _curve_file(day).write_text(json.dumps(POS["curve"]), encoding="utf-8")
            POS["curve_saved"] = time.time()
        except Exception:
            pass


def pos_alerts():
    try:
        d = json.loads(_settings_file().read_text(encoding="utf-8"))
    except Exception:
        d = {}
    a = {k: dict(v, **((d.get("pos_alerts") or {}).get(k) or {})) for k, v in POS_ALERT_DEF.items()}
    return a, d.get("pos_leg_alerts") or {}


def pos_alerts_save(body):
    try:
        d = json.loads(_settings_file().read_text(encoding="utf-8"))
    except Exception:
        d = {}
    a, legs = pos_alerts()
    for k, v in (body.get("alerts") or {}).items():
        if k in a and isinstance(v, dict):
            if "on" in v:
                a[k]["on"] = bool(v["on"])
            if v.get("v") is not None:
                a[k]["v"] = abs(_f(v["v"]))
    for k, v in (body.get("legs") or {}).items():
        if isinstance(k, str) and len(k) < 120:
            if v in (None, "", 0):
                legs.pop(k, None)
            else:
                legs[k] = abs(_f(v))
    d.update(pos_alerts=a, pos_leg_alerts=legs)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _settings_file().write_text(json.dumps(d), encoding="utf-8")
    return a, legs


POS_EVERY = 5   # seconds between broker position fetches (market open or closed)


def pos_force(hold=False, timeout=8.0):
    """Main Refresh: fetch every ticked broker right now (positions + margin, holdings if shown) and wait for it."""
    t0 = time.time()
    POS["seen"] = t0
    use = tab_src("pos")
    want = [b for b in POS_BROKERS if b in use and all(broker_ready(b))]
    for b in want:
        st = POS["data"].setdefault(b, {})
        st["marg_at"] = 0
        if hold:
            st.pop("hold_at", None)
            POS["hseen"] = t0
        POS["force_" + b] = True
    if not POS["running"]:
        POS["running"] = True
        threading.Thread(target=pos_loop, daemon=True).start()
    POS["wake"].set()
    while time.time() - t0 < timeout:
        if all((POS["data"].get(b) or {}).get("at", 0) >= t0 for b in want):
            break
        time.sleep(0.15)


# ---- daily auto-save of positions (scanner_output/positions/day_<date>.json + days.json index)
POS_SNAP_EVERY = 60          # seconds between saves while the market is open


def _day_file(day):
    return OUT_DIR / "positions" / f"day_{day}.json"


def _days_index_file():
    return OUT_DIR / "positions" / "days.json"


def _read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, path)


def _logged_pos_brokers():
    use = tab_src("pos")
    return [b for b in POS_BROKERS if b in use and all(broker_ready(b))]


def pos_autosave_due():
    """True while today's positions still need saving: every minute in market hours, then once after the close."""
    n = ist_now()
    d = n.date()
    if not is_session(d) or n.time() < dtime(9, 15) or not _logged_pos_brokers():
        return False
    if market_open(n):
        return True
    return POS.get("snap_close") != d.isoformat()


def pos_snapshot():
    """Save today's positions (all brokers) to disk. Brokers that fail keep their last saved copy."""
    n = ist_now()
    d = n.date()
    day = d.isoformat()
    if not is_session(d) or n.time() < dtime(9, 15):
        return
    after_close = not market_open(n)
    closing = after_close and POS.get("snap_close") != day            # the final save of the day is still pending
    if not closing and time.time() - POS.get("snap_at", 0) < POS_SNAP_EVERY:
        return
    t915 = datetime.combine(d, dtime(9, 15), tzinfo=IST).timestamp()
    want = _logged_pos_brokers()
    fresh = {}
    for b in want:
        st = POS["data"].get(b) or {}
        if not st.get("ok") or st.get("at", 0) < t915:
            continue
        rows = [{k: v for k, v in r.items() if k != "tok"} for r in st.get("positions") or []]
        fresh[b] = dict(label=POS_LABEL[b], user=POS["users"].get(b) or "", saved=n.strftime("%H:%M:%S"),
                        pnl=round(sum(r["pnl"] for r in rows), 2), real=round(sum(r["real"] for r in rows), 2),
                        unreal=round(sum(r["unreal"] for r in rows), 2),
                        open=sum(1 for r in rows if r["qty"]), closed=sum(1 for r in rows if not r["qty"] and (r["bq"] or r["sq"])),
                        margin=st.get("margin"), rows=rows)
    if closing:
        if POS.get("snap_try_day") != day:
            POS["snap_try_day"], POS["snap_try_at"] = day, time.time()
        if (want and len(fresh) == len(want)) or time.time() - POS["snap_try_at"] > 300:
            POS["snap_close"] = day                       # final save done (or a broker kept failing for 5 min)
    if not fresh:
        return
    with POS["lock"]:
        old = _read_json(_day_file(day), {})
        brokers = dict(old.get("brokers") or {})
        brokers.update(fresh)
        rows = [r for x in brokers.values() for r in x.get("rows") or []]
        cv = POS["curve"] if POS.get("curve_day") == day else _read_json(_curve_file(day), [])
        summ = dict(date=day, saved=n.strftime("%H:%M:%S"), final=after_close,
                    pnl=round(sum(x["pnl"] for x in brokers.values()), 2), real=round(sum(x["real"] for x in brokers.values()), 2),
                    unreal=round(sum(x["unreal"] for x in brokers.values()), 2),
                    legs=sum(1 for r in rows if r["qty"] or r["bq"] or r["sq"]),
                    open=sum(x["open"] for x in brokers.values()), closed=sum(x["closed"] for x in brokers.values()),
                    high=max([p[1] for p in cv] or [None]) if cv else None, low=min(p[1] for p in cv) if cv else None,
                    brokers={b: dict(pnl=x["pnl"], real=x["real"], unreal=x["unreal"], user=x.get("user") or "", legs=x["open"] + x["closed"]) for b, x in brokers.items()})
        try:
            _write_json(_day_file(day), dict(summ, brokers=brokers))
            idx = _read_json(_days_index_file(), {})
            idx[day] = summ
            _write_json(_days_index_file(), idx)
            POS["snap_at"] = time.time()
        except Exception as e:
            log(f"positions auto-save failed: {type(e).__name__}: {e}")


def pos_days():
    """Every saved day, newest first. Days from before auto-save existed come from their P&L line only."""
    idx = _read_json(_days_index_file(), {})
    out = dict(idx)
    for f in (OUT_DIR / "positions").glob("pnl_*.json") if (OUT_DIR / "positions").exists() else []:
        day = f.stem[4:]
        if day in out:
            continue
        cv = _read_json(f, [])
        if cv:
            out[day] = dict(date=day, pnl=cv[-1][1], high=max(p[1] for p in cv), low=min(p[1] for p in cv), curve_only=True,
                            saved=f"{(555 + cv[-1][0] // 60) // 60}:{(555 + cv[-1][0] // 60) % 60:02d}")
    days = sorted(out.values(), key=lambda x: x["date"], reverse=True)
    return {"days": days, "today": ist_now().date().isoformat(), "folder": str(OUT_DIR / "positions")}


def pos_day(day):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day or ""):
        return {"error": "bad date"}
    d = _read_json(_day_file(day), None) or {"date": day, "brokers": {}, "curve_only": True}
    d["curve"] = POS["curve"] if POS.get("curve_day") == day else _read_json(_curve_file(day), [])
    return d


POS_CSV_COLS = ("date", "broker", "account", "symbol", "name", "expiry", "exchange", "product", "net_qty", "buy_qty", "sell_qty",
                "avg", "ltp", "pnl", "realised", "unrealised", "status")


def pos_csv(day):
    days = [x["date"] for x in pos_days()["days"]] if day == "all" else [day]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(POS_CSV_COLS)
    for dd in sorted(days):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", dd):
            continue
        snap = _read_json(_day_file(dd), {})
        for b, x in (snap.get("brokers") or {}).items():
            for r in x.get("rows") or []:
                if not (r["qty"] or r["bq"] or r["sq"]):
                    continue
                w.writerow([dd, POS_LABEL.get(b, b), x.get("user") or "", r.get("tsym"), f'{r.get("disp", "")} {r.get("sub", "")}'.strip(),
                            r.get("exp") or "", r.get("exch"), r.get("prd"), r["qty"], r["bq"], r["sq"], r["avg"], r["ltp"], r["pnl"],
                            r["real"], r["unreal"], "open at close" if r["qty"] else "closed"])
    return buf.getvalue()


def pos_cycle():
    now = time.time()
    a, legs = pos_alerts()
    alerts_on = any(v["on"] for v in a.values()) or bool(legs)
    active = now - POS["seen"] < 60 or (alerts_on and market_open())
    bg = pos_autosave_due()
    if not active and not bg:
        return False
    every = POS_EVERY if active else POS_SNAP_EVERY       # dashboard closed: still fetch once a minute for the daily save
    total, all_ok, any_in = 0.0, True, False
    use = tab_src("pos")
    for b in POS_BROKERS:
        st = POS["data"].setdefault(b, {})
        conf, li = broker_ready(b)
        if not (conf and li) or b not in use:
            st.update(ok=False, err="", positions=[], holdings=[], margin=None, at=0)
            continue
        any_in = True
        if now - st.get("at", 0) >= every or POS.pop("force_" + b, False):
            want_m = now - st.get("marg_at", 0) > 30
            want_h = now - POS["hseen"] < 120 and now - st.get("hold_at", 0) > 60
            try:
                POS_FETCH[b](st, want_m, want_h)
                st.update(ok=True, err="", at=time.time())
            except BrokerAuthError as e:
                st.update(ok=False, err=str(e), auth=True, at=time.time())
            except Exception as e:
                st.update(ok=False, err=f"{type(e).__name__}: {e}"[:220], at=time.time())
        if st.get("ok"):
            total += sum(r["pnl"] for r in st.get("positions") or [])
        else:
            all_ok = False
    if active:
        pos_spots()
    pos_curve_add(total if any_in and all_ok else None)
    try:
        pos_snapshot()
    except Exception as e:
        log(f"positions auto-save: {type(e).__name__}: {e}")
    return active


def pos_loop():
    while True:
        try:
            busy = pos_cycle()
        except Exception as e:
            log(f"positions: {type(e).__name__}: {e}")
            busy = False
        POS["wake"].wait(1.0 if busy else 3.0)
        POS["wake"].clear()


def pos_public(hold=False):
    now = time.time()
    POS["seen"] = now
    if hold:
        if now - POS["hseen"] > 120:
            for b in POS_BROKERS:
                (POS["data"].get(b) or {}).pop("hold_at", None)
        POS["hseen"] = now
        for b in POS_BROKERS:
            if not (POS["data"].get(b) or {}).get("hold_at"):
                POS["force_" + b] = True
                POS["wake"].set()
    if not POS["running"]:
        POS["running"] = True
        threading.Thread(target=pos_loop, daemon=True).start()
    if not any((POS["data"].get(b) or {}).get("at") for b in POS_BROKERS):
        POS["wake"].set()
    pos_curve_add(None)
    POS["use"] = tab_src("pos")
    out = {"time": ist_now().strftime("%H:%M:%S"), "market": "open" if market_open() else "closed", "brokers": {},
           "positions": [], "holdings": [], "spot": dict(POS["spot"]), "curve": POS["curve"][-1600:]}
    for b in POS_BROKERS:
        st = POS["data"].get(b) or {}
        conf, li = broker_ready(b)
        li = li and b in POS["use"]
        rows = st.get("positions") or [] if li else []
        out["brokers"][b] = dict(label=POS_LABEL[b], configured=conf, logged_in=li, off=b not in POS["use"], ok=bool(st.get("ok")) and li,
                                 err=st.get("err") or "", auth=bool(st.get("auth")) and not st.get("ok"),
                                 age=round(now - st["at"]) if st.get("at") else None, user=POS["users"].get(b) or "",
                                 pnl=round(sum(r["pnl"] for r in rows), 2), real=round(sum(r["real"] for r in rows), 2),
                                 unreal=round(sum(r["unreal"] for r in rows), 2),
                                 open=sum(1 for r in rows if r["qty"]), closed=sum(1 for r in rows if not r["qty"]),
                                 margin=st.get("margin") if li else None, hold_age=round(now - st["hold_at"]) if st.get("hold_at") else None)
        out["positions"] += rows
        if li:
            out["holdings"] += st.get("holdings") or []
    out["alerts"], out["legs"] = pos_alerts()
    return out


RADAR_SHIM_HEAD = r"""<style>
.srcchip{font-size:11.5px;padding:4px 10px;border-radius:14px;border:1px solid var(--line);color:var(--dim);cursor:pointer;white-space:nowrap}
.srcchip:hover{color:var(--txt);border-color:var(--blu)}
html.embedded header{padding:10px 18px}
html[data-theme=light]{--bg:#eef2f5;--panel:#ffffff;--panel2:#f6f8fa;--line:#e2e8ee;--txt:#0d1620;--dim:#6c7a89;color-scheme:light}
html[data-theme=light] header{background:linear-gradient(180deg,#ffffff,#eef2f5)}
html[data-theme=light] .reasons li,html[data-theme=light] .ref td{color:#334155}
html[data-theme=light] .b-bull,html[data-theme=light] .f-rec,html[data-theme=light] .lb-long{background:#e3f6ec;color:#0f8a5f}
html[data-theme=light] .b-bear,html[data-theme=light] .f-avoid,html[data-theme=light] .lb-short{background:#fdeef0;color:#c22f45}
html[data-theme=light] .b-neu,html[data-theme=light] .f-viable,html[data-theme=light] .lb-cover{background:#e6effc;color:#1f5fd1}
html[data-theme=light] .b-vol,html[data-theme=light] .f-caution,html[data-theme=light] .lb-unwind{background:#fbf0d6;color:#a2650f}
html[data-theme=light] table.legs td,html[data-theme=light] .ref td,html[data-theme=light] table.scr td{border-bottom-color:#e8edf2}
html[data-theme=light] .ref tr.hot{background:#e8f6ee}html[data-theme=light] table.scr tr:hover{background:#eef4fb}
html[data-theme=light] canvas.payoff{background:#f6f8fa}html[data-theme=light] .card.rec{border-color:#9bd5b2;box-shadow:none}
html[data-theme=light] footer,html[data-theme=light] .lb-none{color:#94a3b8}
html[data-theme=light] [style*="color:#93a5c9"]{color:#3b5b8c!important}html[data-theme=light] [style*="color:#b98b3c"]{color:#9a6a12!important}
html[data-theme=light] .needle{background:#0d1620;box-shadow:none}html[data-theme=light] .err{color:#c22f45}
html[data-theme=light] .spin{border-color:#0d162033;border-top-color:#0d1620}
</style>"""
RADAR_PAGE_B64 = (
    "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"
)

# ============================================================ OPTIONS RADAR tab (live option chain -> market view -> ranked strategies)
# Same engine as the standalone "Options Strategy Radar" (app.py), but the option chain comes from the data source picked
# on Settings -> "Data source for each tab": Kite, FYERS or the NSE website. Kite and FYERS also cover SENSEX / BANKEX.
# Educational tool only - never places orders.
RADAR_INDEX = {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50", "SENSEX", "BANKEX"}
RADAR_BSE = {"SENSEX", "BANKEX"}
RADAR_YAHOO = {"NIFTY": "^NSEI", "BANKNIFTY": "^NSEBANK", "FINNIFTY": "NIFTY_FIN_SERVICE.NS",
               "MIDCPNIFTY": "NIFTY_MID_SELECT.NS", "NIFTYNXT50": "^NSMIDCP", "SENSEX": "^BSESN", "BANKEX": "BSE-BANK.BO"}
RADAR_LOT_FALLBACK = {"NIFTY": 65, "BANKNIFTY": 30, "FINNIFTY": 60, "MIDCPNIFTY": 120, "NIFTYNXT50": 25, "SENSEX": 20,
                      "BANKEX": 30}
RADAR_KITE_SPOT = {"NIFTY": "NSE:NIFTY 50", "BANKNIFTY": "NSE:NIFTY BANK", "FINNIFTY": "NSE:NIFTY FIN SERVICE",
                   "MIDCPNIFTY": "NSE:NIFTY MID SELECT", "NIFTYNXT50": "NSE:NIFTY NEXT 50", "SENSEX": "BSE:SENSEX",
                   "BANKEX": "BSE:BANKEX"}
RADAR_KITE_IDX_TOK = {"NIFTY": 256265, "BANKNIFTY": 260105, "FINNIFTY": 257801, "MIDCPNIFTY": 288009,
                      "NIFTYNXT50": 270857, "SENSEX": 265, "BANKEX": 274441}
RADAR_FY_SPOT = {"NIFTY": "NSE:NIFTY50-INDEX", "BANKNIFTY": "NSE:NIFTYBANK-INDEX", "FINNIFTY": "NSE:FINNIFTY-INDEX",
                 "MIDCPNIFTY": "NSE:MIDCPNIFTY-INDEX", "NIFTYNXT50": "NSE:NIFTYNXT50-INDEX",
                 "SENSEX": "BSE:SENSEX-INDEX", "BANKEX": "BSE:BANKEX-INDEX"}
RADAR_SRC_LABEL = {"kite": "Kite", "fyers": "FYERS", "nse": "NSE website"}
RADAR_SCREENER = ["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "SENSEX",
                  "RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS", "SBIN",
                  "ITC", "LT", "AXISBANK", "KOTAKBANK", "BHARTIARTL", "MARUTI",
                  "HINDUNILVR", "ADANIENT", "SUNPHARMA", "BAJFINANCE"]
RADAR_R = 0.065
RADAR_SQRT2PI = math.sqrt(2 * math.pi)
RADAR_CACHE, RADAR_CLOCK = {}, threading.Lock()
RADAR_PREV = {}                                     # Kite: yesterday's OI per (symbol, expiry, day)
RADAR_ST = {"at": "", "err": "", "src": "", "sym": ""}
NSE_WEB = "https://www.nseindia.com"
NSE_WEB_HDR = {"User-Agent": UA, "Accept": "application/json, text/plain, */*", "Accept-Language": "en-US,en;q=0.9",
               "Referer": NSE_WEB + "/option-chain"}
_NSE_OP = {"op": None, "t": 0.0}
_NSE_OP_LOCK = threading.Lock()


def _rcached(key, ttl, fn):
    now = time.time()
    with RADAR_CLOCK:
        hit = RADAR_CACHE.get(key)
        if hit and now - hit[0] < ttl:
            return hit[1]
    val = fn()
    with RADAR_CLOCK:
        RADAR_CACHE[key] = (time.time(), val)
    return val


def _rtoday():
    return ist_now().date()


def _rx(d):
    return d.strftime("%d-%b-%Y")


def _rparse(s):
    return datetime.strptime(s, "%d-%b-%Y").date()


# ---------------------------------------------------------------- option maths
def radar_ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def radar_bs(S, K, t, v, typ):
    if t <= 0 or v <= 0:
        return max(S - K, 0.0) if typ == "CE" else max(K - S, 0.0)
    sq = math.sqrt(t)
    d1 = (math.log(S / K) + (RADAR_R + v * v / 2) * t) / (v * sq)
    d2 = d1 - v * sq
    if typ == "CE":
        return S * radar_ncdf(d1) - K * math.exp(-RADAR_R * t) * radar_ncdf(d2)
    return K * math.exp(-RADAR_R * t) * radar_ncdf(-d2) - S * radar_ncdf(-d1)


def radar_iv(price, S, K, t, typ):
    """Implied vol in % from an option price (bisection). 0 when the price has no time value."""
    if not price or price <= 0 or S <= 0 or K <= 0 or t <= 0:
        return 0.0
    if price <= max(S - K, 0.0) if typ == "CE" else price <= max(K - S, 0.0):
        return 0.0
    lo, hi = 0.005, 5.0
    if radar_bs(S, K, t, hi, typ) < price:
        return 0.0
    for _ in range(60):
        m = (lo + hi) / 2
        if radar_bs(S, K, t, m, typ) > price:
            hi = m
        else:
            lo = m
    return round((lo + hi) / 2 * 100, 2)


def _rmid(side):
    b, a = side.get("buyPrice1") or 0, side.get("sellPrice1") or 0
    if b > 0 and a > 0:
        return round((b + a) / 2, 2)
    return round(side.get("lastPrice") or max(b, a), 2)


def _rfill_iv(grid, S, t):
    for K, g in grid.items():
        for k, typ in (("ce", "CE"), ("pe", "PE")):
            side = g.get(k)
            if side and not side.get("impliedVolatility"):
                side["impliedVolatility"] = radar_iv(_rmid(side), S, float(K), t, typ)


def _ryears(exp):
    return max((exp - _rtoday()).days, 0.5) / 365.0


# ---------------------------------------------------------------- Kite
def _rkite():
    k = KiteSource()
    k.tok = load_token("kite")
    if not k.tok:
        raise BrokerAuthError("Kite is not logged in - log in on the Settings page, or pick another data source "
                              "for Options radar there")
    return k


def _rkite_fo(k):
    """NFO + BFO option contracts per underlying (downloaded once a day, ~10 s)."""
    def load():
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        f = CACHE_DIR / f"kite_fo_{_rtoday().isoformat()}.json"
        if f.exists():
            try:
                return json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                pass
        out = {}
        for ex in ("NFO", "BFO"):
            log(f"Options radar: downloading the Kite {ex} contract list ...")
            text = k._req(k.hlim, f"/instruments/{ex}")
            for r in csv.DictReader(io.StringIO(str(text))):
                it, nm = r.get("instrument_type"), (r.get("name") or "").strip('"')
                if it not in ("CE", "PE") or (ex == "BFO" and nm not in RADAR_BSE):
                    continue
                e = out.setdefault(nm, {"ex": ex, "lot": int(float(r.get("lot_size") or 0)), "opt": {}})
                if e["ex"] != ex:
                    continue
                e["opt"].setdefault(r["expiry"], []).append([float(r["strike"]), it, int(r["instrument_token"]),
                                                             r["tradingsymbol"]])
        f.write_text(json.dumps(out), encoding="utf-8")
        for old in CACHE_DIR.glob("kite_fo_*.json"):
            if old != f:
                old.unlink(missing_ok=True)
        return out
    return _rcached(("KFO", _rtoday().isoformat()), 12 * 3600, load)


def _rkite_prev_oi(k, key, toks):
    """Previous session's closing OI for the strikes near spot (Kite quotes have no OI change). Runs in the
    background the first time; the next refresh shows the OI change."""
    st = RADAR_PREV.get(key)
    if st is None:
        RADAR_PREV[key] = {"busy": True, "oi": {}}

        def run():
            out, to = {}, expected_session() - timedelta(days=1)
            frm = to - timedelta(days=10)
            for tok in toks:
                try:
                    d = k._req(k.hlim, f"/instruments/historical/{tok}/day",
                               {"from": f"{frm} 00:00:00", "to": f"{to} 23:59:59", "oi": 1})
                    c = (d or {}).get("candles") or []
                    if c and len(c[-1]) > 6:
                        out[tok] = c[-1][6]
                except BrokerAuthError:
                    break
                except Exception:
                    pass
            RADAR_PREV[key] = {"busy": False, "oi": out}
        threading.Thread(target=run, daemon=True).start()
        return None
    return None if st["busy"] else st["oi"]


def _rkite_chain(symbol, exp, prev=True):
    k = _rkite()
    e = _rkite_fo(k).get(symbol)
    if not e:
        raise RuntimeError(f"{symbol} has no options in the Kite NFO / BFO list (not an F&O symbol?)")
    today = _rtoday()
    dates = sorted(d for d in (date.fromisoformat(x) for x in e["opt"]) if d >= today)
    if not dates:
        raise RuntimeError(f"No live expiries for {symbol}")
    exp = exp if exp in dates else dates[0]
    skey = RADAR_KITE_SPOT.get(symbol, "NSE:" + symbol)
    sq = (k._req(k.qlim, "/quote/ohlc", {"i": [skey]}) or {}).get(skey) or {}
    spot = sq.get("last_price")
    if not spot:
        raise RuntimeError(f"Kite gave no price for {skey}")
    legs = e["opt"][exp.isoformat()]
    near = set(sorted({x[0] for x in legs}, key=lambda K: abs(K - spot))[:75])
    keys = {f'{e["ex"]}:{ts}': (K, typ, tok) for K, typ, tok, ts in legs if K in near}
    data = k._req(k.qlim, "/quote", {"i": list(keys)}) or {}
    grid = {}
    for key, (K, typ, tok) in keys.items():
        v = data.get(key) or {}
        dp = v.get("depth") or {}
        b = ((dp.get("buy") or [{}])[0] or {}).get("price") or 0
        a = ((dp.get("sell") or [{}])[0] or {}).get("price") or 0
        lp, cl = v.get("last_price") or 0, (v.get("ohlc") or {}).get("close") or 0
        grid.setdefault(K, {"ce": {}, "pe": {}})["ce" if typ == "CE" else "pe"] = {
            "openInterest": v.get("oi") or 0, "changeinOpenInterest": 0, "buyPrice1": b, "sellPrice1": a,
            "lastPrice": lp, "pChange": (lp / cl - 1) * 100 if cl else 0, "_tok": tok}
    _rfill_iv(grid, spot, _ryears(exp))
    note = ""
    if prev:
        n31 = sorted(grid, key=lambda K: abs(K - spot))[:31]
        toks = [s["_tok"] for K in n31 for s in grid[K].values() if s.get("_tok")]
        poi = _rkite_prev_oi(k, (symbol, exp.isoformat(), expected_session().isoformat()), toks)
        if poi is None:
            note = "OI change: reading yesterday's OI from Kite in the background - shown on the next refresh"
        else:
            for g in grid.values():
                for s in g.values():
                    if s.get("_tok") in poi and poi[s["_tok"]] is not None:
                        s["changeinOpenInterest"] = (s.get("openInterest") or 0) - poi[s["_tok"]]
    return {"dates": dates, "exp": exp, "spot": float(spot), "grid": grid, "lot": e.get("lot") or None,
            "ts": ist_now().strftime("%d-%b-%Y %H:%M:%S"), "note": note}


# ---------------------------------------------------------------- FYERS
def _rfyers():
    f = FyersSource()
    f.tok = load_token("fyers")
    if not f.tok:
        raise BrokerAuthError("FYERS is not logged in - log in on the Settings page, or pick another data source "
                              "for Options radar there")
    return f


def _rfyers_chain(symbol, exp, prev=True):
    f = _rfyers()
    fs = RADAR_FY_SPOT.get(symbol, f"NSE:{symbol}-EQ")

    def first():
        r = f._call("/options-chain-v3", {"symbol": fs, "strikecount": 1})
        if r.get("s") != "ok":
            raise RuntimeError(f"FYERS option chain for {symbol}: {r.get('message') or r.get('s')}")
        return r
    r0 = _rcached(("FYX", symbol, _rtoday().isoformat()), 1800, first)
    ts_of = {}
    for x in (r0.get("data") or {}).get("expiryData") or []:
        try:
            ts_of[datetime.strptime(str(x.get("date")), "%d-%m-%Y").date()] = x.get("expiry")
        except ValueError:
            pass
    dates = sorted(d for d in ts_of if d >= _rtoday())
    if not dates:
        raise RuntimeError(f"FYERS returned no expiries for {symbol}")
    exp = exp if exp in dates else dates[0]
    r = f._call("/options-chain-v3", {"symbol": fs, "strikecount": 30, "timestamp": ts_of[exp]})
    if r.get("s") != "ok":
        raise RuntimeError(f"FYERS option chain for {symbol}: {r.get('message') or r.get('s')}")
    rows = (r.get("data") or {}).get("optionsChain") or []
    spot = next((x.get("ltp") for x in rows if not x.get("option_type")), None)
    if not spot:
        raise RuntimeError(f"FYERS gave no spot price for {symbol}")
    grid = {}
    for x in rows:
        typ = x.get("option_type")
        if typ not in ("CE", "PE"):
            continue
        K = float(x.get("strike_price"))
        grid.setdefault(K, {"ce": {}, "pe": {}})["ce" if typ == "CE" else "pe"] = {
            "openInterest": x.get("oi") or 0, "changeinOpenInterest": x.get("oich") or 0,
            "buyPrice1": x.get("bid") or 0, "sellPrice1": x.get("ask") or 0, "lastPrice": x.get("ltp") or 0,
            "pChange": x.get("ltpchp") or 0}
    _rfill_iv(grid, float(spot), _ryears(exp))
    return {"dates": dates, "exp": exp, "spot": float(spot), "grid": grid, "lot": None,
            "ts": ist_now().strftime("%d-%b-%Y %H:%M:%S"), "note": ""}


# ---------------------------------------------------------------- NSE website (free, no login, no SENSEX)
def _nse_web(path, params=None):
    last = "no response"
    for attempt in range(3):
        with _NSE_OP_LOCK:
            if attempt or _NSE_OP["op"] is None or time.time() - _NSE_OP["t"] > 600:
                op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(),
                                                 urllib.request.HTTPSHandler(context=SSL_CTX))
                op.addheaders = list(NSE_WEB_HDR.items())
                for u in (NSE_WEB + "/", NSE_WEB + "/option-chain"):
                    try:
                        op.open(u, timeout=15).read()
                    except Exception:
                        pass
                _NSE_OP.update(op=op, t=time.time())
            op = _NSE_OP["op"]
        try:
            with op.open(NSE_WEB + path + ("?" + urlencode(params) if params else ""), timeout=20) as r:
                data = json.loads(r.read().decode("utf-8", "ignore") or "null")
            if data:
                return data
            last = "empty response (cookies rejected)"
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
        except ValueError:
            last = "non-JSON response (blocked or maintenance)"
        except Exception as e:
            last = str(e)
        time.sleep(0.7 * (attempt + 1))
    raise RuntimeError(f"NSE website unreachable: {last} - try again in a minute, or pick Kite / FYERS for Options "
                       f"radar in Settings")


def _rnse_chain(symbol, exp, prev=True):
    if symbol in RADAR_BSE:
        raise RuntimeError(f"{symbol} is a BSE index - the NSE website has no chain for it. Pick Kite or FYERS for "
                           f"Options radar in Settings → Data source for each tab")
    info = _rcached(("NEXP", symbol), 300, lambda: _nse_web("/api/option-chain-contract-info", {"symbol": symbol}))
    dates = sorted(_rparse(x) for x in info.get("expiryDates") or [])
    if not dates:
        raise RuntimeError(f"No expiry dates returned by NSE for {symbol} (not an F&O symbol?)")
    exp = exp if exp in dates else dates[0]
    rec = {}
    for kind in (["Indices"] if symbol in RADAR_INDEX else ["Equity", "equities"]):
        rec = _nse_web("/api/option-chain-v3", {"type": kind, "symbol": symbol, "expiry": _rx(exp)}).get("records", {})
        if rec.get("data"):
            break
    grid = {}
    for row in rec.get("data") or []:
        if row.get("strikePrice") is not None:
            grid[float(row["strikePrice"])] = {"ce": row.get("CE") or {}, "pe": row.get("PE") or {}}
    spot = rec.get("underlyingValue")
    if not spot:
        vals = [(r.get("CE") or {}).get("underlyingValue") or (r.get("PE") or {}).get("underlyingValue")
                for r in rec.get("data") or []]
        vals = [v for v in vals if v]
        spot = max(vals, key=vals.count) if vals else None
    if not spot:
        raise RuntimeError("Spot price missing from the NSE chain")
    return {"dates": dates, "exp": exp, "spot": float(spot), "grid": grid, "lot": None,
            "ts": rec.get("timestamp") or ist_now().strftime("%d-%b-%Y %H:%M:%S"), "note": ""}


RADAR_CHAIN = {"kite": _rkite_chain, "fyers": _rfyers_chain, "nse": _rnse_chain}


def radar_lot(symbol, src, hint=None):
    if hint:
        return hint

    def fetch():
        if load_token("kite"):
            try:
                e = _rkite_fo(_rkite()).get(symbol)
                if e and e.get("lot"):
                    return e["lot"]
            except Exception:
                pass
        if src == "fyers":
            try:
                for seg in ("NSE_FO", "BSE_FO"):
                    m = _rcached(("FYLOT", seg, _rtoday().isoformat()), 12 * 3600, lambda seg=seg: _fy_lots(seg))
                    if symbol in m:
                        return m[symbol]
            except Exception:
                pass
        if src == "nse":
            try:
                d = _nse_web("/api/quote-derivative", {"symbol": symbol})
                for st in d.get("stocks") or []:
                    lot = (st.get("marketDeptOrderBook") or {}).get("tradeInfo", {}).get("marketLot")
                    if lot and int(lot) > 0:
                        return int(lot)
            except Exception:
                pass
        return RADAR_LOT_FALLBACK.get(symbol)
    return _rcached(("LOT", symbol, src), 12 * 3600, fetch)


def _fy_lots(seg):
    st, text = http_json("GET", f"https://public.fyers.in/sym_details/{seg}.csv", timeout=60)
    out = {}
    for row in str(text).splitlines():
        c = row.split(",")
        if len(c) > 13 and c[13] and c[13] not in out:
            try:
                out[c[13]] = int(float(c[3]))
            except ValueError:
                pass
    return out


def radar_closes(symbol, src):
    """Daily closes before today (about 8 months) from the same source; Yahoo as the fallback."""
    def fetch():
        today = _rtoday()
        frm = today - timedelta(days=260)
        if src == "kite" and load_token("kite"):
            try:
                k = _rkite()
                tok = RADAR_KITE_IDX_TOK.get(symbol)
                if tok is None:
                    k._load_instruments()
                    tok = k.tokens.get(symbol)
                if tok:
                    d = k._req(k.hlim, f"/instruments/historical/{tok}/day",
                               {"from": f"{frm} 00:00:00", "to": f"{today} 23:59:59"})
                    c = [(pd.Timestamp(x[0]).date(), x[4]) for x in (d or {}).get("candles") or []]
                    c = [x[1] for x in c if x[0] < today]
                    if len(c) > 30:
                        return c, "Kite"
            except BrokerAuthError:
                raise
            except Exception as e:
                log(f"Options radar: Kite history for {symbol}: {e}")
        if src == "fyers" and load_token("fyers"):
            try:
                f = _rfyers()
                r = f._call("/history", {"symbol": RADAR_FY_SPOT.get(symbol, f"NSE:{symbol}-EQ"), "resolution": "D",
                                         "date_format": "1", "range_from": frm.isoformat(),
                                         "range_to": today.isoformat(), "cont_flag": "1"})
                c = [x[4] for x in r.get("candles") or [] if datetime.fromtimestamp(int(x[0]), IST).date() < today]
                if len(c) > 30:
                    return c, "FYERS"
            except BrokerAuthError:
                raise
            except Exception as e:
                log(f"Options radar: FYERS history for {symbol}: {e}")
        ys = RADAR_YAHOO.get(symbol) or f"{symbol}.NS"
        st, r = http_json("GET", f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(ys)}",
                          params={"range": "9mo", "interval": "1d"}, timeout=20)
        res = r["chart"]["result"][0]
        ts, cl = res.get("timestamp") or [], res["indicators"]["quote"][0]["close"]
        return [c for t, c in zip(ts, cl) if c is not None and datetime.fromtimestamp(t, IST).date() < today], "Yahoo"
    return _rcached(("CL", symbol, src, _rtoday().isoformat()), 3 * 3600, fetch)


# ---------------------------------------------------------------- indicators + payoff engine (same as app.py)
def _rema(vals, n):
    if len(vals) < n:
        return None
    k, e = 2 / (n + 1), sum(vals[:n]) / n
    for v in vals[n:]:
        e = v * k + e * (1 - k)
    return e


def _rrsi(vals, n=14):
    if len(vals) < n + 1:
        return None
    gains = losses = 0.0
    for i in range(1, n + 1):
        d = vals[i] - vals[i - 1]
        gains += max(d, 0)
        losses += max(-d, 0)
    ag, al = gains / n, losses / n
    for i in range(n + 1, len(vals)):
        d = vals[i] - vals[i - 1]
        ag = (ag * (n - 1) + max(d, 0)) / n
        al = (al * (n - 1) + max(-d, 0)) / n
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


def _rhv(vals, n=20):
    if len(vals) < n + 1:
        return None
    rets = [math.log(vals[i] / vals[i - 1]) for i in range(len(vals) - n, len(vals))]
    m = sum(rets) / n
    return math.sqrt(sum((r - m) ** 2 for r in rets) / (n - 1) * 252) * 100


def _rgreeks(spot, strike, t, vol, typ):
    if typ == "STK":
        return {"delta": 1.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0}
    if t <= 0 or vol <= 0 or spot <= 0 or strike <= 0:
        itm = spot > strike if typ == "CE" else spot < strike
        return {"delta": (1.0 if typ == "CE" else -1.0) if itm else 0.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0}
    v, sq = vol / 100.0, math.sqrt(t)
    d1 = (math.log(spot / strike) + (RADAR_R + v * v / 2) * t) / (v * sq)
    d2 = d1 - v * sq
    pdf1 = math.exp(-d1 * d1 / 2) / RADAR_SQRT2PI
    gamma, vega, disc = pdf1 / (spot * v * sq), spot * pdf1 * sq / 100.0, math.exp(-RADAR_R * t)
    if typ == "CE":
        delta = radar_ncdf(d1)
        theta = (-spot * pdf1 * v / (2 * sq) - RADAR_R * strike * disc * radar_ncdf(d2)) / 365
    else:
        delta = radar_ncdf(d1) - 1
        theta = (-spot * pdf1 * v / (2 * sq) + RADAR_R * strike * disc * radar_ncdf(-d2)) / 365
    return {"delta": delta, "gamma": gamma, "theta": theta, "vega": vega}


def _rmake_cdf(s, iv_pct, t):
    sig = (iv_pct or 0) / 100.0
    sd = sig * math.sqrt(t)

    def cdf(k):
        if k <= 0:
            return 0.0
        if math.isinf(k):
            return 1.0
        if sd <= 0:
            return 1.0 if s < k else 0.0
        return radar_ncdf((math.log(k / s) - (RADAR_R - sig * sig / 2) * t) / sd)
    return cdf


def _rbuild_label(oi, chg, pct):
    if abs(chg) < max(0.02 * oi, 100):
        return "—"
    if chg > 0:
        return "Long Buildup" if pct >= 0 else "Short Buildup"
    return "Short Covering" if pct >= 0 else "Long Unwinding"


def _rask(side):
    return side.get("sellPrice1") or side.get("lastPrice") or _rmid(side)


def _rbid(side):
    return side.get("buyPrice1") or side.get("lastPrice") or _rmid(side)


def _rleg_value(l, S):
    if l["type"] == "CE":
        return max(S - l["strike"], 0.0)
    if l["type"] == "PE":
        return max(l["strike"] - S, 0.0)
    return S


def _rpnl_at(legs, S):
    return sum((1 if l["action"] == "BUY" else -1) * (_rleg_value(l, S) - l["price"]) for l in legs)


def _rpayoff_stats(legs, s, cdf):
    xs = sorted({0.0, s * 3.0} | {float(l["strike"]) for l in legs})
    ys = [_rpnl_at(legs, x) for x in xs]
    slope = sum((1 if l["action"] == "BUY" else -1) for l in legs if l["type"] in ("CE", "STK"))
    roots = []
    for i in range(len(xs) - 1):
        x0, y0, x1, y1 = xs[i], ys[i], xs[i + 1], ys[i + 1]
        if y0 == 0 and x0 > 0:
            roots.append(x0)
        elif y0 * y1 < 0:
            roots.append(x0 + (x1 - x0) * (-y0) / (y1 - y0))
    if ys[-1] == 0:
        roots.append(xs[-1])
    elif slope and ys[-1] * slope < 0:
        roots.append(xs[-1] - ys[-1] / slope)
    roots = sorted(set(round(r, 4) for r in roots))
    pts, pop = [0.0] + roots + [math.inf], 0.0
    for a, b in zip(pts, pts[1:]):
        m = (a + b) / 2 if not math.isinf(b) else max(a * 1.5, s * 2) + 1
        if _rpnl_at(legs, m) > 0:
            pop += cdf(b) - cdf(a)
    return {"maxProfit": None if slope > 0 else round(max(ys), 2), "maxProfitNote": "Unlimited" if slope > 0 else None,
            "maxLoss": None if slope < 0 else round(max(-min(ys), 0), 2), "maxLossNote": "Unlimited" if slope < 0 else None,
            "breakevens": [round(r, 2) for r in roots], "pop": max(0, min(100, round(pop * 100)))}


def _rmonthly(dates):
    by_month = {}
    for dt in dates:
        key = (dt.year, dt.month)
        by_month[key] = max(by_month.get(key, dt), dt)
    for m in sorted(by_month.values()):
        if (m - _rtoday()).days >= 6:
            return m
    return None


def _rnum(k):
    return int(k) if float(k).is_integer() else k


# ---------------------------------------------------------------- analysis (same rules as app.py)
def radar_analyze(symbol, expiry=None, lite=False, src=None):
    src = src or tab_src("radar")
    get_chain = RADAR_CHAIN[src]
    errs = []
    exp_d = None
    if expiry:
        try:
            exp_d = _rparse(expiry)
        except ValueError:
            exp_d = None
    ch = get_chain(symbol, exp_d, prev=not lite)
    if ch.get("note"):
        errs.append(ch["note"])
    dates, near_d = ch["dates"], ch["exp"]
    near = _rx(near_d)
    dte = max((near_d - _rtoday()).days, 0)
    t_years = max(dte, 0.5) / 365.0
    grid = {_rnum(k): v for k, v in ch["grid"].items()
            if (v.get("ce") or {}).get("lastPrice") or (v.get("pe") or {}).get("lastPrice")
            or (v.get("ce") or {}).get("openInterest") or (v.get("pe") or {}).get("openInterest")}
    strikes = sorted(grid)
    if not strikes:
        raise RuntimeError("Empty option chain")
    s = float(ch["spot"])

    def pick(cands, target):
        cands = list(cands) or strikes
        return min(cands, key=lambda k: abs(k - target))

    def avg_iv(g, k):
        ivs = [x for x in (g[k]["ce"].get("impliedVolatility"), g[k]["pe"].get("impliedVolatility")) if x]
        return round(sum(ivs) / len(ivs), 2) if ivs else None

    atm = pick(strikes, s)
    atm_iv = avg_iv(grid, atm)
    term_iv = None
    mo = _rmonthly(dates)
    if not lite and mo and mo != near_d:
        try:
            gm = get_chain(symbol, mo, prev=False)["grid"]
            gm = {_rnum(k): v for k, v in gm.items()}
            if gm:
                term_iv = avg_iv(gm, min(gm, key=lambda k: abs(k - s)))
        except Exception as e:
            errs.append(f"term structure: {e}")

    tot_ce = sum(g["ce"].get("openInterest", 0) or 0 for g in grid.values())
    tot_pe = sum(g["pe"].get("openInterest", 0) or 0 for g in grid.values())
    pcr = round(tot_pe / tot_ce, 3) if tot_ce else None
    ch_ce = sum(g["ce"].get("changeinOpenInterest", 0) or 0 for g in grid.values())
    ch_pe = sum(g["pe"].get("changeinOpenInterest", 0) or 0 for g in grid.values())
    pcr_chg = round(ch_pe / ch_ce, 2) if ch_ce > 0 else None

    def pe_oi(k):
        return grid[k]["pe"].get("openInterest", 0) or 0

    def ce_oi(k):
        return grid[k]["ce"].get("openInterest", 0) or 0
    sup, res = max(strikes, key=pe_oi), max(strikes, key=ce_oi)
    lower, upper = [k for k in strikes if k < sup], [k for k in strikes if k > res]
    sup2 = max(lower, key=pe_oi) if lower else None
    res2 = max(upper, key=ce_oi) if upper else None
    straddle_ask = float(_rask(grid[atm]["ce"]) or 0) + float(_rask(grid[atm]["pe"]) or 0)
    em_frac = straddle_ask / s if s else 0
    em_pts = em_frac * s

    trend, hv20, hsrc = {"available": False}, None, ""
    try:
        closes, hsrc = radar_closes(symbol, src)
        prev_close = closes[-1] if closes else s
        live = list(closes) + [s]
        e20, e50, r14 = _rema(live, 20), _rema(live, 50), _rrsi(live)
        hv20 = _rhv(live)
        trend = {"available": True, "close": round(s, 2), "ema20": round(e20, 2) if e20 else None,
                 "ema50": round(e50, 2) if e50 else None, "rsi14": round(r14, 1) if r14 is not None else None,
                 "chg1d": round((s / prev_close - 1) * 100, 2)}
    except Exception as e:
        errs.append(f"trend history: {e}")

    dir_score, why = 0.0, []
    if pcr is not None:
        if pcr >= 1.30: dir_score += 2; why.append(f"PCR {pcr}: put writers dominate (bullish bias)")  # noqa: E701,E702
        elif pcr >= 1.10: dir_score += 1; why.append(f"PCR {pcr}: mildly bullish positioning")  # noqa: E701,E702
        elif pcr <= 0.70: dir_score -= 2; why.append(f"PCR {pcr}: call writers dominate (bearish bias)")  # noqa: E701,E702
        elif pcr <= 0.90: dir_score -= 1; why.append(f"PCR {pcr}: mildly bearish positioning")  # noqa: E701,E702
    if res > sup:
        pos = (s - sup) / (res - sup)
        if pos > 0.82: dir_score -= 1; why.append(f"spot near {res:,} call-wall resistance")  # noqa: E701,E702
        elif pos < 0.18: dir_score += 1; why.append(f"spot near {sup:,} put-wall support")  # noqa: E701,E702
    else:
        why.append(f"call wall {res:,} sits at/below put wall {sup:,}: squeezed, breakout-prone")
    if trend["available"]:
        px, e20, e50 = trend["close"], trend["ema20"], trend["ema50"]
        if e20 and e50:
            if px > e20 > e50: dir_score += 2; why.append("price above 20/50 EMA - uptrend intact")  # noqa: E701,E702
            elif px < e20 < e50: dir_score -= 2; why.append("price below 20/50 EMA - downtrend intact")  # noqa: E701,E702
            elif px > e50: dir_score += 1; why.append("price holding above 50 EMA")  # noqa: E701,E702
            elif px < e50: dir_score -= 1; why.append("price below 50 EMA")  # noqa: E701,E702
        r = trend["rsi14"]
        if r is not None:
            if r >= 68: dir_score -= 0.5; why.append(f"RSI {r}: overbought, chase risk")  # noqa: E701,E702
            elif r >= 55: dir_score += 0.5; why.append(f"RSI {r}: positive momentum")  # noqa: E701,E702
            elif r <= 32: dir_score += 0.5; why.append(f"RSI {r}: oversold, fresh shorts risky")  # noqa: E701,E702
            elif r <= 45: dir_score -= 0.5; why.append(f"RSI {r}: weak momentum")  # noqa: E701,E702
        c1d = trend["chg1d"]
        if c1d <= -1.0: dir_score -= 1.5; why.append(f"today {c1d}%: sharp sell-off")  # noqa: E701,E702
        elif c1d <= -0.4: dir_score -= 1.0; why.append(f"today {c1d}%: soft session")  # noqa: E701,E702
        elif c1d >= 1.0: dir_score += 1.5; why.append(f"today +{c1d}%: strong buying")  # noqa: E701,E702
        elif c1d >= 0.4: dir_score += 1.0; why.append(f"today +{c1d}%: firm session")  # noqa: E701,E702

    iv_low = iv_high = False
    iv_hv, tag = None, ""
    if atm_iv:
        if hv20:
            iv_hv = round(atm_iv / hv20, 2)
            iv_high, iv_low = iv_hv > 1.25, iv_hv < 0.9
            tag = f"ATM IV {atm_iv} vs 20d realised {hv20:.1f} ({iv_hv}x)"
        else:
            hi, lo = (16.5, 12.5) if symbol in RADAR_INDEX else (38, 22)
            iv_high, iv_low = atm_iv > hi, atm_iv < lo
            tag = f"ATM IV {atm_iv}"
    vol_score, event = 0.0, False
    if iv_high:
        vol_score += 1.5
        why.append(f"{tag}: premiums rich - selling regime")
    if iv_low:
        vol_score -= 1.0
        why.append(f"{tag}: premiums cheap - buying regime")
    if term_iv and atm_iv and atm_iv > term_iv * 1.12:
        event, vol_score = True, vol_score + 1.5
        why.append(f"weekly IV {atm_iv} vs monthly {term_iv}: expiry/event risk priced in")
    if dte <= 1:
        event = True
        why.append(f"{dte} day(s) to expiry: gamma risk zone")
    if pcr_chg is not None and pcr_chg > 2:
        vol_score += 0.5
        why.append("heavy fresh put-OI added today vs calls")

    dir_norm = max(min(dir_score / 4.5, 1.0), -1.0)
    if iv_low and abs(dir_score) <= 1.5:
        view = "volatile"
        view_label = "Cheap options + range - breakout candidate" if event else "Low IV / neutral - long-vol is cheap"
    elif dir_score >= 1.8:
        view, view_label = "bullish", "Bullish"
    elif dir_score <= -1.8:
        view, view_label = "bearish", "Bearish"
    elif iv_high:
        view, view_label = "neutral", "Range-bound with rich premiums"
    elif dir_score > 0.4:
        view, view_label = "bullish", "Mildly bullish"
    elif dir_score < -0.4:
        view, view_label = "bearish", "Mildly bearish"
    else:
        view, view_label = "neutral", "Neutral / mixed signals"
    confidence = (round(min(max(vol_score, 0) / 3.0 + 0.2, 1.0) * 100) if view == "volatile"
                  else round(min(abs(dir_score) / 4.5, 1.0) * 100))

    near_strikes = [k for k in strikes if abs(k - s) <= s * 0.03] or strikes
    step = min((b - a for a, b in zip(near_strikes, near_strikes[1:]) if b > a), default=50) or 50
    off = max(step, round(s * 0.0075 / step) * step)
    wing = max(step, round(em_pts * 0.6 / step) * step)
    cdf = _rmake_cdf(s, atm_iv, t_years)

    def oleg(k, typ, action):
        side = grid[k]["ce" if typ == "CE" else "pe"]
        px = _rask(side) if action == "BUY" else _rbid(side)
        return {"action": action, "type": typ, "strike": k, "price": round(float(px or 0), 2),
                "oi": side.get("openInterest", 0), "iv": round(side.get("impliedVolatility", 0) or 0, 2)}

    def sleg(action="BUY"):
        return {"action": action, "type": "STK", "strike": round(s, 2), "price": round(s, 2), "oi": None, "iv": None}

    strats = []

    def add(key, name, group, legs, why_txt):
        net = sum((-1 if l["action"] == "BUY" else 1) * l["price"] for l in legs if l["type"] != "STK")
        st = {"key": key, "name": name, "group": group, "why": why_txt, "legs": legs,
              "unit": "CREDIT" if net > 0 else "DEBIT", "net": round(abs(net), 2),
              "has_stock": any(l["type"] == "STK" for l in legs)}
        g = {"delta": 0.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0}
        for l in legs:
            gl = _rgreeks(s, l["strike"], t_years, l["iv"] or atm_iv or 0, l["type"])
            sign = 1 if l["action"] == "BUY" else -1
            for k2 in g:
                g[k2] += sign * gl[k2]
        st["greeks"] = {"delta": round(g["delta"], 3), "gamma": round(g["gamma"], 5),
                        "theta": round(g["theta"], 2), "vega": round(g["vega"], 2)}
        st.update(_rpayoff_stats(legs, s, cdf))
        if st["maxLoss"] and st["maxProfit"] is not None:
            st["rr"] = round(st["maxProfit"] / st["maxLoss"], 2) if st["maxLoss"] > 0 else None
        strats.append(st)

    def above(k0):
        return [k for k in strikes if k > k0]

    def below(k0):
        return [k for k in strikes if k < k0]

    def use_wall(w):
        return abs(w - s) <= max(3 * em_pts, 2 * step)

    c2 = pick(above(atm), atm + off)
    add("bull_call_spread", "Bull Call Spread", "bullish", [oleg(atm, "CE", "BUY"), oleg(c2, "CE", "SELL")],
        "Capped-risk uptrend play: buy ATM CE, sell OTM CE. Short leg cuts the IV cost")
    bp_s = sup if sup < s and use_wall(sup) else pick(below(s), s - wing)
    bp_l = pick(below(bp_s), bp_s - off)
    add("bull_put_spread", "Bull Put Spread", "bullish", [oleg(bp_l, "PE", "BUY"), oleg(bp_s, "PE", "SELL")],
        f"Credit with defined risk: sell {bp_s:,} PE" + (" at the put-OI wall" if bp_s == sup else "") +
        ", buy lower PE. Wins if spot stays above the short strike")
    add("long_call", "Long Call", "bullish", [oleg(atm, "CE", "BUY")],
        "Unlimited upside on a strong thrust; IV is cheap" if iv_low else
        "Full theta/IV burden - only for a sharp directional thrust, book on spikes")
    add("covered_call", "Covered Call", "bullish",
        [sleg(), oleg(pick([k for k in strikes if k >= s + off], s + off), "CE", "SELL")],
        "Income on holdings: own the underlying (stock/futures), sell OTM CE; caps upside at sold strike")
    p2 = pick(below(atm), atm - off)
    add("bear_put_spread", "Bear Put Spread", "bearish", [oleg(atm, "PE", "BUY"), oleg(p2, "PE", "SELL")],
        "Defined-risk downside: buy ATM PE, sell lower OTM PE to cut premium")
    q1 = res if res > s and use_wall(res) else pick(above(s), s + wing)
    q2 = pick(above(q1), q1 + off)
    add("bear_call_spread", "Bear Call Spread", "bearish", [oleg(q1, "CE", "SELL"), oleg(q2, "CE", "BUY")],
        f"Credit with defined risk: sell {q1:,} CE" + (" at the call-OI wall" if q1 == res else "") +
        ", buy higher CE to cap risk. Wins if spot stays below the short strike")
    add("protective_put", "Protective Put", "bearish", [sleg(), oleg(pick(below(s), s - wing), "PE", "BUY")],
        "Insurance on holdings: own the underlying, buy OTM PE to cap the drawdown")
    n_pe = pick([k for k in strikes if k <= s], s - wing)
    n_pe_w = pick(below(n_pe), n_pe - off)
    n_ce = pick([k for k in strikes if k >= s], s + wing)
    n_ce_w = pick(above(n_ce), n_ce + off)
    add("iron_condor", "Iron Condor", "neutral",
        [oleg(n_pe_w, "PE", "BUY"), oleg(n_pe, "PE", "SELL"), oleg(n_ce, "CE", "SELL"), oleg(n_ce_w, "CE", "BUY")],
        f"Rent the {n_pe:,}-{n_ce:,} range; wings cap loss. Classic when IV is rich and trend is flat")
    add("short_strangle", "Short Strangle", "neutral", [oleg(n_pe, "PE", "SELL"), oleg(n_ce, "CE", "SELL")],
        "Bigger credit, UNDEFINED risk both sides - hard stop-loss mandatory, high margin")
    add("iron_butterfly", "Iron Butterfly", "neutral",
        [oleg(pick(below(atm), atm - off), "PE", "BUY"), oleg(atm, "PE", "SELL"),
         oleg(atm, "CE", "SELL"), oleg(pick(above(atm), atm + off), "CE", "BUY")],
        "Densest credit around ATM when IV is high; narrow profit zone, defined risk")
    add("short_straddle", "Short Straddle", "neutral", [oleg(atm, "CE", "SELL"), oleg(atm, "PE", "SELL")],
        "Highest credit and highest risk. Experienced traders only, strict stops")
    add("long_straddle", "Long Straddle", "volatile", [oleg(atm, "CE", "BUY"), oleg(atm, "PE", "BUY")],
        "Own the move: profits if spot leaves the ATM +/- premium zone. Buy when IV is low")
    add("long_strangle", "Long Strangle", "volatile",
        [oleg(pick(below(s), s - wing), "PE", "BUY"), oleg(pick(above(s), s + wing), "CE", "BUY")],
        "Cheaper than a straddle: OTM both sides, needs a bigger move")

    sellable = not iv_low
    order = {"recommended": 0, "viable": 1, "caution": 2, "avoid": 3}
    primary = view
    secondary = "neutral" if view in ("bullish", "bearish") else primary

    def suit(st):
        k = st["key"]
        if st["group"] == primary:
            if k in ("short_straddle", "short_strangle") and not sellable:
                return "caution", "IV too thin for naked selling"
            if k in ("long_call", "long_straddle", "long_strangle") and iv_high:
                return "caution", "Buying expensive IV - prefer spreads"
            if k in ("bull_put_spread", "bear_call_spread") and iv_low:
                return "viable", "Fits direction, but credit is thin with cheap IV"
            if st["has_stock"]:
                return "viable", "Fits only if you already hold the underlying"
            return "recommended", f"Direct fit for the {view_label.lower()} read"
        if st["group"] == secondary:
            if k in ("short_straddle", "short_strangle") and not sellable:
                return "caution", "Premium too cheap to sell naked"
            return "viable", "Premium-selling backup if direction stalls"
        opposite = {"bullish": "bearish", "bearish": "bullish"}.get(view)
        if opposite and st["group"] == opposite:
            if st["key"] == "protective_put":
                return "viable", "Hedge for existing longs"
            return "avoid", "Contrarian to current market read"
        if view == "volatile" and st["group"] == "neutral":
            return "avoid", "Selling premium into an expected expansion"
        return "viable", "Hedge / secondary fit"

    for st in strats:
        st["fit"], st["fit_note"] = suit(st)
    strats.sort(key=lambda x: (order[x["fit"]], 0 if x["group"] == primary else 1 if x["group"] == secondary else 2,
                               -(x.get("pop") or 0)))

    oi_view = []
    for k in sorted(sorted(strikes, key=lambda k: abs(k - s))[:31]):
        ce, pe = grid[k]["ce"], grid[k]["pe"]
        oi_view.append({"strike": k, "ce_oi": ce.get("openInterest", 0) or 0, "pe_oi": pe.get("openInterest", 0) or 0,
                        "ce_chg": ce.get("changeinOpenInterest", 0) or 0, "pe_chg": pe.get("changeinOpenInterest", 0) or 0,
                        "ce_lab": _rbuild_label(ce.get("openInterest", 0) or 0, ce.get("changeinOpenInterest", 0) or 0,
                                                ce.get("pChange", ce.get("PChange", 0)) or 0),
                        "pe_lab": _rbuild_label(pe.get("openInterest", 0) or 0, pe.get("changeinOpenInterest", 0) or 0,
                                                pe.get("pChange", pe.get("PChange", 0)) or 0)})
    return {
        "symbol": symbol, "spot": round(s, 2), "expiry": near, "dte": dte,
        "expiry_dates": [_rx(d) for d in dates[:12]], "timestamp": ch.get("ts"),
        "pcr": pcr, "pcr_chg": pcr_chg, "tot_ce_oi": tot_ce, "tot_pe_oi": tot_pe,
        "support": sup, "support2": sup2, "resistance": res, "resistance2": res2,
        "atm": atm, "atm_iv": atm_iv, "term_iv": term_iv, "hv20": round(hv20, 2) if hv20 else None, "iv_hv": iv_hv,
        "straddle_pts": round(straddle_ask, 2), "em_pct": round(em_frac * 100, 2),
        "trend": trend, "view": view, "view_label": view_label,
        "dir_score": round(dir_score, 2), "dir_norm": round(dir_norm, 3),
        "vol_score": round(vol_score, 2), "event": event, "confidence": confidence, "reasons": why,
        "lot": radar_lot(symbol, src, ch.get("lot")), "step": step,
        "strategies": strats, "oi_view": oi_view, "errors": errs,
        "all_prices": [[k, _rmid(grid[k]["ce"]), _rmid(grid[k]["pe"])] for k in strikes],
        "source": src, "source_label": RADAR_SRC_LABEL.get(src, src) + (f" · history {hsrc}" if hsrc else ""),
    }


def radar_api_analyze(q):
    symbol = ((q.get("symbol") or ["NIFTY"])[0] or "NIFTY").upper().strip()
    expiry = ((q.get("expiry") or [""])[0] or "").strip() or None
    force = (q.get("force") or [""])[0] == "1"
    src = tab_src("radar")
    ckey = ("AN", symbol, expiry, src)
    with RADAR_CLOCK:
        hit = RADAR_CACHE.get(ckey)
    if hit and not force and time.time() - hit[0] < 60:
        return hit[1]
    try:
        out = radar_analyze(symbol, expiry, src=src)
        out["ok"] = True
        RADAR_ST.update(at=ist_now().strftime("%H:%M:%S"), err="", src=src, sym=symbol)
    except Exception as e:
        msg = str(e)
        RADAR_ST.update(at=ist_now().strftime("%H:%M:%S"), err=msg, src=src, sym=symbol)
        return {"ok": False, "symbol": symbol, "error": msg, "source": src,
                "need_login": isinstance(e, BrokerAuthError), "source_label": RADAR_SRC_LABEL.get(src, src)}
    with RADAR_CLOCK:
        RADAR_CACHE[ckey] = (time.time(), out)
    return out


RADAR_SCR_LOCK = threading.Lock()


def radar_api_screener(q):
    force = (q.get("force") or [""])[0] == "1"
    src = tab_src("radar")
    with RADAR_CLOCK:
        hit = RADAR_CACHE.get(("SCREENER", src))
    if hit and not force and time.time() - hit[0] < 300:
        return hit[1]
    with RADAR_SCR_LOCK:
        rows, errors = [], []
        for sym in RADAR_SCREENER:
            if src == "nse" and sym in RADAR_BSE:
                continue
            try:
                d = radar_analyze(sym, lite=True, src=src)
                top = next((x for x in d["strategies"] if x["fit"] == "recommended"), d["strategies"][0])
                rows.append({"symbol": sym, "spot": d["spot"], "view": d["view"], "view_label": d["view_label"],
                             "conf": d["confidence"], "pcr": d["pcr"], "atm_iv": d["atm_iv"], "iv_hv": d["iv_hv"],
                             "em_pct": d["em_pct"], "dte": d["dte"], "support": d["support"],
                             "resistance": d["resistance"], "top_strategy": top["name"], "top_pop": top.get("pop"),
                             "event": d["event"]})
            except BrokerAuthError as e:
                return {"ok": False, "error": str(e), "need_login": True}
            except Exception as e:
                errors.append(f"{sym}: {e}")
            if src == "nse":
                time.sleep(0.3)
        rows.sort(key=lambda r: -r["conf"])
        out = {"ok": True, "rows": rows, "errors": errors, "source": src,
               "generated": ist_now().strftime("%d-%b-%Y %H:%M") + " · " + RADAR_SRC_LABEL.get(src, src)}
    with RADAR_CLOCK:
        RADAR_CACHE[("SCREENER", src)] = (time.time(), out)
    return out


def radar_page():
    page = zlib.decompress(base64.b64decode("".join(RADAR_PAGE_B64))).decode("utf-8")
    return page.replace("<head>", "<head>" + THEME_SHIM + RADAR_SHIM_HEAD, 1)


def radar_dispatch(h, u, q):
    try:
        if u.path in ("/radar", "/radar/", "/radar/index.html"):
            return h._send(200, radar_page(), "text/html; charset=utf-8")
        if u.path == "/radar/api/analyze":
            return h._send(200, json.dumps(radar_api_analyze(q), default=str))
        if u.path == "/radar/api/screener":
            return h._send(200, json.dumps(radar_api_screener(q), default=str))
    except Exception as e:
        return h._send(200, json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}))
    return h._send(404, "{}")


def hub_public():
    """Settings page: every tab's source + whether it is getting data."""
    src = tab_sources()
    li = {b: bool(load_token(b)) for b in POS_BROKERS}
    eng = _condor_engine()
    cst = {"loaded": eng is not None, "err": str(getattr(eng, "error", "") or "") if eng else (CONDOR.get("err") or ""),
           "token": bool(getattr(getattr(eng, "src", None), "token", None)) if eng else False}
    with IDX_LOCK:
        ist = {"asof": IDX["asof"], "error": IDX["error"]}
    return {"sources": src, "logged_in": li, "ob": ob_status(), "ob_rules": ob_rules(), "condor": cst, "idx": ist,
            "radar": dict(RADAR_ST)}


_PUBIP = {"ip": None, "at": 0.0, "busy": False}


def public_ip():
    """This PC's internet IP (Shoonya only answers from the IP whitelisted on its API page)."""
    if time.time() - _PUBIP["at"] > 600 and not _PUBIP["busy"]:
        _PUBIP["busy"] = True

        def get():
            try:
                st, r = http_json("GET", "https://api.ipify.org", params={"format": "json"}, timeout=6)
                if isinstance(r, dict) and r.get("ip"):
                    _PUBIP["ip"] = r["ip"]
            except Exception:
                pass
            _PUBIP.update(at=time.time(), busy=False)
        threading.Thread(target=get, daemon=True).start()
    return _PUBIP["ip"]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        b = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/condor" or u.path.startswith("/condor/"):
            return condor_dispatch(self, "GET")
        if u.path == "/ob" or u.path.startswith("/ob/"):
            return ob_dispatch(self, "GET")
        if u.path == "/radar" or u.path.startswith("/radar/"):
            return radar_dispatch(self, u, q)
        if u.path == "/api/indices":
            return self._send(200, json.dumps(indices_public()))
        if u.path in ("/", "/index.html"):
            return self._send(200, HTML, "text/html; charset=utf-8")
        if u.path == "/api/dates":
            ds = sorted((p.stem[5:] for p in OUT_DIR.glob("scan_*.json")), reverse=True)
            return self._send(200, json.dumps(ds))
        if u.path == "/api/results":
            d = (q.get("date") or [None])[0]
            files = sorted(OUT_DIR.glob("scan_*.json"), reverse=True)
            f = (OUT_DIR / f"scan_{d}.json") if d else (files[0] if files else None)
            if f is None or not f.exists():
                return self._send(404, "{}")
            return self._send(200, f.read_bytes())
        if u.path == "/api/flow":
            f = OUT_DIR / "flow_latest.json"
            return self._send(200, f.read_bytes()) if f.exists() else self._send(404, "{}")
        if u.path == "/api/stars":
            return self._send(200, json.dumps(stars_load()))
        if u.path == "/api/smc/files":
            return self._send(200, json.dumps([{k: x[k] for k in ("f", "date", "iv", "u")} for x in smc_files()]))
        if u.path == "/api/smc":
            k = (q.get("f") or [""])[0]
            if k and not re.match(r"^[0-9A-Za-z_\-]{1,40}$", k):
                return self._send(404, "{}")
            fs = smc_files()
            f = (OUT_DIR / f"smc_{k}.json") if k else (OUT_DIR / f"smc_{fs[0]['f']}.json" if fs else None)
            return self._send(200, f.read_bytes()) if f is not None and f.exists() else self._send(404, "{}")
        if u.path == "/api/backtest":
            f = OUT_DIR / "backtest.json"
            return self._send(200, f.read_bytes()) if f.exists() else self._send(404, "{}")
        if u.path == "/api/chart":
            sym = ((q.get("sym") or [""])[0] or "").strip().upper()
            try:
                if not re.match(r"^[A-Z0-9&\-_.]{1,25}$", sym):
                    raise BrokerError("bad symbol")
                return self._send(200, json.dumps(live_chart(sym, (q.get("h1") or [None])[0])))
            except Exception as e:
                return self._send(200, json.dumps({"error": str(e)}))
        if u.path == "/api/delivery":
            sym = ((q.get("sym") or [""])[0] or "").strip().upper()
            try:
                if not re.match(r"^[A-Z0-9&\-_.]{1,25}$", sym):
                    raise BrokerError("bad symbol")
                return self._send(200, json.dumps(delivery_hist(sym.replace(".NS", ""))))
            except Exception as e:
                return self._send(200, json.dumps({"error": str(e)}))
        if u.path == "/api/fund":
            sym = ((q.get("sym") or [""])[0] or "").strip().upper()
            try:
                if not re.match(r"^[A-Z0-9&\-_.]{1,25}$", sym):
                    raise BrokerError("bad symbol")
                return self._send(200, json.dumps(company_fund(sym)))
            except Exception as e:
                return self._send(200, json.dumps({"error": str(e)}))
        if u.path == "/api/status":
            with STATE_LOCK:
                st = dict(STATE)
            st["auto"] = auto_public()
            st["condor"] = CONDOR["mod"] is not None
            st["ob"] = OB["mod"] is not None
            return self._send(200, json.dumps(st))
        if u.path == "/api/sources":
            return self._send(200, json.dumps(hub_public()))
        if u.path == "/api/positions/days":
            return self._send(200, json.dumps(pos_days()))
        if u.path == "/api/positions/day":
            return self._send(200, json.dumps(pos_day((q.get("d") or [""])[0])))
        if u.path == "/api/positions/day.csv":
            day = (q.get("d") or [""])[0]
            if day != "all" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
                return self._send(400, "bad date", "text/plain")
            b = ("\ufeff" + pos_csv(day)).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="positions_{day}.csv"')
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        if u.path == "/api/positions":
            if q.get("f"):
                pos_force(hold=bool(q.get("h")))
            return self._send(200, json.dumps(pos_public(hold=bool(q.get("h")))))
        if u.path == "/api/broker":
            src = (q.get("source") or [None])[0]
            a = SERVER_ARGS
            if src in SRC_NAMES:
                a = argparse.Namespace(source=src)
            return self._send(200, json.dumps(broker_status(a)))
        if u.path == "/api/config":
            return self._send(200, json.dumps(cfg_public(SERVER_ARGS.source)))
        if u.path in ("/callback", "/kite/callback", "/fyers/callback"):
            return self._send(200, callback_page(self.path, q), "text/html; charset=utf-8")
        self._send(404, "{}")

    def do_POST(self):
        u = urlparse(self.path)
        if u.path.startswith("/condor/"):
            return condor_dispatch(self, "POST")      # the desk checks its own X-Desk header
        if u.path.startswith("/ob/"):
            return ob_dispatch(self, "POST")
        if self.headers.get("X-Scanner") != "1":  # blocks cross-site posts to localhost
            return self._send(403, '{"error":"forbidden"}')
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}") if n else {}
        except Exception:
            body = {}
        if u.path == "/api/flow/scan":
            ok = start_job(run_flow, SERVER_ARGS)
            return self._send(200 if ok else 409, json.dumps({"started": ok}))
        if u.path == "/api/smc/scan":
            try:
                opts = smc_opts(body)
            except (ValueError, TypeError) as e:
                return self._send(400, json.dumps({"started": False, "error": str(e)}))
            ok = start_job(functools.partial(run_smc, opts=opts), SERVER_ARGS)
            if ok:
                AUTO["smc_opts"] = {k: opts[k] for k in ("universe", "interval", "swing", "recent", "symbols")}
                save_auto()               # the daily auto scan uses your last settings
            return self._send(200 if ok else 409, json.dumps({"started": ok}))
        if u.path == "/api/stars":
            try:
                return self._send(200, json.dumps(stars_set(body.get("sym"), bool(body.get("on")), body.get("info"))))
            except ValueError as e:
                return self._send(400, json.dumps({"error": str(e)}))
        if u.path == "/api/smc/auto":
            AUTO["smc_auto"] = bool(body.get("on"))
            if isinstance(body.get("opts"), dict):
                try:
                    o = smc_opts(body["opts"])
                    AUTO["smc_opts"] = {k: o[k] for k in ("universe", "interval", "swing", "recent", "symbols")}
                except (ValueError, TypeError):
                    pass
            AUTO["smc_try"], AUTO["smc_note"] = 0.0, ""
            save_auto()
            log("Auto SMC scan: " + ("ON - daily after 15:45 (+ catch-up for a missed session)" if AUTO["smc_auto"] else "OFF"))
            return self._send(200, json.dumps(auto_public()))
        if u.path in ("/api/scan", "/api/backtest"):
            fn = run_scan if u.path == "/api/scan" else run_backtest
            ok = start_job(fn, SERVER_ARGS)
            return self._send(200 if ok else 409, json.dumps({"started": ok}))
        if u.path == "/api/config":
            if STATE["running"] and body.get("source"):
                return self._send(409, json.dumps({"error": "a scan is running - try again when it finishes"}))
            try:
                save_cfg(body.get("broker"), body.get("values"), body.get("source"))
                if body.get("source") in SRC_NAMES:
                    SERVER_ARGS.source = body["source"]
                if body.get("broker") in POS_BROKERS:
                    POS["force_" + body["broker"]] = True
                return self._send(200, json.dumps(cfg_public(SERVER_ARGS.source)))
            except Exception as e:
                return self._send(400, json.dumps({"error": str(e)}))
        if u.path == "/api/login":
            try:
                make_source(body.get("source")).exchange_code(body.get("url", ""))
                try:
                    condor_sync_token()
                    ob_sync_token(force=True)
                except Exception as e:
                    log(f"token sharing: {e}")
                return self._send(200, json.dumps({"ok": True, "msg": "Login successful - saved for today, every tab uses it."}))
            except Exception as e:
                return self._send(200, json.dumps({"ok": False, "msg": str(e)}))
        if u.path == "/api/logout":
            b = body.get("broker")
            if b not in POS_BROKERS:
                return self._send(400, json.dumps({"error": "unknown broker"}))
            drop_token(b)
            log(f"{POS_LABEL[b]}: logged out on this PC (saved token deleted)")
            mod = OB.get("mod")
            if mod is not None and tab_src("ob") == b and mod.store.broker is not None:
                try:
                    mod.store.disconnect()
                except Exception:
                    pass
                OB["conn_tok"] = None
                ob_central()
            return self._send(200, json.dumps(cfg_public(SERVER_ARGS.source)))
        if u.path == "/api/positions/alerts":
            a, legs = pos_alerts_save(body)
            return self._send(200, json.dumps({"alerts": a, "legs": legs}))
        if u.path == "/api/sources":
            try:
                tab_src_set(body.get("tab"), body.get("value"))
            except BrokerError as e:
                return self._send(400, json.dumps({"error": str(e)}))
            if body.get("tab") == "pos":
                POS["wake"].set()
            return self._send(200, json.dumps(hub_public()))
        if u.path == "/api/ob/rules":
            try:
                return self._send(200, json.dumps({"ok": True, "rules": ob_rules_save(body.get("rules"))}))
            except Exception as e:
                return self._send(200, json.dumps({"ok": False, "msg": str(e)}))
        if u.path == "/api/ob/start":
            ob_module()
            if OB.get("mod") is not None:
                ob_central(force=True)
            return self._send(200, json.dumps(hub_public()))
        if u.path == "/api/ob/broker":
            if body.get("broker") not in ("kite", "fyers"):
                return self._send(400, json.dumps({"ok": False, "msg": "Order block supports Kite or FYERS"}))
            try:
                return self._send(200, json.dumps(ob_set_broker(body["broker"])))
            except Exception as e:
                return self._send(200, json.dumps({"ok": False, "msg": f"{type(e).__name__}: {e}"}))
        if u.path == "/api/auto":
            return self._send(200, json.dumps(set_auto(body.get("mode"), body.get("interval"))))
        if u.path == "/api/test":
            ok, msg = test_connection(body.get("source"))
            return self._send(200, json.dumps({"ok": ok, "msg": msg}))
        self._send(404, "{}")


def broker_status(args):
    source = getattr(args, "source", "yahoo") or "yahoo"
    if source == "yahoo":
        return {"source": "yahoo", "label": "Yahoo"}
    st = {"source": source, "label": SOURCES[source].label, "logged_in": bool(load_token(source))}
    try:
        st["login_url"] = make_source(source).login_url()
    except Exception as e:
        st["error"] = str(e)
    return st


def _ob_own_kite_app():
    """True when the Order Block tab has its own Kite app (API key differs from the scanner's)."""
    try:
        sk = _kite_key(load_cfg("kite").get("api_key"))
    except Exception:
        sk = ""
    ok = _kite_key((OB["mod"].cfg if OB.get("mod") else {}).get("kite_api_key"))
    return bool(ok) and ok != sk


def callback_page(path, q):
    back = "/#settings"
    from_ob = time.time() - OB.get("login_at", 0) < 900 and OB.get("mod") is not None
    OB["login_at"] = 0
    ob_own = from_ob and OB["mod"].pending.get("broker") is not None
    try:
        if ob_own and "auth_code" in q:
            ob_finish_login(q)                       # FYERS login with the Order Block tab's own app
            who, back = "FYERS", "/#ob"
        elif "auth_code" in q:
            make_source("fyers").exchange_code(path)
            who = "FYERS"
            try:
                ob_sync_token(force=from_ob)
            except Exception as e:
                log(f"token sharing: {e}")
        elif ob_own and "request_token" in q and OB.get("login_broker") == "kite" and _ob_own_kite_app():
            ob_finish_login(q)                       # the Order Block tab uses a different Kite app
            who, back = "Kite", "/#ob"
        elif "request_token" in q:
            who = "Kite"
            from_condor = time.time() - CONDOR.get("login_at", 0) < 900
            CONDOR["login_at"] = 0
            eng = _condor_engine()
            try:
                sk = _kite_key(load_cfg("kite").get("api_key"))
            except Exception:
                sk = ""
            ck = _kite_key(getattr(getattr(eng, "src", None), "api_key", "")) if eng else ""
            if from_condor and eng is not None and (not sk or (ck and ck != sk)):
                eng.on_request_token(path)          # the desk uses a different Kite app -> its own login
            else:
                make_source("kite").exchange_code(path)
                try:
                    condor_sync_token()
                    ob_sync_token(force=from_ob)
                except Exception as e:
                    log(f"token sharing: {e}")
            if from_condor:
                back = "/#condor"
        elif "code" in q:
            make_source("shoonya").exchange_code(path)
            who = "Shoonya"
        else:
            raise BrokerError("No auth_code / request_token / code in this URL")
        if from_ob and back == "/#settings":
            back = "/#ob"
        msg = (f"{who} login successful - the Order Block tab is loading the market." if back == "/#ob" else
               f"{who} login successful - the Iron Condor desk and the live indices use it." if back == "/#condor" else
               f"{who} login successful. Saved for today - every tab uses it.")
        ok = True
    except Exception as e:
        msg, ok = f"Login failed: {e}", False
    color = "#22c55e" if ok else "#ef4444"
    return (f"<html><head><meta charset='utf-8'>{f'<meta http-equiv=refresh content=2;url={back}>' if ok else ''}</head>"
            f"<body style='background:#0a0e16;color:#e6e9ef;font:15px Segoe UI,Arial;padding:40px'>"
            f"<h2 style='color:{color}'>{msg}</h2><a style='color:#7fb0ff' href='{back}'>Back to the dashboard</a></body></html>")


def serve(args, scan_first=False):
    global SERVER_ARGS
    SERVER_ARGS = args
    threading.Thread(target=condor_module, daemon=True).start()   # built-in Iron Condor desk
    if (OB_DIR / "data").exists():        # Order Block tab used before: start it now so its data is warm
        ob_module()
    args.interactive = False
    src_name = getattr(args, "source", "yahoo")
    if scan_first and src_name != "yahoo" and not load_token(src_name):
        log(f"{SOURCES[src_name].label} login needed - click 'Login {SOURCES[src_name].label}' on the dashboard, "
            f"then 'Run scan'.")
        scan_first = False
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    load_auto()
    if AUTO["mode"] == "auto":
        AUTO["next_run"] = next_auto_time(ist_now(), AUTO["interval"]).timestamp()
        log(f"Auto scan is ON ({AUTO['interval']}{'' if AUTO['interval'] == 'eod' else ' min'}) - next at "
            f"{datetime.fromtimestamp(AUTO['next_run'], IST):%a %H:%M}")
    threading.Thread(target=auto_loop, daemon=True).start()
    if not POS["running"]:
        POS["running"] = True
        threading.Thread(target=pos_loop, daemon=True).start()     # positions auto-save runs in the background
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://localhost:{args.port}"
    log(f"Dashboard running at {url}   (Ctrl+C to stop)")
    if scan_first:
        start_job(run_scan, args)
    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        log("Stopped.")


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NSE Scanner</title>
<script>try{document.documentElement.dataset.theme=localStorage.getItem("nse-theme")||"dark"}catch(e){document.documentElement.dataset.theme="dark"}</script>
<script src="https://unpkg.com/lightweight-charts@4.2.0/dist/lightweight-charts.standalone.production.js"
 onerror="var s=document.createElement('script');s.src='https://cdn.jsdelivr.net/npm/lightweight-charts@4.2.0/dist/lightweight-charts.standalone.production.js';document.head.appendChild(s)"></script>
<style>
:root{--bg:#0a0e16;--panel:#111723;--panel2:#0d131e;--line:#1e2736;--row:#161e2c;--text:#e6e9ef;--muted:#8a94a6;
--blue:#3b82f6;--green:#22c55e;--red:#ef4444;--amber:#f59e0b;--purple:#a78bfa;--cyan:#22d3ee;--pink:#ec4899;
--hdr:#0d131e;--onbg:#1d2840;--onfg:#e6e9ef;--nbg:#1d2840;--hov:#141d2d;--hov2:#16223a;--hovl:#2f4466;--selbg:#1a2742;--scr:#2a3446;--knob:#e6e9ef;
--code:#0d131e;--tip:#0b1220;--tipl:#2a3a5a;--toastbg:#111a2b;--logbg:#070a10;--logt:#a5b4c8;--gray:#1b2333;--shadow:rgba(0,0,0,.45);
--gtx:#4ade80;--rtx:#fca5a5;--rtx2:#f87171;--btx:#7fb0ff;--btx2:#93c5fd;--atx:#fbbf24;--atx2:#f8c76a;--ctx:#67e8f9;--ptx:#c4b5fd;--okt:#86efac;color-scheme:dark}
html[data-theme=light]{--bg:#eef2f5;--panel:#ffffff;--panel2:#f6f8fa;--line:#e2e8ee;--row:#eef2f6;--text:#0d1620;--muted:#6c7a89;
--blue:#2563eb;--green:#0f9f6e;--red:#e2475b;--amber:#d48806;--purple:#7c3aed;--cyan:#0891b2;--pink:#db2777;
--hdr:#ffffff;--onbg:#0d1620;--onfg:#ffffff;--nbg:#e7f0fd;--hov:#f3f6f9;--hov2:#eef3fb;--hovl:#b8c6d6;--selbg:#e4eefc;--scr:#c9d3dc;--knob:#ffffff;
--code:#f1f4f7;--tip:#ffffff;--tipl:#d5dde6;--toastbg:#ffffff;--logbg:#f6f8fa;--logt:#475569;--gray:#eef2f6;--shadow:rgba(16,24,40,.16);
--gtx:#0b7a50;--rtx:#b3263a;--rtx2:#c62f3f;--btx:#1d63c9;--btx2:#1d4ed8;--atx:#a3600a;--atx2:#a3600a;--ctx:#0e7490;--ptx:#6d28d9;--okt:#0b7a50;color-scheme:light}
*{box-sizing:border-box}html,body{margin:0}
body{background:var(--bg);color:var(--text);transition:background .2s,color .2s;font:13px/1.45 "Segoe UI",Inter,Roboto,-apple-system,Arial,sans-serif}
header{display:block;padding:9px 18px 8px;border-bottom:1px solid var(--line);background:var(--hdr);position:sticky;top:0;z-index:20}
h1{font-size:17px;margin:0;font-weight:700;letter-spacing:-.01em}
.sub{color:var(--muted);font-size:12px}
.pill{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:999px;border:1px solid var(--line);font-size:12px;font-weight:600;white-space:nowrap}
.pill.up{color:var(--green);border-color:rgba(34,197,94,.35);background:rgba(34,197,94,.08)}
.pill.dn{color:var(--red);border-color:rgba(239,68,68,.35);background:rgba(239,68,68,.08)}
button{background:var(--blue);color:#fff;border:0;border-radius:7px;padding:7px 13px;font-weight:600;font-size:12.5px;font-family:inherit;cursor:pointer}
button:disabled{opacity:.5;cursor:default}
button.ghost{background:transparent;border:1px solid var(--line);color:var(--text)}
select,input{background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:7px;padding:6px 8px;font:inherit}
label.f{display:flex;align-items:center;gap:6px;color:var(--muted);font-size:12px}
.wrap{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:14px;padding:14px 18px;align-items:start}
@media(max-width:1150px){.wrap{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.card h3{margin:0;padding:10px 14px;font-size:13px;border-bottom:1px solid var(--line);display:flex;align-items:center;gap:8px}
.toolbar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:10px}
.tabs{display:flex;background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:3px}
.tabs button{background:transparent;color:var(--muted);padding:5px 11px;border-radius:6px}
.tabs button.on{background:var(--onbg);color:var(--onfg)}
.tabs .n{opacity:.7;margin-left:4px;font-weight:500}
.tbl{max-height:calc(100vh - 150px);overflow:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th{position:sticky;top:0;background:var(--panel);text-align:right;color:var(--muted);font-weight:600;font-size:11.5px;padding:8px 8px;border-bottom:1px solid var(--line);cursor:pointer;white-space:nowrap;user-select:none;z-index:2}
th:hover{color:var(--text)}
td{padding:7px 8px;border-bottom:1px solid var(--row);text-align:right;white-space:nowrap}
.l{text-align:left}
tbody tr{cursor:pointer}tbody tr:hover td{background:var(--hov)}tbody tr.sel td{background:var(--selbg)}
.sym{font-weight:650}.nm{color:var(--muted);font-size:11px;max-width:150px;overflow:hidden;text-overflow:ellipsis;display:block}
.st{display:inline-block;padding:2px 8px;border-radius:999px;font-size:10.5px;font-weight:700;letter-spacing:.3px}
.st.BREAKOUT{background:rgba(34,197,94,.14);color:var(--green)}
.st.RETEST{background:rgba(59,130,246,.16);color:var(--btx)}
.st.NEAR{background:rgba(245,158,11,.14);color:var(--amber)}
.sc{display:inline-block;min-width:30px;padding:1px 6px;border-radius:5px;font-weight:700;text-align:center}
.pos{color:var(--green)}.neg{color:var(--red)}.mut{color:var(--muted)}
#chart{height:420px;position:relative}
.kv{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;padding:12px 14px}
.kv div{background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:7px 9px}
.kv span{display:block;color:var(--muted);font-size:10.5px;text-transform:uppercase;letter-spacing:.4px}
.kv b{font-size:14px;font-variant-numeric:tabular-nums}
.stale{color:var(--atx2);font-weight:600}.golive{color:var(--btx);margin-left:6px;text-decoration:none;font-weight:600}.golive:hover{text-decoration:underline}
.note{margin:0 14px 12px;padding:8px 10px;border-radius:8px;background:rgba(245,158,11,.08);border:1px solid rgba(245,158,11,.25);color:var(--atx2);font-size:12px}
.empty{padding:40px 20px;text-align:center;color:var(--muted)}
.rules{padding:6px 16px 14px;font-size:12.5px}
.rules h4{margin:12px 0 4px;font-size:12px;color:var(--cyan);text-transform:uppercase;letter-spacing:.5px}
.rules ol,.rules ul{margin:0;padding-left:18px}.rules li{margin:3px 0}
.bt td,.bt th{padding:6px 10px}
.progress{height:4px;background:var(--line);border-radius:2px;overflow:hidden;width:170px;margin-top:3px}
.progress i{display:block;height:100%;background:var(--blue);width:0;transition:width .3s}
a{color:var(--btx);text-decoration:none}a:hover{text-decoration:underline}
.right{display:flex;flex-direction:column;gap:14px;position:sticky;top:calc(var(--hh,52px) + 12px);max-height:calc(100vh - var(--hh,52px) - 24px);overflow-y:auto;overscroll-behavior:contain;padding-right:2px;scrollbar-width:thin;scrollbar-color:var(--scr) transparent}
.right>*{flex:none}
.right::-webkit-scrollbar{width:7px}.right::-webkit-scrollbar-thumb{background:var(--scr);border-radius:4px}
@media(max-width:1150px){.right{position:static;max-height:none;overflow:visible}}
details summary{cursor:pointer;list-style:none}details summary::-webkit-details-marker{display:none}
.ds{padding:12px 14px;display:flex;flex-direction:column;gap:10px}
.fl{display:flex;flex-direction:column;gap:4px}.fl span{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.4px}
.fl input{width:100%}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.msg{padding:8px 10px;border-radius:8px;font-size:12.5px}
.msg.ok{background:rgba(34,197,94,.1);border:1px solid rgba(34,197,94,.3);color:var(--okt)}
.msg.err{background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.3);color:var(--rtx)}
code{background:var(--code);border:1px solid var(--line);border-radius:4px;padding:1px 5px;font-size:11.5px}
.cmode{margin-left:4px}.cmode button{padding:3px 10px;font-size:11.5px}
.ldot{display:inline-block;width:6px;height:6px;border-radius:50%;background:#64748b;margin-right:5px;vertical-align:1px}
.cmode button.on .ldot{background:var(--green);animation:pulse 1.6s infinite}
.csub{padding:6px 14px;border-bottom:1px solid var(--line);font-size:12px;color:var(--muted);min-height:30px;display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.csub b{color:var(--text);font-weight:600}
.cname{max-width:190px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;display:inline-block;vertical-align:bottom}
.evt{padding:1px 7px;border-radius:999px;font-size:11px;font-weight:700}
.evt.g{background:rgba(34,197,94,.14);color:var(--gtx)}.evt.r{background:rgba(239,68,68,.14);color:var(--rtx)}.evt.b{background:rgba(59,130,246,.16);color:var(--btx2)}
.runbox{display:flex;align-items:center;gap:10px;padding:4px 5px 4px 12px;border:1px solid var(--line);border-radius:11px;background:var(--panel)}
.tgl{display:inline-flex;align-items:center;gap:8px;cursor:pointer;user-select:none;font-size:12px;font-weight:650}
.tgl input{position:absolute;opacity:0;width:0;height:0}
.tgl .track{width:38px;height:21px;border-radius:999px;background:var(--scr);position:relative;transition:background .2s;flex:none}
.tgl .track i{position:absolute;top:2.5px;left:3px;width:16px;height:16px;border-radius:50%;background:var(--knob);transition:transform .2s;box-shadow:0 1px 3px rgba(0,0,0,.4)}
.tgl input:checked+.track{background:var(--green)}
.tgl input:checked+.track i{transform:translateX(16px)}
.tgl input:focus-visible+.track{outline:2px solid #60a5fa;outline-offset:2px}
.tl{color:var(--muted);transition:color .2s}.tl.on{color:var(--text)}
.seg{display:flex;background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:2px;gap:2px}
.seg button{background:transparent;color:var(--muted);padding:4px 10px;border-radius:6px;font-size:12px}
.seg button.on{background:var(--onbg);color:var(--onfg)}
#nextlbl{min-width:118px;font-variant-numeric:tabular-nums;white-space:nowrap}
.livedot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--green);margin-right:6px;vertical-align:1px;animation:pulse 1.6s infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(34,197,94,.6)}70%{box-shadow:0 0 0 6px rgba(34,197,94,0)}100%{box-shadow:0 0 0 0 rgba(34,197,94,0)}}
.newb{display:inline-block;margin-left:6px;padding:0 5px;border-radius:4px;background:rgba(167,139,250,.2);color:var(--ptx);font-size:9.5px;font-weight:800;letter-spacing:.4px;vertical-align:2px}
.toast{position:fixed;right:18px;bottom:18px;background:var(--toastbg);border:1px solid var(--tipl);border-radius:10px;padding:10px 14px;box-shadow:0 10px 30px var(--shadow);z-index:60;max-width:420px;font-size:12.5px;transform:translateY(16px);opacity:0;transition:all .25s;pointer-events:none}
.toast.on{transform:none;opacity:1}
.scrim{position:fixed;inset:0;background:rgba(0,0,0,.5);opacity:0;pointer-events:none;transition:opacity .2s;z-index:40}
.scrim.on{opacity:1;pointer-events:auto}
.drawer{position:fixed;top:0;right:0;height:100vh;width:min(470px,100vw);background:var(--panel);border-left:1px solid var(--line);z-index:50;
transform:translateX(102%);transition:transform .22s ease;overflow:auto;box-shadow:-16px 0 40px rgba(0,0,0,.4)}
.drawer.on{transform:none}
.dhead{display:flex;align-items:center;gap:8px;padding:14px 16px;border-bottom:1px solid var(--line);position:sticky;top:0;background:var(--panel);z-index:2}
.dhead b{font-size:14px}
.xbtn{background:transparent;color:var(--muted);font-size:22px;line-height:1;padding:2px 8px}.xbtn:hover{color:var(--text)}
.databtn{display:inline-flex;align-items:center;gap:7px;background:var(--panel);border:1px solid var(--line);color:var(--text)}
.databtn i{width:8px;height:8px;border-radius:50%;background:#64748b;display:inline-block}
.databtn.up i{background:var(--green)}.databtn.dn i{background:var(--red)}.databtn.dn{border-color:rgba(239,68,68,.45)}
.step{border:1px solid var(--line);border-radius:10px;padding:12px;display:flex;flex-direction:column;gap:9px;background:var(--panel2)}
.step h4{margin:0;font-size:12.5px;display:flex;align-items:center;gap:8px}
.step h4 .n{width:20px;height:20px;border-radius:50%;background:var(--nbg);color:var(--btx2);display:inline-grid;place-items:center;font-size:11px}
.step h4 .n.done{background:rgba(34,197,94,.18);color:var(--gtx)}
.views{margin-left:0}.views button{padding:5px 14px;font-size:12.5px}
.tag{display:inline-block;padding:2px 7px;border-radius:999px;font-size:10.5px;font-weight:700;margin:1px 2px 1px 0;white-space:nowrap}
.tag.g{background:rgba(34,197,94,.14);color:var(--gtx)}.tag.b{background:rgba(59,130,246,.16);color:var(--btx2)}
.tag.a{background:rgba(245,158,11,.15);color:var(--atx)}.tag.c{background:rgba(34,211,238,.13);color:var(--ctx)}
.tag.r{background:rgba(239,68,68,.14);color:var(--rtx)}
#smcchart{height:420px;position:relative}
.dt td.bar{min-width:120px}.dbar{display:flex;align-items:center;gap:6px;justify-content:flex-end}
.dbar i{display:inline-block;height:7px;border-radius:3px;background:var(--blue);opacity:.75}
.dt tr.hi td{background:rgba(245,158,11,.08)}.dt tr.hi td:first-child{box-shadow:inset 3px 0 0 var(--amber)}
details.fund{border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
details.fund>summary{padding:8px 14px;font-weight:650;font-size:12.5px;display:flex;gap:8px;align-items:center}
details.fund>summary::before{content:'▸';color:var(--muted);transition:transform .15s}details.fund[open]>summary::before{transform:rotate(90deg)}
.fwrap{padding:0 14px 10px}
.frs{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}
.fr{background:var(--panel2);border:1px solid var(--line);border-radius:7px;padding:3px 8px;font-size:12px;font-weight:600;white-space:nowrap}
.fr i{font-style:normal;color:var(--muted);font-weight:500;margin-right:5px;font-size:11px}
.fgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:10px}
.ftbl{background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:6px 8px;overflow:auto}
.ft{color:var(--cyan);font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.4px;margin:2px 0 4px}
.ftbl table{font-size:12px}.ftbl th{position:static;background:transparent;padding:4px 6px;cursor:default}.ftbl td{padding:4px 6px;border-bottom:1px solid var(--row)}
.ftbl tr:last-child td{border-bottom:0}.ftbl tbody tr{cursor:default}.ftbl tbody tr:hover td{background:transparent}
.fx{font-size:11.5px;color:var(--muted);padding:5px 2px 1px}.fsrc{font-size:11px;color:var(--muted);margin-top:6px}
#slayers button:not(.on){opacity:.45;text-decoration:line-through}
#view-smc.big{grid-template-columns:1fr}#view-smc.big>section{display:none}#view-smc.big #smcchart{height:calc(100vh - 230px);min-height:420px}
#view-smc.big .right{position:static}
.smcbar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:10px;padding:8px 10px;background:var(--panel);border:1px solid var(--line);border-radius:10px}

/* ---- order flow tab ---- */
#view-flow h2{margin:0;font-size:22px;font-weight:700;letter-spacing:-.2px}
.fpulse{display:flex;align-items:center;gap:18px;padding:18px 22px;flex-wrap:wrap}
.fpl{flex:1;min-width:320px}.fkick{color:var(--muted);font-size:11px;font-weight:700;letter-spacing:.6px;margin-bottom:8px}
.fstats{display:grid;grid-template-columns:repeat(4,minmax(140px,1fr));gap:10px;flex:1.2;min-width:560px}
.fst{background:var(--panel2);border:1px solid var(--line);border-radius:9px;padding:10px 14px}
.fst span{display:block;color:var(--muted);font-size:11.5px}.fst b{display:block;font-size:20px;font-weight:700;margin:3px 0 2px}.fst b small{font-size:12px;color:var(--muted);font-weight:500}
.fst i{font-style:normal;font-size:12px;font-weight:600}
.frow{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:14px 0}
.fchip{display:inline-flex;align-items:center;padding:5px 12px;border:1px solid var(--line);border-radius:999px;background:var(--panel);font-size:12px;font-weight:600;color:var(--muted)}
.fmain{overflow:visible}.fhead{display:flex;justify-content:space-between;gap:12px;padding:18px 22px 10px;border-bottom:1px solid var(--line);flex-wrap:wrap}
.crumb{color:#a78bfa;font-size:11.5px;font-weight:700;letter-spacing:.6px;margin-bottom:6px}.crumb span{color:var(--muted)}
.fstat{text-align:right;font-size:12px;font-weight:700;letter-spacing:.3px}.fstat .sub{font-weight:500;letter-spacing:0;margin-top:3px}
.fstat .dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:#64748b;margin-right:6px}.fstat .dot.on{background:var(--green);animation:pulse 1.6s infinite}
.fdiag{position:relative;padding:6px 10px;background-image:linear-gradient(rgba(148,163,184,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(148,163,184,.05) 1px,transparent 1px);background-size:22px 22px}
#fsvg{width:100%;height:auto;display:block;max-height:560px}
#fsvg .fbn{fill:var(--text);font:600 19px "Segoe UI",Arial,sans-serif}#fsvg .fbc{font:700 17px "Segoe UI",Arial,sans-serif}
#fsvg .fbs{fill:var(--muted);font:600 11px "Segoe UI",Arial,sans-serif;letter-spacing:.3px}
#fsvg .fmk1{fill:var(--text);font:800 40px "Segoe UI",Arial,sans-serif}#fsvg .fmk2{fill:var(--ptx);font:500 19px "Segoe UI",Arial,sans-serif;letter-spacing:5px}
#fsvg .fmk3{fill:var(--muted);font:600 12px "Segoe UI",Arial,sans-serif}
#fsvg .fsec,#fsvg .fstk{cursor:pointer}#fsvg .fsec:hover rect,#fsvg .fstk:hover rect{fill:var(--hov2)}
#fsvg .fpath{stroke-dasharray:3 13;animation:fdash 1.3s linear infinite}
#fsvg .fln{transition:opacity .15s}#fsvg .fln.dim{opacity:.12}
.fpaused #fsvg .fpath{animation-play-state:paused}
@keyframes fdash{to{stroke-dashoffset:-32}}
.fpress{position:absolute;left:4%;bottom:14px;font-weight:700;font-size:14px;line-height:1.7}
.ftip{display:none;position:absolute;width:220px;background:var(--tip);border:1px solid var(--tipl);border-radius:9px;padding:9px 11px;font-size:12px;line-height:1.55;z-index:5;box-shadow:0 8px 24px var(--shadow);pointer-events:none}
.fnote{padding:10px 22px 14px;color:var(--muted);font-size:11.5px;font-weight:600;letter-spacing:.3px;border-top:1px solid var(--line)}
.fctrl{position:sticky;top:calc(var(--hh,52px) + 6px);z-index:9;background:var(--bg);padding:8px 0;margin:10px 0 0}
.flegend{color:var(--muted);font-size:12px;margin:2px 0 12px}
.fcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(390px,1fr));gap:14px}
.fcard{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px;cursor:pointer;transition:border-color .15s}
.fcard:hover{border-color:var(--hovl)}
.fch{display:flex;justify-content:space-between;gap:10px}.fch .r{text-align:right}.fsym{font-size:15px}
.fmini{color:var(--muted);font-size:11px;margin-top:2px;letter-spacing:.3px}
.fcv{position:relative;height:170px;margin-top:8px}.fcv canvas{display:block}
.fload{position:absolute;inset:0;display:grid;place-items:center;color:var(--muted);font-size:12.5px}
.ftime{display:flex;justify-content:space-between;color:var(--muted);font-size:11px;margin:4px 2px 8px}
.fobs{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.fob{border-radius:7px;padding:6px 9px;font-size:12px}.fob span{display:block;font-size:10.5px;font-weight:700;letter-spacing:.4px;margin-bottom:2px}
.fob.buy{background:rgba(34,197,94,.08);border-left:3px solid var(--green)}.fob.buy span{color:var(--gtx)}
.fob.sell{background:rgba(239,68,68,.08);border-left:3px solid var(--red)}.fob.sell span{color:var(--rtx2)}
.ffoot{display:flex;justify-content:space-between;margin-top:9px;font-size:11.5px;color:var(--muted)}
@media(max-width:1150px){.fstats{grid-template-columns:repeat(2,1fr);min-width:0}}
/* ---- live index row (Kite) + iron condor tab ---- */
.hrow1,.hrow2{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.hrow1{flex-wrap:nowrap}.hrow1>.idx{flex:1 1 auto;min-width:0}
@media(max-width:1100px){.hrow1{flex-wrap:wrap}}
.hrow2{margin-top:8px;gap:10px}
.brandx{display:flex;align-items:center;gap:10px;min-width:0;margin-right:6px;flex:0 1 auto;max-width:min(34vw,560px)}
.brandx .mark{display:inline-flex;gap:2px;align-items:flex-end;height:22px;flex:none}
.brandx .mark i{display:block;width:5px;border-radius:2px;background:linear-gradient(180deg,var(--green),var(--blue))}
.brandx .mark i:nth-child(1){height:11px}.brandx .mark i:nth-child(2){height:22px}.brandx .mark i:nth-child(3){height:15px;background:var(--red)}
button.mstat{cursor:pointer;transition:border-color .15s,box-shadow .15s}button.mstat:hover{border-color:var(--blue);box-shadow:0 0 0 3px rgba(59,130,246,.12)}
.mstat{display:inline-flex;align-items:center;gap:8px;font:600 11.5px ui-monospace,"JetBrains Mono",Consolas,monospace;letter-spacing:.02em;color:var(--muted);
 border:1px solid var(--line);padding:6px 12px;border-radius:30px;background:var(--panel);white-space:nowrap}
.mstat .dot{width:8px;height:8px;border-radius:50%;background:#64748b;display:inline-block;flex:none}
.mstat.live .dot{background:var(--green);animation:pulse 1.6s infinite}.mstat.closed .dot{background:var(--amber)}.mstat.err .dot{background:var(--red)}
.mstat .demo{background:var(--red);color:#fff;padding:1px 6px;border-radius:5px;font-weight:700}
.themesw{position:relative;flex:none;width:62px;height:32px;border-radius:30px;border:1px solid var(--line);background:var(--panel2);cursor:pointer;
 display:flex;align-items:center;justify-content:space-between;padding:0 8px;color:var(--muted)}
.themesw svg{position:relative;z-index:1;transition:color .2s}
.themesw .knob{position:absolute;top:3px;left:3px;width:26px;height:24px;border-radius:20px;background:var(--panel);box-shadow:0 1px 4px rgba(0,0,0,.22);transition:transform .25s cubic-bezier(.4,1.4,.6,1)}
html[data-theme=light] .themesw .sun{color:var(--amber)}
html:not([data-theme=light]) .themesw .moon{color:var(--blue)}
html:not([data-theme=light]) .themesw .knob{transform:translateX(29px);background:var(--line)}
.themesw:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
button.rall{display:inline-flex;align-items:center;gap:6px}
.rall .ic{display:inline-block;font-size:14px;line-height:1}.rall.spin .ic{animation:spin .8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
html[data-theme=light] .ix.up{background:#f3fbf7}html[data-theme=light] .ix.dn{background:#fff6f7}
.idx{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.ix{display:flex;align-items:baseline;gap:8px;padding:4px 11px;border:1px solid var(--line);border-radius:9px;background:var(--panel);font-variant-numeric:tabular-nums;white-space:nowrap}
.ix .n{color:var(--muted);font-size:11px;font-weight:700;letter-spacing:.03em}.ix .v{font-size:14px;font-weight:700}.ix .c{font-size:12px;font-weight:600}
.ix.up .c{color:var(--green)}.ix.dn .c{color:var(--red)}.ix.up{border-color:rgba(34,197,94,.28)}.ix.dn{border-color:rgba(239,68,68,.28)}
.ix.fu .v{animation:ixu 1.2s}.ix.fd .v{animation:ixd 1.2s}@keyframes ixu{from{color:var(--gtx)}}@keyframes ixd{from{color:var(--rtx2)}}
.ixs{font-size:11px;color:var(--muted);display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.ixs .dot{width:7px;height:7px;border-radius:50%;background:#64748b}.ixs .dot.on{background:var(--green);animation:pulse 1.6s infinite}
.ixs.err{color:var(--rtx)}.ixs.err .dot{background:var(--red)}
button.sm{padding:4px 10px;font-size:11.5px}
#view-condor iframe,#view-ob iframe,#view-radar iframe{width:100%;height:calc(100vh - var(--hh,100px));border:0;display:block;background:var(--bg)}
.star{cursor:pointer;color:#5b6577;font-size:15px;line-height:1;margin-right:6px;user-select:none;vertical-align:-1px}
.star:hover{color:#fcd34d}.star.on{color:var(--atx)}h3 .star{font-size:17px}
.stinfo{display:block;font-size:10.5px;color:var(--atx2);white-space:nowrap}
tr.xstar td{color:var(--muted);background:rgba(251,191,36,.03)}tr.xstar{cursor:default}
.tabs button.stab{color:var(--atx)}
pre.log{margin:0;max-height:170px;overflow:auto;background:var(--logbg);border:1px solid var(--line);border-radius:8px;padding:8px;font-size:11px;color:var(--logt);white-space:pre-wrap}

/* ===== Positions tab + Settings page ===== */
.pcount{margin-left:6px;background:var(--green);color:#fff;border-radius:9px;padding:0 6px;font-size:10.5px;font-weight:700}
.pcount:empty{display:none}
.blg{display:grid;place-items:center;color:#fff;font-weight:800;flex:none}
.blg.k{background:linear-gradient(135deg,#ff6a3d,#e5462a)}.blg.f{background:linear-gradient(135deg,#3b82f6,#1d4ed8)}.blg.s{background:linear-gradient(135deg,#a855f7,#6d28d9)}
.bkb{display:inline-grid;place-items:center;width:20px;height:20px;border-radius:6px;font-size:10.5px;margin-right:8px;vertical-align:middle}
button.mstat.on{border-color:var(--blue);box-shadow:0 0 0 3px rgba(59,130,246,.15)}
#view-pos .pv{padding:14px 18px 30px;display:flex;flex-direction:column;gap:14px}
#view-pos .acc{display:grid;grid-template-columns:repeat(3,minmax(0,1fr)) auto;gap:12px;align-items:stretch}
#view-pos .ac{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px;display:flex;gap:12px;align-items:center;min-width:0}
#view-pos .ac .blg{width:38px;height:38px;border-radius:10px;font-size:15px}
#view-pos .ac .nm{font-weight:700;font-size:13.5px;white-space:nowrap}
#view-pos .ac .id{color:var(--muted);font-size:11.5px;font-family:ui-monospace,Consolas,monospace;font-weight:600}
#view-pos .ac .st{font-size:11.5px;color:var(--muted);display:flex;align-items:center;gap:6px;margin-top:3px;min-width:0}
#view-pos .ac .st span:last-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#view-pos .dd{width:7px;height:7px;border-radius:50%;background:#64748b;flex:none}
#view-pos .dd.on{background:var(--green);animation:pulse 1.6s infinite}#view-pos .dd.err{background:var(--red)}
#view-pos .ac .r{margin-left:auto;text-align:right;flex:none}
#view-pos .ac .m{font-size:18px;font-weight:800;font-variant-numeric:tabular-nums}
#view-pos .ac .o{font-size:11.5px;color:var(--muted)}
#view-pos .ac.err{border-color:rgba(239,68,68,.45)}
#view-pos .fbar{display:flex;flex-direction:column;gap:8px;justify-content:center;align-items:flex-end}
#view-pos .kpis{display:grid;grid-template-columns:1.5fr repeat(4,minmax(0,1fr));gap:12px}
#view-pos .kp{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 16px;position:relative;overflow:hidden;min-height:78px}
#view-pos .kp .l{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);font-weight:700}
#view-pos .kp .v{font-size:22px;font-weight:800;margin-top:4px;font-variant-numeric:tabular-nums}
#view-pos .kp .s{font-size:11.5px;color:var(--muted);margin-top:2px;position:relative;z-index:1}
#view-pos .kp.big{border-color:rgba(34,197,94,.35);background:linear-gradient(135deg,rgba(34,197,94,.10),var(--panel) 60%)}
#view-pos .kp.big.dn{border-color:rgba(239,68,68,.35);background:linear-gradient(135deg,rgba(239,68,68,.10),var(--panel) 60%)}
#view-pos .kp.big .v{font-size:32px}
#view-pos .kp .spark{position:absolute;right:14px;top:12px;opacity:.9}
#view-pos .mbar{height:6px;border-radius:4px;background:var(--row);margin-top:8px;overflow:hidden}
#view-pos .mbar i{display:block;height:100%}
#view-pos .main{display:grid;grid-template-columns:minmax(0,1fr) 430px;gap:14px;align-items:start}
#view-pos .ptool{display:flex;align-items:center;gap:10px;padding:10px 14px;border-bottom:1px solid var(--line);flex-wrap:wrap}
#view-pos .ptool .sp{flex:1}
#view-pos .ptool input{width:170px}
#view-pos .ptbl td,#view-pos .ptbl th{padding:8px 10px}
#view-pos .ptbl th{cursor:default;position:static}
#view-pos .ptbl td.l,#view-pos .ptbl th.l{text-align:left}
#view-pos .ptbl tbody tr{cursor:default}
#view-pos .ptbl tbody tr:hover td{background:var(--hov)}
#view-pos .grp td,#view-pos .ptbl tbody tr.grp:hover td{background:var(--panel2);border-bottom:1px solid var(--line);text-align:left;padding:9px 10px}
#view-pos .grp .gt{font-weight:800;font-size:13px;margin-left:4px}
#view-pos .grp .gm{float:right;font-weight:800;font-size:13.5px;font-variant-numeric:tabular-nums}
#view-pos .grp .gs{color:var(--muted);font-size:11.5px;margin-left:10px}
#view-pos .sym{font-weight:700}#view-pos .sym small{color:var(--muted);font-weight:500;margin-left:6px;font-size:11px}
#view-pos .q.s{color:var(--red);font-weight:700}#view-pos .q.b{color:var(--green);font-weight:700}
#view-pos .prd{font-size:10.5px;font-weight:700;padding:2px 6px;border-radius:5px;background:var(--row);color:var(--muted)}
#view-pos .alc{cursor:pointer;font-size:11px}#view-pos .alc:hover{color:var(--blue)}
#view-pos .grpx td,#view-pos .ptbl tbody tr.grpx:hover td{background:var(--panel2);border-bottom:1px solid var(--line);padding:2px 10px 20px;text-align:left}
#view-pos .rng{position:relative;height:8px;border-radius:5px;margin:8px 4px 2px}
#view-pos .rng b{position:absolute;top:-4px;width:3px;height:16px;border-radius:2px;background:var(--text);transform:translateX(-1px)}
#view-pos .rng i{position:absolute;top:-2px;width:2px;height:12px;background:var(--muted);opacity:.8}
#view-pos .rng span{position:absolute;top:12px;font-size:10.5px;color:var(--muted);transform:translateX(-50%);white-space:nowrap}
#view-pos .closedrow td{color:var(--muted)}
#view-pos .ptbl tbody tr.hdrow{cursor:pointer}
#view-pos .ptbl tbody tr.hdrow td.l b{font-weight:700}
#view-pos .hbar{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
#view-pos .hbar a,#view-pos .hbar button.lk{color:var(--accent,#3b82f6);text-decoration:none;font-weight:600;font-size:12.5px;background:none;border:0;cursor:pointer;padding:0}
#view-pos .hbar a:hover,#view-pos .hbar button.lk:hover{text-decoration:underline}
#view-pos .hchip{font-size:11px;padding:2px 7px;border-radius:9px;background:var(--panel2);color:var(--muted);border:1px solid var(--line)}
#view-pos .pempty{padding:30px 16px;text-align:center;color:var(--muted)}
#view-pos .pempty:empty{display:none}
#view-pos .side{display:flex;flex-direction:column;gap:14px}
#view-pos .card .bd{padding:12px 14px}
#view-pos .brow{display:grid;grid-template-columns:96px 1fr 92px;gap:10px;align-items:center;font-size:12.5px;margin:7px 0}
#view-pos .brow .tr{height:10px;border-radius:5px;background:var(--row);position:relative}
#view-pos .brow .tr i{position:absolute;top:0;bottom:0;border-radius:5px}
#view-pos .brow .tr:after{content:"";position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--line)}
#view-pos .mg{display:grid;grid-template-columns:96px 1fr auto;gap:10px;align-items:center;font-size:12px;margin:8px 0}
#view-pos .mg .t{height:8px;border-radius:4px;background:var(--row);overflow:hidden}#view-pos .mg .t i{display:block;height:100%;background:var(--blue)}
#view-pos .al{display:flex;align-items:center;gap:10px;padding:8px 0;border-bottom:1px dashed var(--line);font-size:12.5px}
#view-pos .al:last-child{border-bottom:0}
#view-pos .al .x{margin-left:auto;font-variant-numeric:tabular-nums;font-weight:700;cursor:pointer;border-bottom:1px dotted var(--muted)}
#view-pos .sw{width:30px;height:17px;border-radius:9px;background:var(--scr);position:relative;flex:none;cursor:pointer;border:0;padding:0}
#view-pos .sw:after{content:"";position:absolute;top:2px;left:2px;width:13px;height:13px;border-radius:50%;background:#fff;transition:left .15s}
#view-pos .sw.on{background:var(--green)}#view-pos .sw.on:after{left:15px}
#view-pos .pn{font-size:11.5px;color:var(--muted)}
#view-pos .ixs .dot.on{background:var(--green)}
@media(max-width:1250px){#view-pos .main{grid-template-columns:1fr}#view-pos .kpis{grid-template-columns:repeat(2,minmax(0,1fr))}#view-pos .acc{grid-template-columns:1fr}}
#view-set .sv{padding:18px 26px 30px}
#view-set h2{font-size:28px;margin:4px 0;letter-spacing:-.02em}
#view-set .lead{color:var(--muted);font-size:13px;margin:0 0 16px}
#view-set .bgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
#view-set .bc{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px;display:flex;flex-direction:column;gap:10px;min-width:0}
#view-set .bc.sh{border-color:rgba(168,85,247,.5)}
#view-set .bc .hd{display:flex;align-items:center;gap:10px}
#view-set .bc .hd .blg{width:36px;height:36px;border-radius:10px}
#view-set .bc .hd b{font-size:15px}
#view-set .stt{margin-left:auto;font-size:11.5px;font-weight:700;padding:4px 10px;border-radius:20px;white-space:nowrap}
#view-set .stt.ok{background:rgba(34,197,94,.12);color:var(--gtx);border:1px solid rgba(34,197,94,.35)}
#view-set .stt.no{background:rgba(245,158,11,.12);color:var(--atx);border:1px solid rgba(245,158,11,.35)}
#view-set .stt.key{background:var(--row);color:var(--muted);border:1px solid var(--line)}
#view-set .bc label{display:flex;flex-direction:column;gap:4px;font-size:11.5px;color:var(--muted);font-weight:600}
#view-set .bc label input{width:100%;box-sizing:border-box}
#view-set .bc ol{margin:0;padding-left:18px;font-size:12px;color:var(--muted);line-height:1.6}
#view-set .bc ol b{color:var(--text)}
#view-set .btns{display:flex;gap:8px;margin-top:auto;flex-wrap:wrap}
#view-set .use{font-size:11.5px;color:var(--muted)}
#view-set .chip{display:inline-block;border:1px solid var(--line);border-radius:12px;padding:1px 8px;margin:2px 3px 0 0;font-size:11px;color:var(--text)}
#view-set .ipb{font-size:12px;border-radius:8px;padding:8px 10px;color:var(--text);border:1px solid var(--line);background:var(--panel2)}
#view-set .ipb.ok{border-color:rgba(34,197,94,.35);background:rgba(34,197,94,.08)}
#view-set .ipb.bad{border-color:rgba(239,68,68,.35);background:rgba(239,68,68,.08)}
#view-set .smsg{font-size:12px}#view-set .smsg:empty{display:none}
#view-set .smsg.ok{color:var(--gtx)}#view-set .smsg.err{color:var(--rtx2)}
#view-set .row2{display:grid;grid-template-columns:1.2fr 1fr;gap:14px;margin-top:14px}
#view-set .hubt{width:100%;border-collapse:collapse}
#view-set .hubt th{position:static;cursor:default;padding:8px 14px}
#view-set .hubt td{padding:10px 14px;vertical-align:middle;border-bottom:1px solid var(--line);font-size:12.5px}
#view-set .hubt tr:last-child td{border-bottom:0}
#view-set .hubt td.l,#view-set .hubt th.l{text-align:left}
#view-set .hubt .seg button[disabled]{cursor:default;opacity:1}
#view-set .hubt .seg{display:inline-flex;vertical-align:middle;margin-right:6px}#view-set .hubt td:nth-child(2){min-width:380px}
#view-set .obr{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px 16px;padding:14px}
#view-set .obr label{display:flex;flex-direction:column;gap:4px;font-size:11.5px;color:var(--muted);font-weight:600}
#view-set .obr input,#view-set .obr select{width:100%;box-sizing:border-box}
#view-set .cbd{padding:14px;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
#view-set .pst{display:flex;gap:8px;align-items:center;margin-top:14px;flex-wrap:wrap;font-size:12px;color:var(--muted)}
#view-set .pst input{flex:1;min-width:260px}
#view-set .bc.sh .blg{background:linear-gradient(135deg,#a855f7,#6d28d9)}
@media(max-width:1250px){#view-set .bgrid,#view-set .row2{grid-template-columns:1fr}}
</style></head><body>
<header>
<div class="hrow1">
  <div class="brandx"><span class="mark"><i></i><i></i><i></i></span><div><h1>NSE Scanner</h1><div class="sub" id="meta">NSE EQ · Daily</div></div></div>
  <div class="idx" id="idx"><span class="ixs"><span class="dot"></span>Live NIFTY · BANK NIFTY · SENSEX (Kite)</span></div>
  <div style="flex:1"></div>
  <button type="button" class="mstat" id="mstat" title="Settings &amp; login"><i class="dot"></i><span>—</span></button>
  <button class="themesw" id="themeBtn" type="button" aria-label="Light / dark theme" title="Light / dark theme (whole dashboard)">
    <svg class="sun" viewBox="0 0 24 24" width="16" height="16"><circle cx="12" cy="12" r="4.2" fill="currentColor"/><g stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/></g></svg>
    <svg class="moon" viewBox="0 0 24 24" width="16" height="16"><path fill="currentColor" d="M20.5 14.6A8.6 8.6 0 0 1 9.4 3.5a.6.6 0 0 0-.8-.7A9.6 9.6 0 1 0 21.2 15.4a.6.6 0 0 0-.7-.8z"/></svg>
    <i class="knob"></i>
  </button>
</div>
<div class="hrow2">
  <div class="tabs views" id="views"><button data-v="bo">Breakout</button><button data-v="smc">SMC</button><button data-v="flow">Order flow</button><button data-v="ob">◧ Order block</button><button data-v="condor">🦅 Iron condor</button><button data-v="radar">⚡ Options radar</button><button data-v="pos">◉ Positions<span class="pcount" id="pcount"></span></button></div>
  <button class="ghost rall" id="rall" title="Refresh every tab now: latest Breakout scan + live chart, SMC result, Order flow, live indices, Order block, Iron condor. (Run scan / Run SMC scan / Order-flow refresh stay separate.)"><span class="ic">⟳</span>Refresh</button>
  <button id="databtn" class="databtn" style="display:none" title="Data source / broker API"><i></i><span id="datalbl">Data</span></button>
  <span id="nifty" class="pill" style="display:none">NIFTY —</span>
  <div style="flex:1"></div>
  <label class="f bo-only">Scan <select id="date"></select></label>
  <label class="f nocondor">Capital ₹ <input id="cap" type="number" step="10000" min="0" style="width:110px"></label>
  <label class="f nocondor">Risk/trade % <input id="riskp" type="number" step="0.25" min="0" style="width:62px"></label>
  <div id="prog" style="display:none"><div class="sub" id="progmsg"></div><div class="progress"><i id="progbar"></i></div></div>
  <div class="runbox bo-only">
    <label class="tgl" title="Manual: scans when you click. Auto: scans by itself during market hours (Mon-Fri 9:15-15:30) + a final scan at 15:40.">
      <span class="tl on" id="tl-m">Manual</span><input type="checkbox" id="autotgl"><span class="track"><i></i></span><span class="tl" id="tl-a">Auto</span></label>
    <div class="seg" id="ivl" style="display:none" title="Auto scan interval"><button data-i="3">3m</button><button data-i="5">5m</button><button data-i="15">15m</button><button data-i="eod">EOD</button></div>
    <span class="sub" id="nextlbl" style="display:none"></span>
    <button id="scanbtn">Run scan</button>
  </div>
</div>
</header>
<div id="view-condor" style="display:none"><iframe id="condorframe" title="Iron Condor Desk"></iframe></div>
<div id="view-radar" style="display:none"><iframe id="radarframe" title="Options radar"></iframe></div>
<div id="view-ob" style="display:none"><iframe id="obframe" title="Order Block Scanner"></iframe></div>
<div id="view-pos" style="display:none"><div class="pv">
 <div class="acc" id="pacc"></div>
 <div class="kpis" id="pkpi"></div>
 <div class="main">
  <div class="card">
   <div class="ptool">
    <div class="tabs" id="ptabs"><button data-t="open">Open <b id="pn-open">0</b></button><button data-t="closed">Closed today <b id="pn-closed">0</b></button><button data-t="hold">Holdings <b id="pn-hold">·</b></button><button data-t="hist">📅 History <b id="pn-hist">·</b></button></div>
    <div class="seg" id="pmode"><button data-m="strat">Group by strategy</button><button data-m="broker">Broker wise</button><button data-m="flat">Flat list</button></div>
    <div class="sp"></div><input id="psearch" placeholder="Search symbol" autocomplete="off" spellcheck="false">
    <span class="pn">Read-only monitor — no orders are placed from here</span>
   </div>
   <div style="overflow:auto"><table class="ptbl"><thead id="pthead"></thead><tbody id="ptbody"></tbody></table></div>
   <div class="pempty" id="pempty"></div>
  </div>
  <div class="side">
   <div class="card"><h3><span id="pcurvettl">Today's P&amp;L</span> <span class="sub" style="margin-left:auto" id="pcurvelbl">9:15 → now · all brokers</span></h3><div class="bd" id="pcurve"></div></div>
   <div class="card"><h3>By broker</h3><div class="bd" id="pbrk"></div></div>
   <div class="card"><h3>Alerts <span class="sub" style="margin-left:auto">beep + pop-up on any tab</span></h3><div class="bd" id="palerts"></div></div>
  </div>
 </div>
</div></div>
<div id="view-set" style="display:none"><div class="sv" id="setbody"><div class="sub">Loading settings…</div></div></div>
<div class="wrap" id="view-bo">
  <section>
    <div class="toolbar">
      <div class="tabs" id="tabs"></div>
      <input id="q" placeholder="Search symbol / name" style="width:190px">
      <label class="f">Min score <input id="minsc" type="number" value="0" min="0" max="100" step="5" style="width:60px"></label>
      <div style="flex:1"></div>
      <span class="sub" id="shown"></span>
    </div>
    <div class="card"><div class="tbl"><table><thead><tr id="thead"></tr></thead><tbody id="tbody"></tbody></table></div></div>
  </section>
  <aside class="right">
    <div class="card">
      <h3><span id="csym">Select a stock</span><span id="cstat"></span>
        <div class="seg cmode" id="cmode" title="Scan = chart as it was on the scan date. Live = today's chart (live candle in market hours) with the same markings."><button data-m="scan">Scan</button><button data-m="live"><span class="ldot"></span>Live</button></div>
        <span style="flex:1"></span><span id="clinks" class="sub" style="white-space:nowrap"></span></h3>
      <div id="clive" class="csub"></div>
      <div id="chart"></div>
      <div id="fund"><details class="fund" open><summary>Company · results &amp; shareholding</summary><div class="fbody"><div class="mut" style="padding:10px 14px">Select a stock</div></div></details></div>
      <div id="dlv"><details class="fund dlv" open><summary>Delivery · last 15 sessions</summary><div class="fbody"><div class="mut" style="padding:10px 14px">Select a stock</div></div></details></div>
      <div class="kv" id="kv"></div>
      <div id="cnote"></div>
    </div>
    <div class="card">
      <details open><summary><h3>Strategy rules</h3></summary>
      <div class="rules">
        <h4>Setup</h4>
        <ol>
          <li><b>High-1</b>: major swing high (highest of prior ~400 days) = resistance <b>R</b>.</li>
          <li><b>Pullback</b> 8–40% that <b>holds the 100 EMA</b> (wick ≤4% through, ≤5 closes &gt;1% below).</li>
          <li>Trend up: Close &gt; EMA50 &gt; EMA100. Base ≥ 15 days.</li>
          <li><b>High-2</b>: price returns to R and <b>closes above it</b> → breakout.</li>
        </ol>
        <h4>Entry</h4>
        <ul>
          <li><b>BREAKOUT</b>: buy near close (3:15–3:25) if volume ≥ 1.5× avg, or next day above breakout-day high.</li>
          <li><b>NEAR</b>: place a buy-stop at R + 0.3% (the Entry column).</li>
          <li><b>RETEST</b> (safest): buy the bounce off R zone (R → R+3%) on a green close.</li>
          <li>Risk &gt; 10% = extended. Don't chase – wait for the retest.</li>
        </ul>
        <h4>Stop / exit</h4>
        <ul>
          <li>Stop = R − 1×ATR(14) (just under old resistance).</li>
          <li>Book 50% at <b>2R</b>, move stop to entry. Trail rest: exit on daily close below <b>EMA20</b>.</li>
          <li>Measured move T2 = R + (R − pullback low).</li>
          <li>Size = Capital × Risk% ÷ (Entry − Stop). Prefer trades when NIFTY &gt; EMA50.</li>
        </ul>
      </div></details>
    </div>
    <div class="card"><h3>Backtest <span class="sub" id="btmeta"></span><span style="flex:1"></span><button class="ghost" id="btbtn">Run backtest</button></h3><div id="bt"><div class="empty">No backtest yet. Click <b>Run backtest</b> or run<br><code>python nse_breakout_scanner.py backtest</code></div></div></div>
  </aside>
</div>
<div class="wrap" id="view-smc" style="display:none">
  <section>
    <div class="smcbar">
      <label class="f">List <select id="su">
        <option value="nifty50">Nifty 50</option><option value="nifty100">Nifty 100</option><option value="nifty200">Nifty 200</option>
        <option value="nifty500">Nifty 500</option><option value="midcap150">Midcap 150</option><option value="smallcap250">Smallcap 250</option>
        <option value="fno">F&amp;O stocks</option><option value="all">All NSE EQ</option><option value="breakout">My breakout scan</option></select></label>
      <label class="f">Candles <select id="siv"><option value="1d">Daily</option><option value="1h">1 hour</option><option value="15m">15 min</option><option value="5m">5 min</option></select></label>
      <label class="f" title="Bars each side of a swing high / low. 2 = normal, 1 = choppy charts (more signals), 3 = only big swings.">Swing <select id="ssw"><option>1</option><option>2</option><option>3</option></select></label>
      <input id="ssyms" placeholder="or type symbols: RELIANCE, TCS" style="width:200px" title="Leave empty to scan the list on the left">
      <div style="flex:1"></div>
      <label class="tgl" title="Runs your SMC scan by itself every trading day after the close (15:45), with the settings of your last Run SMC scan. If the scanner was off, it catches up when you start it. Every day is saved - pick it in Result."><input type="checkbox" id="sauto"><span class="track"><i></i></span><span class="tl" id="sautol">Auto daily</span></label>
      <span class="sub" id="snext" style="white-space:nowrap"></span>
      <button id="smcbtn">Run SMC scan</button>
    </div>
    <div class="toolbar">
      <div class="tabs" id="stabs"></div>
      <input id="sq" placeholder="Search symbol / name" style="width:170px">
      <label class="f">Result <select id="sfile"></select></label>
      <div style="flex:1"></div>
      <span class="sub" id="sshown"></span>
    </div>
    <div class="sub" id="smeta" style="margin:-4px 0 8px"></div>
    <div class="card"><div class="tbl"><table><thead><tr id="shead"></tr></thead><tbody id="sbody"></tbody></table></div></div>
  </section>
  <aside class="right">
    <div class="card">
      <h3><span id="ssym">Select a stock</span><span id="sstat"></span><span style="flex:1"></span><span id="slinks" class="sub" style="white-space:nowrap"></span><button class="ghost" id="sbig" title="Full-width chart (Esc to go back)" style="padding:3px 9px">⤢ Expand</button></h3>
      <div id="sinfo" class="csub"></div>
      <div class="csub" style="padding:5px 14px"><div class="seg cmode" id="slayers" title="Show / hide chart drawings"></div></div>
      <div id="smcchart"></div>
      <div id="sfund"><details class="fund" open><summary>Company · results &amp; shareholding</summary><div class="fbody"><div class="mut" style="padding:10px 14px">Select a stock</div></div></details></div>
      <div id="sdlv"><details class="fund dlv" open><summary>Delivery · last 15 sessions</summary><div class="fbody"><div class="mut" style="padding:10px 14px">Select a stock</div></div></details></div>
      <div class="kv" id="skv"></div>
      <div id="snote"></div>
    </div>
    <div class="card">
      <details open><summary><h3>SMC rules (as coded)</h3></summary>
      <div class="rules">
        <h4>Structure</h4>
        <ul>
          <li><b>Swing high / low</b>: higher (lower) than the <i>Swing</i> bars on each side. It is only known that many bars later, so there is no look-ahead.</li>
          <li><b>BOS ↑</b>: a candle <b>closes</b> above the last swing high while the trend is already up. <b>CHoCH ↑</b>: the same while the trend was down (trend flip). Counts if it happened in the last 3 candles.</li>
          <li><b>CHoCH ↓</b>: a close below the last swing low in an uptrend. A warning for longs.</li>
        </ul>
        <h4>Zones</h4>
        <ul>
          <li><b>Order block</b>: for each bullish break, the last down candle at (or up to 5 bars before) the lowest point of the up-leg. Zone = its low to high. Dead once a candle closes below it.</li>
          <li><b>FVG</b>: a candle's low is above the high of the candle 2 bars earlier (gap at least 0.1%). Zone = that gap.</li>
          <li><b>OB / FVG retest</b>: the <b>latest</b> candle is the first to come back into the zone, and it closed above the zone's low.</li>
          <li><b>New FVG</b>: formed in the last 3 candles and not touched yet.</li>
        </ul>
        <h4>Plan</h4>
        <ul>
          <li>Stop = zone low (OB / FVG), else the last swing low. T1 = 2R. Qty uses Capital and Risk/trade % from the top bar.</li>
          <li>Filters: the same price floor as the Breakout tab; the daily volume floor applies to Daily candles.</li>
          <li>A retest is where the rule says to look, not a promise that the price turns.</li>
        </ul>
      </div></details>
    </div>
  </aside>
</div>
<div id="view-flow" style="display:none;padding:14px 18px">
  <div class="card fpulse">
    <div class="fpl"><div class="fkick" id="fpulsek">MARKET PULSE</div><h2>Order flow: where the volume traded and who is pushing</h2></div>
    <div class="fstats" id="fstats"></div>
  </div>
  <div class="frow">
    <span class="fchip" id="fchip">No order-flow scan yet</span>
    <span style="flex:1"></span>
    <span class="sub" id="fbreadth"></span>
    <label class="tgl" title="During market hours, refresh the order flow every 5 minutes while this tab is open"><input type="checkbox" id="fauto"><span class="track"><i></i></span><span class="tl" id="fautol">Auto 5m</span></label>
    <button id="flowbtn">Refresh flow</button>
  </div>
  <div class="card fmain">
    <div class="fhead">
      <div><div class="crumb">MARKET <span>→</span> SECTORS <span>→</span> ORDER BLOCKS</div><h2>Follow the money.</h2><div class="sub">F&amp;O order flow, decoded. Hover a stock to look inside.</div></div>
      <div class="fstat" id="fstat"></div>
    </div>
    <div class="fdiag"><svg id="fsvg" viewBox="0 0 1200 520" preserveAspectRatio="xMidYMid meet"></svg>
      <div class="fpress" id="fpress"></div><div class="ftip" id="ftip"></div></div>
    <div class="fnote">ESTIMATED FLOW · Click a sector to explore its stocks · Top sectors by absolute pressure</div>
  </div>
  <div class="frow fctrl">
    <input id="fq" placeholder="Search all F&amp;O stocks…" style="width:230px">
    <select id="fsec"><option value="">All sectors</option></select>
    <select id="fsort"><option value="flow">Strongest flow</option><option value="ob">Strongest order block</option><option value="near">Nearest untested OB</option><option value="chg">Price change</option><option value="az">A–Z</option></select>
    <span style="flex:1"></span><span class="sub" id="fcount"></span><button class="ghost" id="fpause">Pause motion</button>
  </div>
  <div class="flegend"><span style="color:var(--gtx)">●</span> Buy OB · <span style="color:var(--rtx2)">●</span> Sell OB · Dashed price = LTP · Faded zone = retested · Click a card to open it on TradingView</div>
  <div class="fcards" id="fcards"><div class="empty">Click <b>Refresh flow</b> to load the order flow of every F&amp;O stock (5-minute candles, about 30–60 s).</div></div>
</div>
<div id="toast" class="toast"></div>
<div id="scrim" class="scrim"></div>
<aside id="drawer" class="drawer" aria-label="Data source">
  <div class="dhead"><b>Data source</b><span class="sub" id="dssum"></span><span style="flex:1"></span><button class="xbtn" id="dclose" title="Close (Esc)">×</button></div>
  <div class="ds"><div class="tabs" id="dstabs"><button data-s="yahoo">Yahoo (no login)</button><button data-s="fyers">FYERS API</button><button data-s="kite">Kite API</button></div>
  <div id="dsbody" class="ds" style="padding:0"></div></div>
</aside>
<script>
const $=s=>document.querySelector(s);
const LT=()=>document.documentElement.dataset.theme==='light';
const CTH=()=>LT()?{bg:'#ffffff',tx:'#5b6777',gr:'#eef2f6',bd:'#e2e8ee',e200:'#64748b'}:{bg:'#111723',tx:'#8a94a6',gr:'#182030',bd:'#1e2736',e200:'#d1d5db'};
let E200S=null;
let NEWSET=new Set(),LATEST=null,STATUS=null,AUTOST=null,LASTFIN=null,LOOP=null;
let DATA=null,FILTER='ALL',SORT={k:null,d:-1},chart=null,SEL=null,POLL=null;
const store={get(k,d){try{const v=localStorage.getItem(k);return v===null?d:v}catch(e){return d}},set(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
$('#cap').value=store.get('cap','500000');$('#riskp').value=store.get('riskp','1');
const fmt=(x,d=2)=>x==null||isNaN(x)?'—':Number(x).toLocaleString('en-IN',{minimumFractionDigits:d,maximumFractionDigits:d});
const pct=(x,d=1)=>x==null?'—':`<span class="${x>=0?'pos':'neg'}">${x>0?'+':''}${Number(x).toFixed(d)}%</span>`;
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function qty(r){const cap=+$('#cap').value||0,rp=+$('#riskp').value||0,risk=r.entry-r.stop;if(!(risk>0)||!cap)return null;
  return Math.max(0,Math.floor(Math.min(cap*rp/100/risk,cap/r.entry)))}
function scColor(s){return s>=75?'background:rgba(34,197,94,.18);color:var(--gtx)':s>=60?'background:rgba(59,130,246,.18);color:var(--btx2)':s>=45?'background:rgba(245,158,11,.15);color:var(--atx)':'background:var(--gray);color:var(--muted)'}
// ---- starred stocks (watch later), saved on the server: scanner_output/starred.json
let STARS={};
const nstars=()=>Object.keys(STARS).length;
const todayIST=()=>new Date(Date.now()+330*60000).toISOString().slice(0,10);
function starH(sym,src){const s=STARS[sym];
  return `<span class="star ${s?'on':''}" data-star="${esc(sym)}" data-src="${src}" title="${s?`Starred ${dmy(s.date)} ${s.time||''}${s.price!=null?' at '+fmt(s.price):''}${s.from?' from '+s.from:''}${s.setup?' ('+s.setup+')':''} – click to remove`:'Star it – watch it later (★ Starred tab)'}">${s?'★':'☆'}</span>`}
function starInfo(r){const s=STARS[r.sym];if(!s)return '';const ch=s.price&&r.close?(r.close/s.price-1)*100:null;
  return `<span class="stinfo">★ ${dmy(s.date)}${s.price!=null?' @ '+fmt(s.price):''}${ch!=null?` · <span class="${ch>=0?'pos':'neg'}">${ch>=0?'+':''}${ch.toFixed(1)}%</span>`:''}</span>`}
async function loadStars(){try{STARS=await (await fetch('/api/stars')).json()||{}}catch(e){}}
function starRedraw(){renderTabs();renderTable();if(typeof smcTabs==='function'){smcTabs();smcTable()}
  if(SEL&&DATA){const r=DATA.rows.find(x=>x.sym===SEL);if(r)$('#csym').innerHTML=symHead(r,'bo')}
  if(typeof SSEL!=='undefined'&&SSEL&&SMC){const r=SMC.rows.find(x=>x.sym===SSEL);if(r)$('#ssym').innerHTML=symHead(r,'smc')}}
const symHead=(r,src)=>`${starH(r.sym,src)}${esc(r.sym)} <span class="sub cname" title="${esc(r.name)}">${esc(r.name!==r.sym?r.name:'')}</span>`;
async function toggleStar(sym,src){const on=!STARS[sym];let info=null;
  if(on){const r=src==='smc'?(SMC&&SMC.rows.find(x=>x.sym===sym)):(DATA&&DATA.rows.find(x=>x.sym===sym));
    info={name:r?.name||sym,from:src==='smc'?'SMC '+(IVL[SMC?.interval]||''):'Breakout',price:r?.close,entry:r?.entry,stop:r?.stop,
      setup:src==='smc'?(r?.setups||[]).map(k=>SLBL[k]).join(', '):(r?.status||'')}}
  const j=await post('/api/stars',{sym,on,info});if(j&&!j.error)STARS=j;starRedraw();
  toast(on?`<b>★ ${esc(sym)} starred</b> · find it any time under <b>★ Starred</b> (Breakout and SMC tabs)`:`☆ ${esc(sym)} removed from starred`,3000)}
document.addEventListener('click',e=>{const s=e.target.closest&&e.target.closest('[data-star]');if(!s)return;
  e.preventDefault();e.stopPropagation();toggleStar(s.dataset.star,s.dataset.src)},true);
function xstarRows(have,ncol,src){if(!nstars())return '';const list=Object.values(STARS).filter(s=>!have.has(s.sym)).sort((a,b)=>b.date.localeCompare(a.date));
  return list.map(s=>`<tr class="xstar"><td class="l">${starH(s.sym,src)}<span class="sym">${esc(s.sym)}</span><span class="nm">${esc(s.name!==s.sym?s.name:'')}</span></td>
    <td class="l" colspan="${ncol-1}">not in this scan · starred ${dmy(s.date)}${s.price!=null?' at <b>'+fmt(s.price)+'</b>':''}${s.from?' from '+esc(s.from):''}${s.setup?' ('+esc(s.setup)+')':''}${s.stop!=null?' · stop '+fmt(s.stop):''} ·
    <a target="_blank" href="https://www.tradingview.com/chart/?symbol=NSE:${encodeURIComponent(s.sym)}">TradingView ↗</a></td></tr>`).join('')}
const COLS=[
 ['sym','Symbol','l',r=>`${starH(r.sym,'bo')}<span class="sym">${esc(r.sym)}</span>${NEWSET.has(r.sym)?'<span class="newb">NEW</span>':''}<span class="nm">${esc(r.name!==r.sym?r.name:'')}</span>${starInfo(r)}`],
 ['status','Status','l',r=>`<span class="st ${r.status}">${r.status}</span>${r.days_since_bo!=null&&r.status!=='NEAR'?` <span class="mut">${r.days_since_bo?r.days_since_bo+'d ago':'today'}</span>`:''}`],
 ['score','Score','',r=>`<span class="sc" style="${scColor(r.score)}">${r.score}</span>`],
 ['close','Close','',r=>fmt(r.close)+`<div>${pct(r.chg,2)}</div>`],
 ['R','R (High-1)','',r=>fmt(r.R)+`<div class="mut">${r.h1_date||''}</div>`],
 ['dist','vs R','',r=>pct(r.dist)],
 ['vol_x','Vol ×','',r=>`<span class="${r.vol_x>=1.5?'pos':r.vol_x<1?'mut':''}">${fmt(r.vol_x,1)}</span>`],
 ['entry','Entry','',r=>fmt(r.entry)],
 ['stop','Stop','',r=>`<span class="neg">${fmt(r.stop)}</span>`],
 ['risk_pct','Risk','',r=>`<span class="${r.risk_pct>10?'neg':''}">${fmt(r.risk_pct,1)}%</span>`],
 ['qty','Qty','',r=>{const q=qty(r);return q==null?'—':q.toLocaleString('en-IN')}],
 ['t1','T1 (2R)','',r=>`<span class="pos">${fmt(r.t1)}</span>`],
 ['base_days','Base','',r=>r.base_days+'d'],
 ['depth','Pullback','',r=>r.depth+'%'],
 ['support','Support @ low','l',r=>esc(r.support)],
 ['rs','RS 3M','',r=>pct(r.rs)],
];
function renderHead(){$('#thead').innerHTML=COLS.map(([k,l,c])=>`<th class="${c}" data-k="${k}">${l}${SORT.k===k?(SORT.d>0?' ▲':' ▼'):''}</th>`).join('');
  document.querySelectorAll('#thead th').forEach(th=>th.onclick=()=>{const k=th.dataset.k;SORT=SORT.k===k?{k,d:-SORT.d}:{k,d:['sym','status','support'].includes(k)?1:-1};renderTable()})}
function renderTabs(){const c=DATA?.counts||{};const all=(DATA?.rows||[]).length;
  const T=[['ALL','All',all],['BREAKOUT','Breakout',c.BREAKOUT||0],['RETEST','Retest',c.RETEST||0],['NEAR','Near R',c.NEAR||0],['STAR','★ Starred',nstars()]];
  $('#tabs').innerHTML=T.map(([k,l,n])=>`<button data-f="${k}" class="${FILTER===k?'on':''} ${k==='STAR'?'stab':''}">${l}<span class="n">${n}</span></button>`).join('');
  document.querySelectorAll('#tabs button').forEach(b=>b.onclick=()=>{FILTER=b.dataset.f;renderTabs();renderTable()})}
function rowsView(){let rs=(DATA?.rows||[]).slice();const q=$('#q').value.trim().toUpperCase(),ms=+$('#minsc').value||0;
  if(FILTER==='STAR')rs=rs.filter(r=>STARS[r.sym]);else if(FILTER!=='ALL')rs=rs.filter(r=>r.status===FILTER);
  if(q)rs=rs.filter(r=>r.sym.includes(q)||(r.name||'').toUpperCase().includes(q));
  rs=rs.filter(r=>r.score>=ms);
  if(SORT.k){const k=SORT.k;rs.sort((a,b)=>{let x=k==='qty'?qty(a):a[k],y=k==='qty'?qty(b):b[k];if(x==null)return 1;if(y==null)return -1;return (x>y?1:x<y?-1:0)*SORT.d})}
  return rs}
function renderTable(){renderHead();const rs=rowsView();$('#shown').textContent=`${rs.length} shown`;
  if(!DATA){$('#tbody').innerHTML=`<tr><td colspan="${COLS.length}" class="empty">No scan saved yet — click <b>Run scan</b>.</td></tr>`;return}
  const xs=FILTER==='STAR'?xstarRows(new Set(rs.map(r=>r.sym)),COLS.length,'bo'):'';
  if(!rs.length&&!xs){$('#tbody').innerHTML=`<tr><td colspan="${COLS.length}" class="empty">${FILTER==='STAR'?'No starred stocks yet – click ☆ next to a symbol to watch it later.':'No setups match these filters.'}</td></tr>`;return}
  $('#tbody').innerHTML=rs.map(r=>`<tr data-s="${esc(r.sym)}" class="${SEL===r.sym?'sel':''}">${COLS.map(([k,l,c,f])=>`<td class="${c}">${f(r)}</td>`).join('')}</tr>`).join('')+xs;
  document.querySelectorAll('#tbody tr[data-s]').forEach(tr=>tr.onclick=()=>select(tr.dataset.s))}
function select(sym){SEL=sym;const r=DATA.rows.find(x=>x.sym===sym);if(!r)return;
  document.querySelectorAll('#tbody tr').forEach(tr=>tr.classList.toggle('sel',tr.dataset.s===sym));
  $('#csym').innerHTML=symHead(r,'bo');
  $('#cstat').innerHTML=`<span class="st ${r.status}">${r.status}</span>`;
  $('#clinks').innerHTML=`<a target="_blank" href="https://www.tradingview.com/chart/?symbol=NSE:${encodeURIComponent(r.sym)}">TradingView ↗</a>`;
  const q=qty(r);
  const K=[['Close',fmt(r.close)],['R (High-1)',fmt(r.R)],['Pullback low',fmt(r.pullback_low)+` <span class="mut">(${r.depth}%)</span>`],['Support',esc(r.support)],
   ['Entry',fmt(r.entry)],['Stop',`<span class="neg">${fmt(r.stop)}</span>`],['T1 · 2R',`<span class="pos">${fmt(r.t1)}</span>`],['T2 · measured',`<span class="pos">${fmt(r.t2)}</span>`],
   ['Risk',fmt(r.risk_pct,1)+'%'],['Qty @ risk',q==null?'—':q.toLocaleString('en-IN')],['Vol × avg',fmt(r.vol_x,2)],['Base · tests',`${r.base_days}d · ${r.touches+1}x`]];
  $('#kv').innerHTML=K.map(([a,b])=>`<div><span>${a}</span><b>${b}</b></div>`).join('');
  $('#cnote').innerHTML=r.note?`<div class="note">${esc(r.note)}</div>`:'';
  showChart(r);loadFund(r.sym,'#fund');loadDeliv(r.sym,'#dlv')}
let CMODE=store.get('cmode','scan'),LIVETIMER=null,LIVEREQ=0;
function paintCMode(){document.querySelectorAll('#cmode button').forEach(b=>b.classList.toggle('on',b.dataset.m===CMODE))}
document.querySelectorAll('#cmode button').forEach(b=>b.onclick=()=>{CMODE=b.dataset.m;store.set('cmode',CMODE);paintCMode();if(SEL)select(SEL)});paintCMode();
const SESS=()=>AUTOST&&AUTOST.session||'';
const dmy=d=>{const m=/^(\d{4})-(\d\d)-(\d\d)/.exec(d||'');return m?`${+m[3]} ${'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[m[2]-1]}`:esc(d)};
function snapLabel(r){const s=SESS();
  $('#clive').innerHTML=s&&r.last_date<s?
    `Snapshot as on <b>${dmy(r.last_date)}</b> (scan date) · <span class="stale">newer candles up to ${dmy(s)}</span> <a href="#" class="golive">show latest ▸ Live</a>`:
    `Snapshot as on <b>${dmy(r.last_date)}</b> (scan date) · switch to <b>Live</b> to see what happened after`;
  const a=$('#clive .golive');if(a)a.onclick=e=>{e.preventDefault();CMODE='live';store.set('cmode',CMODE);paintCMode();if(SEL)select(SEL)}}
function showChart(r){clearTimeout(LIVETIMER);++LIVEREQ;
  if(CMODE==='live')return loadLive(r);
  snapLabel(r);drawChart(r,r.chart)}
async function loadLive(r){const id=++LIVEREQ;$('#clive').innerHTML='<span class="mut">loading live chart…</span>';
  try{const j=await (await fetch(`/api/chart?sym=${encodeURIComponent(r.sym)}&h1=${encodeURIComponent(r.h1_date||'')}`)).json();
    if(id!==LIVEREQ||SEL!==r.sym||CMODE!=='live')return;
    if(j.error){$('#clive').innerHTML=`<span class="neg">Live chart failed: ${esc(j.error)}</span> · showing the scan snapshot`;drawChart(r,r.chart)}
    else{drawChart(r,j,true);const lc=j.c[j.c.length-1],ch=(lc/r.close-1)*100,last=j.t[j.t.length-1];
      const ev=afterScan(r,j).filter(m=>m.text!=='Scan').pop();
      const chip=ev?` · <span class="evt ${ev.text==='Stop hit'?'r':ev.text==='2R hit'?'g':'b'}">${ev.text} ${esc(ev.time.slice(5))}</span>`:
        (j.t.some(t=>t>r.last_date)?' · <span class="mut">no entry / stop / 2R yet</span>':'');
      const miss=j.session&&last<j.session?` · <span class="stale">${dmy(j.session)} candle not out yet on ${esc(String(j.source).split(' ')[0])}</span>`:'';
      $('#clive').innerHTML=(j.market_open&&!miss?'<span class="livedot"></span><b>LIVE</b> '+esc(j.asof.slice(11))+' · ':'<b>EOD</b> ')+'last candle <b>'+dmy(last)+'</b>'+
        ` · <b>${fmt(lc)}</b> <span class="${ch>=0?'pos':'neg'}">${ch>=0?'+':''}${ch.toFixed(1)}%</span> since scan (${dmy(r.last_date)})`+chip+miss+
        ` <span class="mut" style="margin-left:auto">${esc(j.source)}</span>`}
  }catch(e){if(id===LIVEREQ){$('#clive').innerHTML='<span class="neg">live chart failed</span>';drawChart(r,r.chart)}}
  if(id===LIVEREQ)LIVETIMER=setTimeout(()=>{if(CMODE==='live'&&SEL===r.sym)loadLive(r)},AUTOST&&AUTOST.market_open?60000:300000)}
function afterScan(r,d){const mk=[],n=d.t.length,k0=d.t.findIndex(t=>t>r.last_date);
  if(d.t.includes(r.last_date)&&k0>=0)mk.push({time:r.last_date,position:'aboveBar',color:'#94a3b8',shape:'circle',text:'Scan'});
  if(k0<0)return mk;let e=k0;
  if(r.status==='NEAR'){e=-1;for(let k=k0;k<n;k++)if(d.h[k]>=r.entry){e=k;break}
    if(e<0)return mk;mk.push({time:d.t[e],position:'belowBar',color:'#60a5fa',shape:'arrowUp',text:'Entry hit'})}
  let st=-1,tg=-1;for(let k=e;k<n;k++){if(st<0&&d.l[k]<=r.stop)st=k;if(tg<0&&d.h[k]>=r.t1)tg=k}
  if(st>=0&&(tg<0||st<=tg))mk.push({time:d.t[st],position:'belowBar',color:'#ef4444',shape:'arrowUp',text:'Stop hit'});
  else if(tg>=0)mk.push({time:d.t[tg],position:'aboveBar',color:'#22c55e',shape:'arrowDown',text:'2R hit'});
  return mk}
function drawChart(r,d,live){const el=$('#chart');if(chart){chart.remove();chart=null}
  if(!window.LightweightCharts){el.innerHTML='<div class="empty">Chart library did not load (needs internet for the CDN).</div>';return}
  el.innerHTML='';
  chart=LightweightCharts.createChart(el,{width:el.clientWidth,height:420,layout:{background:{color:CTH().bg},textColor:CTH().tx,fontSize:11},
    grid:{vertLines:{color:CTH().gr},horzLines:{color:CTH().gr}},rightPriceScale:{borderColor:CTH().bd},timeScale:{borderColor:CTH().bd},crosshair:{mode:0}});
  const cs=chart.addCandlestickSeries({upColor:'#3b82f6',downColor:'#ec4899',borderVisible:false,wickUpColor:'#3b82f6',wickDownColor:'#ec4899'});
  cs.setData(d.t.map((t,i)=>({time:t,open:d.o[i],high:d.h[i],low:d.l[i],close:d.c[i]})));
  const vs=chart.addHistogramSeries({priceScaleId:'vol',priceFormat:{type:'volume'},lastValueVisible:false,priceLineVisible:false});
  chart.priceScale('vol').applyOptions({scaleMargins:{top:.83,bottom:0}});
  vs.setData(d.t.map((t,i)=>({time:t,value:d.v[i],color:d.c[i]>=d.o[i]?'rgba(59,130,246,.35)':'rgba(236,72,153,.35)'})));
  E200S=null;[['e20','#f59e0b'],['e50','#22d3ee'],['e100','#16a34a'],['e200',CTH().e200]].forEach(([k,col])=>{if(!d[k])return;
    const s=chart.addLineSeries({color:col,lineWidth:k==='e100'?2:1,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false});
    s.setData(d.t.map((t,i)=>d[k][i]==null?null:{time:t,value:d[k][i]}).filter(Boolean));if(k==='e200')E200S=s});
  const pl=(p,c,t,s)=>p!=null&&cs.createPriceLine({price:p,color:c,lineWidth:s===0?2:1,lineStyle:s,axisLabelVisible:true,title:t});
  pl(r.R,'#a78bfa','R',0);pl(r.entry,'#60a5fa','Entry',2);pl(r.stop,'#ef4444','Stop',2);pl(r.t1,'#22c55e','2R',2);pl(r.t2,'#15803d','MM',2);
  const mk=[];if(r.h1_date)mk.push({time:r.h1_date,position:'aboveBar',color:'#a78bfa',shape:'arrowDown',text:'High-1'});
  if(r.low_date)mk.push({time:r.low_date,position:'belowBar',color:'#22d3ee',shape:'arrowUp',text:'EMA support'});
  if(r.bo_date)mk.push({time:r.bo_date,position:'belowBar',color:'#22c55e',shape:'arrowUp',text:'BO'});
  if(live)mk.push(...afterScan(r,d));
  const ok=new Set(d.t);const mk2=mk.filter(m=>ok.has(m.time));
  mk2.sort((a,b)=>a.time<b.time?-1:a.time>b.time?1:0);cs.setMarkers(mk2);CN=d.t.length;fitChart()}
let CN=0;function fitChart(){if(chart&&CN)chart.timeScale().setVisibleLogicalRange({from:-1,to:CN-1+Math.max(8,Math.round(CN*.07))})}
new ResizeObserver(()=>{if(chart){chart.applyOptions({width:$('#chart').clientWidth});fitChart()}}).observe($('#chart'));
function renderMeta(){if(!DATA){$('#meta').textContent='NSE EQ · Daily · no scan yet';return}
  const what=DATA.kind==='quick'?`watchlist rescan (${DATA.universe} near-setup stocks)`:`full scan: ${DATA.scanned_liquid} liquid of ${DATA.universe}`;
  const s=SESS(),old=s&&DATA.data_date<s&&$('#date').value===LATEST;
  $('#meta').innerHTML=esc(`Data ${DATA.data_date} (${DATA.source||'Yahoo'}${DATA.live?' · live candle':''}) · ${what} · ${String(DATA.scan_time).slice(11,16)||DATA.scan_time} · ${DATA.secs}s`)+
    (old?` · <span class="stale">last session is ${dmy(s)} → click Run scan to update</span>`:'');
  const n=DATA.nifty;const el=$('#nifty');if(!n){el.className='pill';el.textContent='NIFTY —';return}
  el.className='pill '+(n.above50?'up':'dn');el.innerHTML=`NIFTY ${fmt(n.close)} <span style="opacity:.8">${n.chg>0?'+':''}${fmt(n.chg)}%</span> · ${n.above50?'above':'below'} EMA50`}
async function loadBroker(){try{const b=await (await fetch('/api/broker')).json();const el=$('#databtn');SRCL=b.source==='yahoo'?'Yahoo':(b.label||b.source||'');paintStat();
  if(b.source==='yahoo'){el.className='databtn';$('#datalbl').textContent='Data · Yahoo';return}
  if(b.error){el.className='databtn dn';$('#datalbl').textContent=`Data · ${b.label} · setup needed`;return}
  el.className='databtn '+(b.logged_in?'up':'dn');$('#datalbl').textContent=`Data · ${b.label}`+(b.logged_in?'':' · login needed')}catch(e){}}
const LBL={yahoo:'Yahoo',fyers:'FYERS',kite:'Kite'};let CFG=null,DS=null;
const cb=()=>location.origin.replace('localhost','127.0.0.1')+'/callback';
function openDrawer(){$('#drawer').classList.add('on');$('#scrim').classList.add('on');loadCfg()}
function closeDrawer(){$('#drawer').classList.remove('on');$('#scrim').classList.remove('on')}
$('#databtn').onclick=openDrawer;$('#dclose').onclick=closeDrawer;$('#scrim').onclick=closeDrawer;
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeDrawer()});
function fld(id,label,val,ph,type){return `<label class="fl"><span>${label}</span><input id="${id}" type="${type||'text'}" value="${esc(val||'')}" placeholder="${esc(ph||'')}" autocomplete="off" spellcheck="false"></label>`}
function dsMsg(ok,t){$('#dsmsg').innerHTML=t?`<div class="msg ${ok?'ok':'err'}">${esc(t)}</div>`:''}
async function loadCfg(){try{CFG=await (await fetch('/api/config')).json()}catch(e){return}if(!DS)DS=CFG.current_source;renderDS()}
const step=(n,done,title,body)=>`<div class="step"><h4><span class="n ${done?'done':''}">${done?'✓':n}</span>${title}</h4>${body}</div>`;
function renderDS(){if(!CFG)return;const cur=CFG.current_source;
  document.querySelectorAll('#dstabs button').forEach(b=>{b.classList.toggle('on',b.dataset.s===DS);b.onclick=()=>{DS=b.dataset.s;renderDS()}});
  $('#dssum').textContent=`· scans use ${LBL[cur]}`+(cur!=='yahoo'?(CFG.logged_in[cur]?' (logged in)':' (login needed)'):'');
  let h='';
  if(DS==='yahoo'){h=`<div class="sub">Free Yahoo Finance data. No keys, no login. Today's candle is delayed during market hours.</div>`}
  else{const c=CFG[DS],li=CFG.logged_in[DS];
    const keysOk=DS==='fyers'?!!(c.client_id&&c.secret_key):!!(c.api_key&&c.api_secret);
    h+=`<div class="sub">Nothing to install – the scanner connects to ${LBL[DS]} directly.</div>`;
    h+=step(1,keysOk,'API keys',(DS==='fyers'?
      `<div class="sub">From your app at <a target="_blank" href="https://myapi.fyers.in/dashboard">myapi.fyers.in</a>. Set the app's Redirect URL to <code>${cb()}</code></div>`+
      fld('k1','App ID (client_id)',c.client_id,'e.g. XB12345-100')+fld('k2','Secret key','',c.secret_key?'saved '+c.secret_key+' (leave blank to keep)':'App secret','password')+fld('k3','Redirect URL (must match your FYERS app exactly)',c.redirect_uri||cb(),''):
      `<div class="sub">From your app at <a target="_blank" href="https://developers.kite.trade/apps">developers.kite.trade</a>. It must be a <b>Kite Connect</b> app (₹500/month, includes market data); the free Personal app has no market data. Set its Redirect URL to <code>${cb()}</code></div>`+
      fld('k1','API key',c.api_key,'api_key')+fld('k2','API secret','',c.api_secret?'saved '+c.api_secret+' (leave blank to keep)':'api_secret','password'))+
      `<div class="row"><button id="dssave" class="ghost">Save keys</button></div>`);
    h+=step(2,li,`Login to ${LBL[DS]} (once a day)`,`<div class="row"><button id="dslogin">Login ${LBL[DS]}</button><span class="sub ${li?'pos':''}">${li?'● logged in today':'○ not logged in today'}</span></div>
      <div class="sub">After login you come back here automatically. If not, copy the address you landed on and paste it here:</div>
      <div class="row"><input id="dspaste" placeholder="Paste the URL from the browser bar" style="flex:1;min-width:180px"><button id="dspastebtn" class="ghost">Submit</button></div>`);
    h+=step(3,false,'Test',`<div class="row"><button id="dstest" class="ghost">Test connection</button><span class="sub">fetches a live NIFTY quote</span></div>`);}
  h+=DS!==cur?`<div class="row"><button id="dsuse">Use ${LBL[DS]} for scans</button></div>`:`<div class="sub pos">✓ Scans use ${LBL[DS]} data.</div>`;
  h+='<div id="dsmsg"></div>';$('#dsbody').innerHTML=h;
  const vals=()=>DS==='fyers'?{client_id:$('#k1').value,secret_key:$('#k2').value,redirect_uri:$('#k3').value}:{api_key:$('#k1').value,api_secret:$('#k2').value};
  const save=async()=>{const r=await post('/api/config',{broker:DS,values:vals()});if(r.error){dsMsg(false,r.error);return false}CFG=r;return true};
  const on=(id,fn)=>{const e=$(id);if(e)e.onclick=fn};
  on('#dssave',async()=>{if(await save()){renderDS();dsMsg(true,'Keys saved.')}});
  on('#dslogin',async()=>{if(!await save())return;const b=await (await fetch('/api/broker?source='+DS)).json();
    if(b.error){renderDS();dsMsg(false,b.error);return}location.href=b.login_url});
  on('#dstest',async()=>{dsMsg(true,'Testing…');const r=await post('/api/test',{source:DS});dsMsg(r.ok,r.msg)});
  on('#dspastebtn',async()=>{if(!await save())return;const r=await post('/api/login',{source:DS,url:$('#dspaste').value});
    if(r.ok){await loadCfg();loadBroker()}dsMsg(r.ok,r.msg)});
  on('#dsuse',async()=>{const r=await post('/api/config',{source:DS});if(r.error){dsMsg(false,r.error);return}CFG=r;renderDS();loadBroker()})}
async function loadDates(sel){try{const ds=await (await fetch('/api/dates')).json();LATEST=ds[0]||null;
  $('#date').innerHTML=ds.length?ds.map(d=>`<option ${d===sel?'selected':''}>${d}</option>`).join(''):'<option>—</option>';return ds}catch(e){return[]}}
async function loadResults(d){const r=await fetch('/api/results'+(d&&d!=='—'?'?date='+d:''));DATA=r.ok?await r.json():null;
  renderMeta();renderTabs();renderTable();const first=rowsView()[0];if(first&&(!SEL||!DATA.rows.find(x=>x.sym===SEL)))select(first.sym);else if(SEL)select(SEL)}
function btTable(sm){const keys=Object.keys(sm);
  return `<table class="bt"><thead><tr><th class="l">Filter</th><th>Trades</th><th>Win %</th><th>Avg R</th><th>PF</th><th>Total R</th><th>Max DD</th><th>Hit 2R</th><th>Hold</th></tr></thead><tbody>`+
  keys.map(k=>{const s=sm[k];if(!s.trades)return `<tr><td class="l">${k}</td><td colspan="8" class="mut">no trades</td></tr>`;
  return `<tr><td class="l">${k}</td><td>${s.trades}</td><td>${s.win_rate}</td><td class="${s.avg_r>0?'pos':'neg'}">${s.avg_r}</td><td>${s.profit_factor??'—'}</td><td>${s.total_r}</td><td>${s.max_dd_r}R</td><td>${s.hit_t1}%</td><td>${s.avg_hold}d</td></tr>`}).join('')+'</tbody></table>'}
let btChart=null;
async function loadBacktest(){const r=await fetch('/api/backtest');if(!r.ok)return;const b=await r.json();
  $('#btmeta').textContent=`${b.period} · ${b.universe} stocks · ${b.run_time}`;
  const yrs=Object.entries(b.by_year||{}).map(([y,s])=>`<span class="pill" style="margin:2px">${y}: ${s.trades} tr · ${s.win_rate}% · ${s.avg_r>0?'+':''}${s.avg_r}R</span>`).join('');
  $('#bt').innerHTML='<div style="overflow:auto">'+btTable(b.summary)+'</div>'+`<div style="padding:8px 12px">${yrs}</div><div class="sub" style="padding:0 14px 6px">Equity curve (cumulative R) · ${b.skipped_extended} extended breakouts skipped · trades in scanner_output/backtest_trades.csv</div><div id="eq" style="height:180px;margin:0 8px 10px"></div>`;
  if(window.LightweightCharts&&b.equity?.length){const el=$('#eq');btChart=LightweightCharts.createChart(el,{width:el.clientWidth,height:180,layout:{background:{color:CTH().bg},textColor:CTH().tx,fontSize:10},grid:{vertLines:{visible:false},horzLines:{color:CTH().gr}},rightPriceScale:{borderColor:CTH().bd},timeScale:{borderColor:CTH().bd}});
    const s=btChart.addAreaSeries({lineColor:'#22c55e',topColor:'rgba(34,197,94,.25)',bottomColor:'rgba(34,197,94,0)',lineWidth:2});s.setData(b.equity);btChart.timeScale().fitContent()}}
function setBusy(st){const busy=st.running;$('#scanbtn').disabled=busy;$('#btbtn').disabled=busy;$('#smcbtn').disabled=busy;$('#flowbtn').disabled=busy;$('#prog').style.display=busy||st.error?'block':'none';
  $('#progmsg').textContent=st.error?('Error: '+st.error):`${st.job==='backtest'?'Backtest':st.job==='smc'?'SMC scan':st.job==='flow'?'Order flow':'Scan'}: ${st.msg}`;
  $('#progbar').style.width=st.total?Math.round(100*st.done/st.total)+'%':'8%'}
function toast(html,ms){const t=$('#toast');t.innerHTML=html;t.classList.add('on');clearTimeout(t._h);t._h=setTimeout(()=>t.classList.remove('on'),ms||7000)}
const istHM=ms=>new Date(ms).toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit',hour12:false,timeZone:'Asia/Kolkata'});
const istDay=ms=>new Date(ms).toLocaleDateString('en-IN',{weekday:'short',timeZone:'Asia/Kolkata'});
function renderAuto(){const a=AUTOST;if(!a)return;const auto=a.mode==='auto';if(typeof renderSmcAuto==='function')renderSmcAuto();
  $('#autotgl').checked=auto;$('#tl-m').classList.toggle('on',!auto);$('#tl-a').classList.toggle('on',auto);
  $('#ivl').style.display=auto?'flex':'none';$('#nextlbl').style.display=auto?'inline':'none';
  document.querySelectorAll('#ivl button').forEach(b=>b.classList.toggle('on',b.dataset.i===a.interval));
  $('#scanbtn').textContent=auto?'Scan now':'Run scan';$('#scanbtn').className=auto?'ghost':'';tickNext()}
function tickNext(){const a=AUTOST,el=$('#nextlbl');if(!a||a.mode!=='auto')return;
  if(STATUS&&STATUS.running&&STATUS.job==='scan'){el.innerHTML='<span class="livedot"></span>scanning…';return}
  if(a.note){el.textContent=a.note;el.title=a.note;return}
  if(!a.next_run){el.textContent='';return}
  const ms=a.next_run-Date.now(),hm=istHM(a.next_run),day=istDay(a.next_run),today=istDay(Date.now());
  el.title=a.interval==='eod'?'End-of-day scan at 15:40 (Mon-Fri)':`Every ${a.interval} min, 9:15-15:30 Mon-Fri, + final scan 15:40`;
  if(ms>2*3600e3){el.textContent=`Next ${day!==today?day+' ':''}${hm}`+(a.market_open?'':' · market closed');return}
  const sec=Math.max(0,Math.round(ms/1000));el.innerHTML=`<span class="livedot"></span>Next ${hm} · ${Math.floor(sec/60)}:${String(sec%60).padStart(2,'0')}`}
setInterval(tickNext,1000);
let LASTSESS='';
async function refresh(){try{const st=await (await fetch('/api/status')).json();STATUS=st;AUTOST=st.auto;renderAuto();setBusy(st);
  if(st.condor){const f=$('#condorframe');if(!f.getAttribute('src'))f.setAttribute('src','/condor/')}
  if(SESS()!==LASTSESS){LASTSESS=SESS();renderMeta();const r=DATA&&SEL&&DATA.rows.find(x=>x.sym===SEL);if(r&&CMODE==='scan')snapLabel(r)}
  if(LASTFIN===null)LASTFIN=st.finished_at||0;
  else if(!st.running&&st.finished_at&&st.finished_at!==LASTFIN){LASTFIN=st.finished_at;await onJobDone(st)}}catch(e){}
  clearTimeout(LOOP);LOOP=setTimeout(refresh,STATUS&&STATUS.running?1000:3000)}
async function onJobDone(st){loadBroker();if(st.job==='backtest'){loadBacktest();return}
  if(st.job==='flow'){await loadFlow();if(FLOW)toast(`<b>Order flow updated</b> · ${FLOW.n} F&amp;O stocks<br><span class="pos">▲ ${FLOW.buy_pressure} buy</span> · <span class="neg">▼ ${FLOW.sell_pressure} sell pressure</span> · net ₹${Math.round(FLOW.net_flow).toLocaleString('en-IN')} cr`);return}
  if(st.job==='smc'){await smcFiles();await loadSmc();if(!SMC)return;const c=SMC.counts||{};
    toast(`<b>SMC scan done</b> · ${esc(SMC.interval)} · ${SMC.rows.length} setups<br>`+SMC_SET.filter(k=>c[k]).map(k=>`<span class="tag ${SCLS[k]}">${SLBL[k]} ${c[k]}</span>`).join(' '));return}
  const cur=$('#date').value,wasLatest=!cur||cur==='—'||cur===LATEST;const prev=new Set((DATA&&wasLatest?DATA.rows:[]).map(r=>r.sym));
  const ds=await loadDates(wasLatest?undefined:cur);if(!wasLatest)return;
  await loadResults(ds[0]);if(!DATA)return;
  NEWSET=new Set(prev.size?DATA.rows.filter(r=>!prev.has(r.sym)).map(r=>r.sym):[]);renderTable();
  const c=DATA.counts||{},nb=DATA.rows.filter(r=>NEWSET.has(r.sym));
  toast(`<b>${DATA.kind==='quick'?'Watchlist rescan':'Full scan'} done</b> · ${String(DATA.scan_time).slice(11,16)}<br>`+
    `<span class="pos">${c.BREAKOUT||0} breakout</span> · <span style="color:var(--btx)">${c.RETEST||0} retest</span> · <span style="color:var(--amber)">${c.NEAR||0} near</span>`+
    (nb.length?`<br><span class="newb">NEW</span> ${nb.slice(0,6).map(r=>`${esc(r.sym)} <span class="mut">(${r.status.toLowerCase()})</span>`).join(', ')}${nb.length>6?' …':''}`:''))}
$('#autotgl').onchange=async e=>{AUTOST=await post('/api/auto',{mode:e.target.checked?'auto':'manual'});renderAuto();
  toast(e.target.checked?`<b>Auto scan ON</b> · ${AUTOST.interval==='eod'?'end of day (15:40)':'every '+AUTOST.interval+' min'} during market hours`:'<b>Manual mode</b> · scans only when you click Run scan',3500);setTimeout(refresh,300)};
document.querySelectorAll('#ivl button').forEach(b=>b.onclick=async()=>{AUTOST=await post('/api/auto',{interval:b.dataset.i});renderAuto();setTimeout(refresh,300)});
const PH={'Content-Type':'application/json','X-Scanner':'1'};
async function post(path,body){const r=await fetch(path,{method:'POST',headers:PH,body:JSON.stringify(body||{})});return r.json().catch(()=>({}))}
async function start(path){await fetch(path,{method:'POST',headers:PH,body:'{}'});setBusy({running:true,job:path.includes('back')?'backtest':'scan',msg:'starting',done:0,total:0});setTimeout(refresh,250)}
$('#scanbtn').onclick=()=>start('/api/scan');$('#btbtn').onclick=()=>start('/api/backtest');
$('#date').onchange=e=>loadResults(e.target.value);$('#q').oninput=renderTable;$('#minsc').oninput=renderTable;
['cap','riskp'].forEach(id=>$('#'+id).oninput=e=>{store.set(id,e.target.value);renderTable();if(SEL)select(SEL)});

// ================= SMC TAB =================
const SMC_SET=['choch_bull','bos_bull','ob_retest','fvg_retest','fvg_new','choch_bear'];
const SLBL={choch_bull:'CHoCH ↑',bos_bull:'BOS ↑',ob_retest:'OB retest',fvg_retest:'FVG retest',fvg_new:'New FVG',choch_bear:'CHoCH ↓'};
const SCLS={choch_bull:'g',bos_bull:'b',ob_retest:'a',fvg_retest:'c',fvg_new:'c',choch_bear:'r'};
let SMC=null,SF='ALL',SSEL=null,schart=null,SSORT={k:null,d:-1},SCN=0;
const tagH=k=>`<span class="tag ${SCLS[k]}">${SLBL[k]}</span>`;
const zoneOf=r=>r.ob?{k:'OB',...r.ob}:r.fvg?{k:'FVG',...r.fvg}:null;
[['su','nifty200'],['siv','1d'],['ssw','2']].forEach(([id,d])=>{$('#'+id).value=store.get('smc_'+id,d);$('#'+id).onchange=e=>store.set('smc_'+id,e.target.value)});
const SCOLS=[
 ['sym','Symbol','l',r=>`${starH(r.sym,'smc')}<span class="sym">${esc(r.sym)}</span><span class="nm">${esc(r.name!==r.sym?r.name:'')}</span>${starInfo(r)}`],
 ['rank','Setup','l',r=>r.setups.map(tagH).join('')],
 ['close','Close','',r=>fmt(r.close)+`<div>${pct(r.chg,2)}</div>`],
 ['trend','Trend','l',r=>r.trend==='bull'?'<span class="pos">Up</span>':r.trend==='bear'?'<span class="neg">Down</span>':'<span class="mut">—</span>'],
 ['broke','Broke','',r=>fmt(r.broke)],
 ['zone_low','Zone','',r=>{const z=zoneOf(r);return z?`${fmt(z.low)}–${fmt(z.high)}<div class="mut">${z.k}</div>`:'—'}],
 ['stop','Stop','',r=>`<span class="neg">${fmt(r.stop)}</span>`],
 ['risk_pct','Risk','',r=>r.risk_pct==null?'—':`<span class="${r.risk_pct>10?'neg':''}">${fmt(r.risk_pct,1)}%</span>`],
 ['qty','Qty','',r=>{const q=r.stop==null?null:qty(r);return q==null?'—':q.toLocaleString('en-IN')}],
 ['t1','T1 (2R)','',r=>`<span class="pos">${fmt(r.t1)}</span>`],
 ['swing_high','Swing H','',r=>fmt(r.swing_high)],
 ['swing_low','Swing L','',r=>fmt(r.swing_low)],
];
function smcHead(){$('#shead').innerHTML=SCOLS.map(([k,l,c])=>`<th class="${c}" data-k="${k}">${l}${SSORT.k===k?(SSORT.d>0?' ▲':' ▼'):''}</th>`).join('');
  document.querySelectorAll('#shead th').forEach(th=>th.onclick=()=>{const k=th.dataset.k;SSORT=SSORT.k===k?{k,d:-SSORT.d}:{k,d:['sym','rank','trend'].includes(k)?1:-1};smcTable()})}
function smcTabs(){const c=SMC?.counts||{},all=(SMC?.rows||[]).length;
  $('#stabs').innerHTML=[['ALL','All',all],...SMC_SET.map(k=>[k,SLBL[k],c[k]||0]),['STAR','★ Starred',nstars()]].map(([k,l,n])=>`<button data-f="${k}" class="${SF===k?'on':''} ${k==='STAR'?'stab':''}">${l}<span class="n">${n}</span></button>`).join('');
  document.querySelectorAll('#stabs button').forEach(b=>b.onclick=()=>{SF=b.dataset.f;smcTabs();smcTable()})}
function smcRows(){let rs=(SMC?.rows||[]).slice();const q=$('#sq').value.trim().toUpperCase();
  if(SF==='STAR')rs=rs.filter(r=>STARS[r.sym]);else if(SF!=='ALL')rs=rs.filter(r=>r.setups.includes(SF));
  if(q)rs=rs.filter(r=>r.sym.includes(q)||(r.name||'').toUpperCase().includes(q));
  if(SSORT.k){const k=SSORT.k;rs.sort((a,b)=>{let x=k==='qty'?qty(a):a[k],y=k==='qty'?qty(b):b[k];if(x==null)return 1;if(y==null)return -1;return (x>y?1:x<y?-1:0)*SSORT.d})}
  return rs}
function smcTable(){smcHead();const rs=smcRows();$('#sshown').textContent=`${rs.length} shown`;
  if(!SMC){$('#sbody').innerHTML=`<tr><td colspan="${SCOLS.length}" class="empty">No SMC scan yet. Pick a list and candle size, then click <b>Run SMC scan</b>.</td></tr>`;return}
  const xs=SF==='STAR'?xstarRows(new Set(rs.map(r=>r.sym)),SCOLS.length,'smc'):'';
  if(!rs.length&&!xs){$('#sbody').innerHTML=`<tr><td colspan="${SCOLS.length}" class="empty">${SF==='STAR'?'No starred stocks yet – click ☆ next to a symbol to watch it later.':'No setups match.'}</td></tr>`;return}
  $('#sbody').innerHTML=rs.map(r=>`<tr data-s="${esc(r.sym)}" class="${SSEL===r.sym?'sel':''}">${SCOLS.map(([k,l,c,f])=>`<td class="${c}">${f(r)}</td>`).join('')}</tr>`).join('')+xs;
  document.querySelectorAll('#sbody tr[data-s]').forEach(tr=>tr.onclick=()=>smcSelect(tr.dataset.s))}
const IVL={'1d':'Daily','1h':'1 hour','15m':'15 min','5m':'5 min'};
const ULBL={nifty50:'Nifty 50',nifty100:'Nifty 100',nifty200:'Nifty 200',nifty500:'Nifty 500',midcap150:'Midcap 150',smallcap250:'Smallcap 250',fno:'F&O',all:'All NSE EQ',breakout:'breakout scan',custom:'your symbols'};
function smcMeta(){if(!SMC){$('#smeta').textContent='';return}
  $('#smeta').textContent=`${IVL[SMC.interval]||SMC.interval} candles · ${ULBL[SMC.universe_name]||SMC.universe_name}: ${SMC.scanned_liquid} liquid of ${SMC.universe} · last candle ${SMC.data_date} · ${SMC.source}${SMC.live?' (live candle)':''} · swing ${SMC.opts?.swing} · scanned ${String(SMC.scan_time).slice(0,16)} · ${SMC.secs}s`}
async function smcFiles(sel){try{const raw=await (await fetch('/api/smc/files')).json(),fs=raw.map(x=>typeof x==='string'?{f:x,date:x.slice(0,10),iv:x.split('_')[1],u:''}:x);
  const lab=x=>`${dmy(x.date)} · ${IVL[x.iv]||esc(x.iv)}${x.u?' · '+(ULBL[x.u]||esc(x.u)):''}`;
  $('#sfile').innerHTML=fs.length?fs.map(x=>`<option value="${esc(x.f)}" ${x.f===sel?'selected':''}>${lab(x)}</option>`).join(''):'<option value="">—</option>';return fs.map(x=>x.f)}catch(e){return[]}}
function renderSmcAuto(){const a=AUTOST;if(!a)return;const on=!!a.smc_auto;$('#sauto').checked=on;$('#sautol').classList.toggle('on',on);
  const el=$('#snext');if(!on){el.textContent='';el.title='';return}
  const o=a.smc_opts||{},what=`${ULBL[o.universe]||o.universe||'Nifty 200'} · ${IVL[o.interval]||'Daily'}`;
  el.innerHTML=a.smc_note?`<span class="neg">${esc(a.smc_note)}</span>`:(a.smc_last===a.smc_due?`✓ ${dmy(a.smc_last)} saved · next ${istDay(a.smc_next)} ${istHM(a.smc_next)}`:`next ${istDay(a.smc_next)} ${istHM(a.smc_next)}`);
  el.title='Auto daily SMC: '+what+(a.smc_last?' · last auto scan '+a.smc_last:'')}
$('#sauto').onchange=async e=>{AUTOST=await post('/api/smc/auto',{on:e.target.checked,opts:{universe:$('#su').value,interval:$('#siv').value,swing:+$('#ssw').value,symbols:$('#ssyms').value.trim()}});
  renderSmcAuto();toast(e.target.checked?'<b>Auto daily SMC ON</b> · runs every trading day at 15:45 with these settings and saves each day (pick it in Result)':'<b>Auto daily SMC OFF</b>',4500)};
async function loadSmc(f){const r=await fetch('/api/smc'+(f?'?f='+encodeURIComponent(f):''));SMC=r.ok?await r.json():null;if(SMC&&!SMC.rows)SMC=null;
  smcMeta();smcTabs();smcTable();if(!SMC)return;const first=smcRows()[0];
  if(SSEL&&SMC.rows.find(x=>x.sym===SSEL))smcSelect(SSEL);else if(first)smcSelect(first.sym)}
function smcSelect(sym){SSEL=sym;const r=SMC.rows.find(x=>x.sym===sym);if(!r)return;
  document.querySelectorAll('#sbody tr').forEach(tr=>tr.classList.toggle('sel',tr.dataset.s===sym));
  $('#ssym').innerHTML=symHead(r,'smc');
  $('#sstat').innerHTML=r.setups.map(tagH).join('');
  const tvi={'1d':'D','1h':'60','15m':'15','5m':'5'}[SMC.interval]||'D';
  $('#slinks').innerHTML=`<a target="_blank" href="https://www.tradingview.com/chart/?symbol=NSE:${encodeURIComponent(r.sym)}&interval=${tvi}">TradingView ↗</a>`;
  const z=zoneOf(r),q=r.stop==null?null:qty(r);
  $('#sinfo').innerHTML=`${IVL[SMC.interval]} · last candle <b>${esc(r.last_date)}</b>`+(z?` · ${z.k} zone from <b>${esc(z.date)}</b>`:'');
  const K=[['Close',fmt(r.close)],['Trend',r.trend==='bull'?'<span class="pos">Up</span>':r.trend==='bear'?'<span class="neg">Down</span>':'—'],['Broke',fmt(r.broke)],
   ['Zone',z?`${fmt(z.low)}–${fmt(z.high)} <span class="mut">${z.k}</span>`:'—'],
   ['Entry',fmt(r.entry)],['Stop',`<span class="neg">${fmt(r.stop)}</span>`],['T1 · 2R',`<span class="pos">${fmt(r.t1)}</span>`],['Risk',r.risk_pct==null?'—':fmt(r.risk_pct,1)+'%'],
   ['Qty @ risk',q==null?'—':q.toLocaleString('en-IN')],['Swing high',fmt(r.swing_high)],['Swing low',fmt(r.swing_low)],['Avg vol (20)',Number(r.avg_vol).toLocaleString('en-IN')]];
  $('#skv').innerHTML=K.map(([a,b])=>`<div><span>${a}</span><b>${b}</b></div>`).join('');
  const notes=[];if(r.setups.includes('choch_bear'))notes.push('Bearish CHoCH: structure just turned down. Not a long setup.');
  if(r.risk_pct>10)notes.push('Risk above 10%: the stop is far away.');if(r.stop==null)notes.push('No stop below the price yet (no zone or swing low under it).');
  $('#snote').innerHTML=notes.length?`<div class="note">${esc(notes.join(' '))}</div>`:'';
  drawSmc(r);loadFund(r.sym,'#sfund');loadDeliv(r.sym,'#sdlv')}
function drawSmc(r){const el=$('#smcchart');if(schart){schart.remove();schart=null}
  if(!window.LightweightCharts){el.innerHTML='<div class="empty">Chart library did not load (needs internet for the CDN).</div>';return}
  el.innerHTML='';const d=r.chart,intra=SMC.interval!=='1d';
  schart=LightweightCharts.createChart(el,{width:el.clientWidth||600,height:el.clientHeight||420,layout:{background:{color:CTH().bg},textColor:CTH().tx,fontSize:11},
    grid:{vertLines:{color:CTH().gr},horzLines:{color:CTH().gr}},rightPriceScale:{borderColor:CTH().bd},
    timeScale:{borderColor:CTH().bd,timeVisible:intra,secondsVisible:false},crosshair:{mode:0}});
  const cs=schart.addCandlestickSeries({upColor:'#3b82f6',downColor:'#ec4899',borderVisible:false,wickUpColor:'#3b82f6',wickDownColor:'#ec4899'});
  cs.setData(d.t.map((t,i)=>({time:t,open:d.o[i],high:d.h[i],low:d.l[i],close:d.c[i]})));
  const vs=schart.addHistogramSeries({priceScaleId:'vol',priceFormat:{type:'volume'},lastValueVisible:false,priceLineVisible:false});
  schart.priceScale('vol').applyOptions({scaleMargins:{top:.83,bottom:0}});
  vs.setData(d.t.map((t,i)=>({time:t,value:d.v[i],color:d.c[i]>=d.o[i]?'rgba(59,130,246,.35)':'rgba(236,72,153,.35)'})));
  [['e20','#f59e0b'],['e50','#22d3ee']].forEach(([k,col])=>{if(!d[k])return;const s=schart.addLineSeries({color:col,lineWidth:1,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false});
    s.setData(d.t.map((t,i)=>d[k][i]==null?null:{time:t,value:d[k][i]}).filter(Boolean))});
  const pl=(p,c,t,s,w)=>p!=null&&cs.createPriceLine({price:p,color:c,lineWidth:w||1,lineStyle:s,axisLabelVisible:true,title:t});
  pl(r.stop,'#ef4444','Stop',2);pl(r.t1,'#22c55e','2R',2);
  SDRAW=smcOverlay(el,cs,schart,r.draw||{});
  SCN=d.t.length;fitSmc()}

// LuxAlgo / Flux style drawing layer over the SMC chart (canvas, redrawn on scroll / zoom / resize)
const SLAYERS=JSON.parse(store.get('smc_layers','{"structure":true,"swings":true,"ob":true,"fvg":true,"levels":true}'));
let SDRAW=null;
const SCOL={bull:'#089981',bear:'#f23645',obBull:'rgba(41,98,255,.22)',obBullE:'rgba(41,98,255,.65)',obBear:'rgba(242,54,69,.18)',obBearE:'rgba(242,54,69,.6)',
  fvgBull:'rgba(8,153,129,.30)',fvgBear:'rgba(242,54,69,.26)'};
function smcOverlay(el,cs,ch,dr){const cv=document.createElement('canvas');cv.style.cssText='position:absolute;left:0;top:0;pointer-events:none;z-index:3';el.appendChild(cv);
  const ts=ch.timeScale();let raf=0;
  const draw=()=>{raf=0;if(ch!==schart)return;const W=ts.width(),Hh=el.clientHeight-ts.height(),dpr=window.devicePixelRatio||1;
    if(W<=0||Hh<=0)return;cv.width=W*dpr;cv.height=Hh*dpr;cv.style.width=W+'px';cv.style.height=Hh+'px';
    const g=cv.getContext('2d');g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,W,Hh);g.save();g.beginPath();g.rect(0,0,W,Hh);g.clip();
    const X=t=>t==null?W:ts.timeToCoordinate(t),Y=p=>cs.priceToCoordinate(p);
    g.font='600 10px "Segoe UI",Arial,sans-serif';g.textBaseline='alphabetic';
    if(SLAYERS.ob||SLAYERS.fvg)(dr.boxes||[]).forEach(b=>{if(!SLAYERS[b.type])return;const x0=X(b.t0),x1=X(b.t1),y0=Y(b.hi),y1=Y(b.lo);
      if(x0==null||y0==null||y1==null)return;const ob=b.type==='ob',bu=b.dir==='bull';
      g.fillStyle=ob?(bu?SCOL.obBull:SCOL.obBear):(bu?SCOL.fvgBull:SCOL.fvgBear);g.fillRect(x0,y0,(x1??W)-x0,y1-y0);
      if(ob){g.strokeStyle=bu?SCOL.obBullE:SCOL.obBearE;g.lineWidth=1;g.strokeRect(x0+.5,y0+.5,(x1??W)-x0-1,y1-y0-1)}
      const txt=ob?b.label+' '+(bu?'Bull':'Bear')+' OB':'FVG';if(Math.abs(y1-y0)>=11){g.fillStyle=ob?(LT()?'rgba(13,22,32,.78)':'rgba(230,233,239,.85)'):(bu?(LT()?'#0f766e':'#5eead4'):(LT()?'#b91c1c':'#fca5a5'));
        g.textAlign='center';const cx=Math.min(Math.max((x0+(x1??W))/2,x0+50),W-60);g.fillText(txt,cx,(y0+y1)/2+3.5)}});
    if(SLAYERS.levels)(dr.levels||[]).forEach(l=>{const x0=X(l.t0),y=Y(l.p);if(x0==null||y==null)return;const c=l.dir==='bull'?SCOL.bull:SCOL.bear;
      g.strokeStyle=c;g.lineWidth=1;g.setLineDash([]);g.beginPath();g.moveTo(x0,y+.5);g.lineTo(W,y+.5);g.stroke();
      g.fillStyle=c;g.textAlign='right';g.fillText(l.label,W-4,l.dir==='bull'?y+12:y-4)});
    if(SLAYERS.structure)(dr.lines||[]).forEach(l=>{const x0=X(l.t0),x1=X(l.t1),y=Y(l.p);if(x0==null||x1==null||y==null)return;
      const c=l.dir==='bull'?SCOL.bull:SCOL.bear;g.strokeStyle=c;g.lineWidth=1;g.setLineDash(l.kind==='choch'?[]:[4,3]);
      g.beginPath();g.moveTo(x0,y+.5);g.lineTo(x1,y+.5);g.stroke();g.setLineDash([]);
      g.fillStyle=c;g.textAlign='center';g.fillText(l.kind==='choch'?'CHoCH':'BOS',(x0+x1)/2,l.dir==='bull'?y-4:y+12)});
    if(SLAYERS.swings)(dr.swings||[]).forEach(sw=>{const x=X(sw.t),y=Y(sw.p);if(x==null||y==null)return;
      g.fillStyle=sw.label==='HH'||sw.label==='HL'?SCOL.bull:SCOL.bear;g.textAlign='center';g.fillText(sw.label,x,sw.hi?y-6:y+15)});
    g.restore()};
  const req=()=>{if(!raf)raf=requestAnimationFrame(draw)};
  ts.subscribeVisibleLogicalRangeChange(req);ts.subscribeSizeChange(req);ch.subscribeCrosshairMove(req);
  setTimeout(req,0);return req}
function smcBig(on){$('#view-smc').classList.toggle('big',on);$('#sbig').textContent=on?'⤡ Back to list':'⤢ Expand';
  if(schart){const el=$('#smcchart');schart.applyOptions({width:el.clientWidth,height:el.clientHeight});fitSmc();if(SDRAW)SDRAW()}}
$('#sbig').onclick=()=>smcBig(!$('#view-smc').classList.contains('big'));
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('#view-smc').classList.contains('big'))smcBig(false)});
function smcLayersUI(){const L=[['structure','BOS / CHoCH'],['swings','HH / HL'],['ob','Order blocks'],['fvg','FVG'],['levels','Strong / Weak']];
  $('#slayers').innerHTML=L.map(([k,l])=>`<button data-k="${k}" class="${SLAYERS[k]?'on':''}">${l}</button>`).join('');
  document.querySelectorAll('#slayers button').forEach(b=>b.onclick=()=>{SLAYERS[b.dataset.k]=!SLAYERS[b.dataset.k];store.set('smc_layers',JSON.stringify(SLAYERS));smcLayersUI();if(SDRAW)SDRAW()})}
function fitSmc(){if(schart&&SCN){const big=$('#view-smc').classList.contains('big'),k=Math.min(SCN,big?SCN:120);
  schart.timeScale().setVisibleLogicalRange({from:SCN-k-1,to:SCN-1+Math.max(6,Math.round(k*.08))})}}
new ResizeObserver(()=>{if(schart){const w=$('#smcchart').clientWidth;if(w){schart.applyOptions({width:w,height:$('#smcchart').clientHeight||420});if(SDRAW)SDRAW()}}}).observe($('#smcchart'));
$('#sq').oninput=smcTable;$('#sfile').onchange=e=>loadSmc(e.target.value);
$('#smcbtn').onclick=async()=>{const body={universe:$('#su').value,interval:$('#siv').value,swing:+$('#ssw').value,symbols:$('#ssyms').value.trim()};
  const r=await post('/api/smc/scan',body);if(r.error){toast('<b>SMC scan</b> · '+esc(r.error));return}
  if(!r.started){toast('Another scan is running – try again when it finishes.',3500);return}
  setBusy({running:true,job:'smc',msg:'starting',done:0,total:0});setTimeout(refresh,250)};
const HASHV={'#condor':'condor','#ob':'ob','#positions':'pos','#settings':'set','#radar':'radar'};
let VIEW=HASHV[location.hash]||store.get('view','bo');
window.addEventListener('hashchange',()=>{const v=HASHV[location.hash];if(v&&VIEW!==v)setView(v)});
function setView(v){if(!['bo','smc','flow','condor','ob','pos','set','radar'].includes(v))v='bo';VIEW=v;if(v!=='set')store.set('view',v);document.querySelectorAll('#views button').forEach(b=>b.classList.toggle('on',b.dataset.v===v));
  $('#view-bo').style.display=v==='bo'?'':'none';$('#view-smc').style.display=v==='smc'?'':'none';$('#view-flow').style.display=v==='flow'?'':'none';
  $('#view-condor').style.display=v==='condor'?'':'none';$('#view-ob').style.display=v==='ob'?'':'none';$('#view-radar').style.display=v==='radar'?'':'none';
  $('#view-pos').style.display=v==='pos'?'':'none';$('#view-set').style.display=v==='set'?'':'none';$('#mstat').classList.toggle('on',v==='set');
  document.querySelectorAll('.bo-only').forEach(e=>e.style.display=v==='bo'?'':'none');
  document.querySelectorAll('.nocondor').forEach(e=>e.style.display=['condor','ob','pos','set','radar'].includes(v)?'none':'');
  const hh={condor:'#condor',ob:'#ob',pos:'#positions',set:'#settings',radar:'#radar'}[v]||'';if(location.hash!==hh)history.replaceState(null,'',location.pathname+location.search+hh);
  sizeHdr();
  if(v==='condor'){const f=$('#condorframe');if(!f.getAttribute('src'))f.setAttribute('src','/condor/')}
  else if(v==='radar'){const f=$('#radarframe');if(!f.getAttribute('src'))f.setAttribute('src','/radar/')}
  else if(v==='ob'){const f=$('#obframe');if(!f.getAttribute('src'))f.setAttribute('src','/ob/')}
  else if(v==='pos'){posLoad()}else if(v==='set'){setLoad()}
  else if(v==='flow'){if(!FLOW)loadFlow();else flowCards()}else if(v==='smc'){if(SSEL&&SMC)smcSelect(SSEL)}else if(SEL&&DATA)select(SEL)}
document.querySelectorAll('#views button').forEach(b=>b.onclick=()=>setView(b.dataset.v));
['cap','riskp'].forEach(id=>$('#'+id).addEventListener('input',()=>{if(SMC){smcTable();if(SSEL)smcSelect(SSEL)}}));
// ================= COMPANY PANEL (results + shareholding + ratios) =================
const FUNDC={};
const fnum=v=>{const x=parseFloat(String(v??'').replace(/[,%₹\s]/g,''));return isNaN(x)?null:x};
const fcol=c=>{const m=/^([A-Za-z]{3})\w* (\d{4})$/.exec(c||'');return m?`${m[1]} '${m[2].slice(2)}`:esc(c)};
const RES_PICK=['Sales','Revenue','Expenses','Operating Profit','Financing Profit','OPM %','Financing Margin %','Net Profit','EPS in Rs'];
const RATIO_PICK=['Market Cap','Stock P/E','ROE','ROCE','Book Value','Dividend Yield','High / Low'];
function ftable(t,title,hold){
  if(!t||!t.rows||!t.rows.length)return `<div class="ftbl"><div class="ft">${title}</div><div class="mut" style="padding:8px 2px">Not available</div></div>`;
  const N=4,cols=t.cols.slice(-N),off=t.cols.length-cols.length;
  let rows=t.rows;if(!hold){const pk=rows.filter(r=>RES_PICK.includes(r[0]));if(pk.length)rows=pk}
  const body=rows.map(([lab,vals])=>{const v=vals.slice(off,off+cols.length);
    return `<tr><td class="l">${esc(lab.replace('EPS in Rs','EPS ₹'))}</td>`+v.map((x,i)=>{let cls='';
      if(hold&&i>0&&/%/.test(x)){const a=fnum(x),b=fnum(v[i-1]);if(a!=null&&b!=null&&Math.abs(a-b)>=0.01)cls=a>b?'pos':'neg'}
      else if(!hold&&/Profit|EPS/.test(lab)){const a=fnum(x);if(a!=null&&a<0)cls='neg'}
      return `<td class="${cls}">${esc(x||'—')}</td>`}).join('')+'</tr>'}).join('');
  let extra='';
  if(!hold&&t.cols.length>=5){const g=lab=>{const r=t.rows.find(r=>r[0]===lab);if(!r)return null;const a=fnum(r[1][t.cols.length-1]),b=fnum(r[1][t.cols.length-5]);
      return a==null||b==null||b<=0?null:(a/b-1)*100};
    const s=g('Sales')??g('Revenue'),p=g('Net Profit');const f=x=>x==null?'—':`<span class="${x>=0?'pos':'neg'}">${x>=0?'+':''}${x.toFixed(1)}%</span>`;
    extra=`<div class="fx">YoY (${fcol(t.cols[t.cols.length-1])} vs ${fcol(t.cols[t.cols.length-5])}): Sales ${f(s)} · Net profit ${f(p)}</div>`}
  return `<div class="ftbl"><div class="ft">${title}</div><table><thead><tr><th class="l"></th>${cols.map(c=>`<th>${fcol(c)}</th>`).join('')}</tr></thead><tbody>${body}</tbody></table>${extra}</div>`}
function fundHTML(f){
  const ratios=(f.ratios||[]).filter(r=>RATIO_PICK.includes(r[0])).map(([n,v])=>`<span class="fr"><i>${esc(n)}</i>${esc(v)}</span>`).join('');
  const unit=f.source==='Screener'?'₹ Cr':'₹ Cr (Yahoo)';
  return `<div class="fwrap">${ratios?`<div class="frs">${ratios}</div>`:''}<div class="fgrid">`+
    ftable(f.results,`Quarterly results · ${unit}${f.basis?' · '+esc(f.basis):''}`,false)+ftable(f.holding,'Shareholding %',true)+
    `</div><div class="fsrc">${f.stale?'<span class="stale">old copy (could not refresh)</span> · ':''}Source: <a target="_blank" href="${esc(f.url)}">${esc(f.source)} ↗</a> · fetched ${esc(f.fetched||'')}</div></div>`}
async function loadFund(sym,id){const box=$(id);if(!box)return;const body=box.querySelector('.fbody');
  const cur=()=>(id==='#fund'?SEL:SSEL)===sym;
  if(FUNDC[sym]){body.innerHTML=fundHTML(FUNDC[sym]);return}
  body.innerHTML='<div class="mut" style="padding:10px 14px">Loading results &amp; shareholding…</div>';
  try{const j=await (await fetch('/api/fund?sym='+encodeURIComponent(sym))).json();if(!j.error)FUNDC[sym]=j;if(!cur())return;
    body.innerHTML=j.error?`<div style="padding:10px 14px"><span class="neg">Company data not available: ${esc(j.error)}</span></div>`:fundHTML(j)}
  catch(e){if(cur())body.innerHTML='<div style="padding:10px 14px" class="neg">Company data failed to load</div>'}}
[['details.fund:not(.dlv)','fund_open'],['details.dlv','dlv_open']].forEach(([sel,key])=>document.querySelectorAll(sel).forEach(d=>{d.open=store.get(key,'1')==='1';
  d.addEventListener('toggle',()=>{store.set(key,d.open?'1':'0');document.querySelectorAll(sel).forEach(x=>{if(x!==d&&x.open!==d.open)x.open=d.open})})}));
// ---- delivery (NSE full bhavcopy), last 15 sessions
const DLVC={};
const qfmt=x=>x==null?'—':x>=1e7?(x/1e7).toFixed(2)+' Cr':x>=1e5?(x/1e5).toFixed(2)+' L':Number(x).toLocaleString('en-IN');
function dlvHTML(j){const mx=Math.max(...j.rows.map(r=>r.dpct||0),1);
  const rows=j.rows.map(r=>`<tr class="${r.dx>=2?'hi':''}"><td class="l">${dmy(r.date)}${r.series&&r.series!=='EQ'?` <span class="mut">${esc(r.series)}</span>`:''}</td>
    <td>${fmt(r.close)}</td><td>${r.chg==null?'—':pct(r.chg,2)}</td><td>${qfmt(r.qty)}</td><td>${qfmt(r.dqty)}</td>
    <td class="bar"><span class="dbar"><i style="width:${Math.round(60*(r.dpct||0)/mx)}px;${r.dpct>=60?'background:var(--green)':r.dpct<25?'background:#64748b':''}"></i>${r.dpct==null?'—':fmt(r.dpct,1)+'%'}</span></td>
    <td class="${r.dx>=2?'pos':r.dx<0.5?'mut':''}">${r.dx==null?'—':fmt(r.dx,1)+'×'}</td></tr>`).join('');
  const last=j.rows[0];
  return `<div class="fwrap"><div class="frs"><span class="fr"><i>Avg delivery</i>${fmt(j.avg_dpct,1)}%</span><span class="fr"><i>Avg delivered</i>${qfmt(j.avg_dqty)}</span><span class="fr"><i>Avg volume</i>${qfmt(j.avg_qty)}</span>`+
    (last?`<span class="fr"><i>Latest (${dmy(last.date)})</i><span class="${last.dpct>=j.avg_dpct?'pos':'neg'}">${fmt(last.dpct,1)}%</span></span>`:'')+`</div>
    <div class="ftbl"><table class="dt"><thead><tr><th class="l">Date</th><th>Close</th><th>Chg</th><th>Volume</th><th>Delivered</th><th>Deliv %</th><th>× avg</th></tr></thead><tbody>${rows}</tbody></table></div>
    <div class="fsrc">${j.missing_latest?'<span class="stale">Latest session not out yet: NSE posts it around 6 PM.</span> · ':''}<span style="box-shadow:inset 3px 0 0 var(--amber);padding-left:6px">amber</span> = delivered qty 2× the 15-session average · Source: NSE full bhavcopy (sec_bhavdata_full)</div></div>`}
async function loadDeliv(sym,id){const box=$(id);if(!box)return;const body=box.querySelector('.fbody');
  const cur=()=>(id==='#dlv'?SEL:SSEL)===sym,c=DLVC[sym];
  if(c&&Date.now()-c.t<10*60e3){body.innerHTML=dlvHTML(c.j);return}
  body.innerHTML='<div class="mut" style="padding:10px 14px">Loading delivery data from NSE… (the first time downloads 15 daily files, ~20 s)</div>';
  try{const j=await (await fetch('/api/delivery?sym='+encodeURIComponent(sym))).json();if(!j.error)DLVC[sym]={t:Date.now(),j};if(!cur())return;
    body.innerHTML=j.error?`<div style="padding:10px 14px"><span class="neg">Delivery data not available: ${esc(j.error)}</span></div>`:dlvHTML(j)}
  catch(e){if(cur())body.innerHTML='<div style="padding:10px 14px" class="neg">Delivery data failed to load</div>'}}

// ================= ORDER FLOW TAB =================
let FLOW=null,FLOWT=0,FPAUSE=store.get('flow_pause','0')==='1',FIO=null;
const FG='#22c55e',FR='#ef4444';
const crf=x=>x==null?'—':(Math.abs(x)>=100?Math.round(x).toLocaleString('en-IN'):Number(x).toFixed(Math.abs(x)>=10?1:2));
const sgn=x=>(x>0?'+':'')+crf(x);
function flowStats(){const f=FLOW;if(!f)return;
  const st=new Date((f.scan_time||'').replace(' ','T')+'+05:30');
  $('#fpulsek').textContent='MARKET PULSE · '+(isNaN(st)?f.scan_time:st.toLocaleString('en-IN',{day:'numeric',month:'short',hour:'numeric',minute:'2-digit',timeZone:'Asia/Kolkata'}).toUpperCase());
  const ix=Object.fromEntries((f.indices||[]).map(i=>[i.name,i]));
  const card=(k,v,sub,cls)=>`<div class="fst"><span>${k}</span><b>${v}</b><i class="${cls||''}">${sub}</i></div>`;
  const ic=n=>{const i=ix[n];return i?card(n,fmt(i.value,n==='India VIX'?2:0),n==='India VIX'?i.tag:(i.chg>=0?'+':'')+fmt(i.chg)+'%',n==='India VIX'?'mut':(i.chg>=0?'pos':'neg')):card(n,'—','','mut')};
  $('#fstats').innerHTML=card('Mood',`${f.mood}<small>/100</small>`,f.mood_tag,f.mood>=55?'pos':f.mood<=45?'neg':'mut')+ic('NIFTY')+ic('BANKNIFTY')+ic('India VIX');
  $('#fchip').innerHTML=f.market_open?'<span class="livedot"></span>Live · 5-minute candles':'Market closed · showing last session’s close';
  $('#fbreadth').innerHTML=`Breadth <b>${f.up} up</b> · <b>${f.down} down</b> · net flow <b class="${f.net_flow>=0?'pos':'neg'}">${f.net_flow>=0?'+':'−'}₹${Math.abs(Math.round(f.net_flow)).toLocaleString('en-IN')} cr</b>`;
  $('#fstat').innerHTML=`<div><span class="dot ${f.market_open?'on':''}"></span>${f.market_open?'LIVE · LATEST SESSION':'MARKET CLOSED · LAST SESSION'}</div><div class="sub">${esc(f.asof)} IST · ${f.n} stocks · 5m candles · ${f.secs}s</div>`;
  $('#fpress').innerHTML=`<div class="pos">▲ ${f.buy_pressure} BUY PRESSURE</div><div class="neg">▼ ${f.sell_pressure} SELL PRESSURE</div>`}
function flowDiagram(){const f=FLOW,svg=$('#fsvg');if(!f){svg.innerHTML='';return}
  const S=Object.fromEntries(f.stocks.map(s=>[s.sym,s])),secs=f.top.map(n=>f.sectors.find(g=>g.name===n)).filter(Boolean),rs=f.right.map(s=>S[s]).filter(Boolean);
  const mx=Math.max(...secs.map(g=>Math.abs(g.flow||0)),1e-9),ms=Math.max(...rs.map(s=>Math.abs(s.flow||0)),1e-9);
  const rowY=(k,n)=>(520-n*58-(n-1)*22)/2+k*80;
  const cx=170,cy=260,R=104,SX=430,SW=330,TX=860,TW=300,H=58;
  let h=`<defs><radialGradient id="fmg" cx="50%" cy="45%" r="60%"><stop offset="0" stop-color="${LT()?'#f1efff':'#2a2f5a'}"/><stop offset="1" stop-color="${LT()?'#dcd8fb':'#151a33'}"/></radialGradient>
    <filter id="fglow"><feGaussianBlur stdDeviation="2.2"/></filter></defs>`;
  const path=(x1,y1,x2,y2)=>{const m=(x1+x2)/2;return `M${x1},${y1} C${m},${y1} ${m},${y2} ${x2},${y2}`};
  secs.forEach((g,k)=>{const y=rowY(k,secs.length)+H/2,col=g.flow>=0?FG:FR,w=3+11*Math.abs(g.flow)/mx,d=path(cx+R-4,cy,SX,y);
    h+=`<path d="${d}" stroke="${col}" stroke-opacity=".18" stroke-width="${w.toFixed(1)}" fill="none" filter="url(#fglow)"/>
        <path d="${d}" class="fpath" stroke="${col}" stroke-opacity=".75" stroke-width="2" fill="none"/>`});
  rs.forEach(s=>{const k=secs.findIndex(g=>g.name===s.sector),k2=rs.indexOf(s);if(k<0)return;
    const y1=rowY(k,secs.length)+H/2,y2=rowY(k2,rs.length)+H/2,col=s.flow>=0?FG:FR,d=path(SX+SW,y1,TX,y2),dur=(3.2+k2*0.35).toFixed(2);
    h+=`<g class="fln" data-s="${esc(s.sym)}"><path d="${d}" stroke="${col}" stroke-opacity=".22" stroke-width="2" fill="none"/>
      <path d="${d}" class="fpath" stroke="${col}" stroke-opacity=".8" stroke-width="2" fill="none"/>
      <circle r="4.5" fill="${col}"><animateMotion dur="${dur}s" repeatCount="indefinite" path="${d}"/></circle></g>`});
  h+=`<circle cx="${cx}" cy="${cy}" r="${R+12}" fill="none" stroke="#6d5dfc" stroke-opacity=".18" stroke-dasharray="2 5"/>
    <circle cx="${cx}" cy="${cy}" r="${R}" fill="url(#fmg)" stroke="#7c6cff" stroke-opacity=".6" stroke-width="1.5"/>
    <text x="${cx}" y="${cy-10}" text-anchor="middle" class="fmk1">NSE</text><text x="${cx}" y="${cy+24}" text-anchor="middle" class="fmk2">MARKET</text>
    <text x="${cx}" y="${cy+56}" text-anchor="middle" class="fmk3">${f.n} F&amp;O STOCKS</text>`;
  secs.forEach((g,k)=>{const y=rowY(k,secs.length),col=g.flow>=0?FG:FR;
    h+=`<g class="fsec" data-sec="${esc(g.name)}"><rect x="${SX}" y="${y}" width="${SW}" height="${H}" rx="6" fill="${LT()?'#ffffff':'#111a2b'}" stroke="${col}" stroke-opacity=".55"/>
      <text x="${SX+20}" y="${y+26}" class="fbn">${esc(g.name.toUpperCase())}</text>
      <text x="${SX+SW-18}" y="${y+26}" text-anchor="end" class="fbc" fill="${(g.chg||0)>=0?FG:FR}">${(g.chg||0)>=0?'+':''}${fmt(g.chg)}%</text>
      <text x="${SX+20}" y="${y+46}" class="fbs">${g.n} F&amp;O STOCKS · ${g.flow>=0?'INFLOW':'OUTFLOW'} EST. ${g.flow>=0?'+':'−'}₹${crf(Math.abs(g.flow))} CR</text></g>`});
  rs.forEach((s,k)=>{const y=rowY(k,rs.length),col=s.flow>=0?FG:FR,bw=Math.max(14,130*Math.abs(s.flow)/ms);
    h+=`<g class="fstk" data-s="${esc(s.sym)}"><rect x="${TX}" y="${y}" width="${TW}" height="${H}" rx="6" fill="${LT()?'#ffffff':'#111a2b'}" stroke="${col}" stroke-opacity=".55"/>
      <text x="${TX+20}" y="${y+28}" class="fbn">${esc(s.sym)}</text>
      <text x="${TX+TW-18}" y="${y+28}" text-anchor="end" class="fbc" fill="${(s.chg||0)>=0?FG:FR}">${(s.chg||0)>=0?'+':''}${fmt(s.chg)}%</text>
      <rect x="${TX+20}" y="${y+40}" width="${bw.toFixed(0)}" height="3" rx="1.5" fill="${col}" fill-opacity=".8"/></g>`});
  svg.innerHTML=h;if(FPAUSE)svg.pauseAnimations();
  svg.querySelectorAll('.fsec').forEach(e=>e.onclick=()=>{$('#fsec').value=e.dataset.sec;flowCards();$('.fctrl').scrollIntoView({behavior:'smooth',block:'start'})});
  svg.querySelectorAll('.fstk').forEach(e=>{const s=S[e.dataset.s];
    e.onmouseenter=ev=>{svg.querySelectorAll('.fln').forEach(l=>l.classList.toggle('dim',l.dataset.s!==s.sym));const t=$('#ftip'),box=svg.getBoundingClientRect(),r=e.getBoundingClientRect();
      const ob=(o,l)=>o?`${l} ${fmt(o.lo)}–${fmt(o.hi)} <span class="mut">${o.status}</span>`:`${l} —`;
      t.innerHTML=`<b>${esc(s.sym)}</b> <span class="mut">${esc(s.sector)}</span><br>LTP <b>${fmt(s.ltp)}</b> <span class="${s.chg>=0?'pos':'neg'}">${s.chg>=0?'+':''}${fmt(s.chg)}%</span><br>Flow <b class="${s.flow>=0?'pos':'neg'}">${sgn(s.flow)} cr</b> · turnover ₹${crf(s.turnover)} cr<br>${ob(s.buy_ob,'<span class="pos">Buy OB</span>')}<br>${ob(s.sell_ob,'<span class="neg">Sell OB</span>')}`;
      t.style.display='block';t.style.left=Math.max(0,r.left-box.left-230)+'px';t.style.top=(r.top-box.top)+'px'};
    e.onmouseleave=()=>{svg.querySelectorAll('.fln').forEach(l=>l.classList.remove('dim'));$('#ftip').style.display='none'};
    e.onclick=()=>{$('#fsec').value='';$('#fq').value=s.sym;flowCards();$('.fctrl').scrollIntoView({behavior:'smooth',block:'start'})}})}
function flowSectors(){const f=FLOW,sel=$('#fsec'),cur=sel.value;
  sel.innerHTML='<option value="">All sectors</option>'+(f?f.sectors.slice().sort((a,b)=>a.name.localeCompare(b.name)).map(g=>`<option value="${esc(g.name)}">${esc(g.name)} (${g.n})</option>`).join(''):'');
  sel.value=cur}
function flowRows(){if(!FLOW)return[];let rs=FLOW.stocks.slice();const q=$('#fq').value.trim().toUpperCase(),sec=$('#fsec').value,k=$('#fsort').value;
  if(sec)rs=rs.filter(s=>s.sector===sec);if(q)rs=rs.filter(s=>s.sym.includes(q)||(s.name||'').toUpperCase().includes(q));
  const by={flow:s=>-Math.abs(s.flow||0),ob:s=>-(s.ob_strength||0),near:s=>s.near_untested??1e9,chg:s=>-(s.chg??-1e9),az:s=>s.sym};
  rs.sort((a,b)=>{const x=by[k](a),y=by[k](b);return x<y?-1:x>y?1:0});return rs}
function obBox(o,side){const lab=side==='buy'?'BUY OB':'SELL OB';
  return `<div class="fob ${side}"><span>${lab} · ${o?o.status.toUpperCase():'NONE'}</span><b>${o?fmt(o.lo)+'–'+fmt(o.hi):'—'}</b></div>`}
function flowCards(){const box=$('#fcards');if(!FLOW){return}
  const rs=flowRows();$('#fcount').textContent=`${rs.length} / ${FLOW.n} F&O stocks`;
  if(!rs.length){box.innerHTML='<div class="empty">No stocks match.</div>';return}
  box.innerHTML=rs.map(s=>`<div class="fcard" data-s="${esc(s.sym)}">
    <div class="fch"><div><b class="fsym">${esc(s.sym)}</b><div class="sub">${esc(s.sector)}</div></div>
      <div class="r"><b>${fmt(s.ltp)}</b><div class="${(s.chg||0)>=0?'pos':'neg'}">${(s.chg||0)>=0?'+':''}${fmt(s.chg)}%</div>
      <div class="fmini">EST. FLOW <b class="${(s.flow||0)>=0?'pos':'neg'}">${sgn(s.flow)} cr</b></div></div></div>
    <div class="fcv"><canvas></canvas><div class="fload">Loading candle + order block chart…</div></div>
    <div class="ftime"><span>${esc(s.bars.t[0])}</span><span>${esc(s.bars.t[s.bars.t.length-1])} IST</span></div>
    <div class="fobs">${obBox(s.buy_ob,'buy')}${obBox(s.sell_ob,'sell')}</div>
    <div class="ffoot"><span>${s.session===FLOW.session&&FLOW.market_open?'Live session':'Latest session'}</span>
      <a target="_blank" href="https://www.nseindia.com/get-quotes/derivatives?symbol=${encodeURIComponent(s.sym)}" onclick="event.stopPropagation()">F&amp;O snapshot ↗</a></div></div>`).join('');
  const S=Object.fromEntries(FLOW.stocks.map(s=>[s.sym,s]));
  if(FIO)FIO.disconnect();
  FIO=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){const c=e.target;FIO.unobserve(c);drawFlowCard(c,S[c.dataset.s])}}),{rootMargin:'200px'});
  box.querySelectorAll('.fcard').forEach(c=>{FIO.observe(c);c.onclick=()=>window.open('https://www.tradingview.com/chart/?symbol=NSE:'+encodeURIComponent(c.dataset.s)+'&interval=5','_blank')})}
function drawFlowCard(card,s){if(!s)return;const wrap=card.querySelector('.fcv'),cv=wrap.querySelector('canvas'),ld=wrap.querySelector('.fload');
  const W=wrap.clientWidth,Hh=wrap.clientHeight,dpr=window.devicePixelRatio||1;if(!W)return;
  cv.width=W*dpr;cv.height=Hh*dpr;cv.style.width=W+'px';cv.style.height=Hh+'px';if(ld)ld.remove();card.dataset.drawn='1';
  const g=cv.getContext('2d');g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,W,Hh);
  const b=s.bars,n=b.c.length,VPW=64,PW=W-VPW-4;
  let lo=Math.min(...b.l),hi=Math.max(...b.h);(s.obs||[]).forEach(o=>{lo=Math.min(lo,o.lo);hi=Math.max(hi,o.hi)});
  const pad=(hi-lo)*.08||1;lo-=pad;hi+=pad;
  const Y=p=>6+(Hh-12)*(hi-p)/(hi-lo),step=PW/Math.max(n,1),X=i=>step*(i+.5);
  g.strokeStyle=LT()?'rgba(100,116,139,.12)':'rgba(148,163,184,.07)';g.lineWidth=1;for(let k=1;k<4;k++){const y=Math.round(Hh*k/4)+.5;g.beginPath();g.moveTo(0,y);g.lineTo(W,y);g.stroke()}
  (s.obs||[]).forEach(o=>{const c=o.side==='buy'?'34,197,94':'239,68,68',fade=o.status==='retested',x0=X(o.i)-step/2,y0=Y(o.hi),y1=Y(o.lo);
    g.fillStyle=`rgba(${c},${fade?.08:.2})`;g.fillRect(x0,y0,PW-x0,Math.max(2,y1-y0));
    g.strokeStyle=`rgba(${c},${fade?.35:.75})`;g.setLineDash(fade?[3,3]:[]);g.strokeRect(x0+.5,y0+.5,PW-x0-1,Math.max(2,y1-y0)-1);g.setLineDash([])});
  const bw=Math.max(1,Math.min(7,step*.6));
  for(let i=0;i<n;i++){const up=b.c[i]>=b.o[i],x=X(i);g.strokeStyle=g.fillStyle=up?FG:FR;
    g.beginPath();g.moveTo(Math.round(x)+.5,Y(b.h[i]));g.lineTo(Math.round(x)+.5,Y(b.l[i]));g.stroke();
    const y0=Y(Math.max(b.o[i],b.c[i])),y1=Y(Math.min(b.o[i],b.c[i]));g.fillRect(x-bw/2,y0,bw,Math.max(1,y1-y0))}
  const vp=s.vp,mxv=Math.max(...vp.buy.map((x,k)=>x+vp.sell[k]),1),nb=vp.buy.length,bh=(Y(vp.lo)-Y(vp.hi))/nb;
  for(let k=0;k<nb;k++){const y=Y(vp.lo)-(k+1)*bh,wb=(VPW-4)*vp.buy[k]/mxv,ws=(VPW-4)*vp.sell[k]/mxv;
    g.fillStyle='rgba(34,197,94,.45)';g.fillRect(W-wb-ws,y+.5,wb,Math.max(1,bh-1));g.fillStyle='rgba(239,68,68,.45)';g.fillRect(W-ws,y+.5,ws,Math.max(1,bh-1))}
  const mark=(x,y,col,up)=>{g.beginPath();g.arc(x,y,6.5,0,7);g.fillStyle=LT()?'#ffffff':'#0d131e';g.fill();g.lineWidth=1.6;g.strokeStyle=col;g.stroke();
    g.beginPath();g.moveTo(x,y+(up?3.5:-3.5));g.lineTo(x,y+(up?-3.5:3.5));g.moveTo(x-2.6,y+(up?-1:1));g.lineTo(x,y+(up?-3.5:3.5));g.lineTo(x+2.6,y+(up?-1:1));g.stroke();g.lineWidth=1};
  (s.obs||[]).forEach(o=>{const bu=o.side==='buy',col=bu?FG:FR;mark(X(o.i),bu?Y(o.lo)+9:Y(o.hi)-9,col,bu);
    if(o.rt!=null&&o.rt<n){g.beginPath();g.arc(X(o.rt),bu?Y(b.l[o.rt])+7:Y(b.h[o.rt])-7,4,0,7);g.strokeStyle=col;g.lineWidth=1.4;g.stroke();g.lineWidth=1}});
  const ly=Math.round(Y(s.ltp))+.5;g.strokeStyle=LT()?'rgba(71,85,105,.6)':'rgba(203,213,225,.55)';g.setLineDash([4,3]);g.beginPath();g.moveTo(0,ly);g.lineTo(W,ly);g.stroke();g.setLineDash([]);
  g.font='700 11px "Segoe UI",Arial,sans-serif';const tx=fmt(s.ltp),tw=g.measureText(tx).width+12;
  g.fillStyle='#000';g.fillRect(W-tw-2,ly-9,tw,18);g.fillStyle='#fff';g.textAlign='right';g.textBaseline='middle';g.fillText(tx,W-8,ly)}
window.addEventListener('resize',()=>{clearTimeout(window._fr);window._fr=setTimeout(()=>{if(VIEW!=='flow'||!FLOW)return;const S=Object.fromEntries(FLOW.stocks.map(s=>[s.sym,s]));
  document.querySelectorAll('.fcard[data-drawn]').forEach(c=>drawFlowCard(c,S[c.dataset.s]))},200)});
async function loadFlow(){try{const r=await fetch('/api/flow');FLOW=r.ok?await r.json():null}catch(e){FLOW=null}
  if(FLOW&&!FLOW.stocks)FLOW=null;FLOWT=Date.now();if(!FLOW)return;flowStats();flowSectors();flowDiagram();flowCards()}
function paintPause(){$('#fpause').textContent=FPAUSE?'Resume motion':'Pause motion';$('#view-flow').classList.toggle('fpaused',FPAUSE);
  const s=$('#fsvg');if(s.pauseAnimations)FPAUSE?s.pauseAnimations():s.unpauseAnimations()}
$('#fpause').onclick=()=>{FPAUSE=!FPAUSE;store.set('flow_pause',FPAUSE?'1':'0');paintPause()};paintPause();
$('#fq').oninput=flowCards;$('#fsec').onchange=flowCards;$('#fsort').value=store.get('flow_sort','flow');$('#fsort').onchange=e=>{store.set('flow_sort',e.target.value);flowCards()};
$('#fauto').checked=store.get('flow_auto','0')==='1';$('#fautol').classList.toggle('on',$('#fauto').checked);
$('#fauto').onchange=e=>{store.set('flow_auto',e.target.checked?'1':'0');$('#fautol').classList.toggle('on',e.target.checked)};
async function startFlow(){const r=await post('/api/flow/scan',{});if(!r.started){toast('Another scan is running – try again when it finishes.',3500);return false}
  FLOWT=Date.now();setBusy({running:true,job:'flow',msg:'starting',done:0,total:0});setTimeout(refresh,250);return true}
$('#flowbtn').onclick=startFlow;
setInterval(()=>{if(VIEW==='flow'&&$('#fauto').checked&&AUTOST&&AUTOST.market_open&&!(STATUS&&STATUS.running)&&Date.now()-FLOWT>5*60e3)startFlow()},20000);
// ================= LIVE INDICES (Kite only; the server calls Kite every 5 s in market hours) =================
function sizeHdr(){document.documentElement.style.setProperty('--hh',document.querySelector('header').offsetHeight+'px')}
new ResizeObserver(sizeHdr).observe(document.querySelector('header'));
let IXT=null;const IXP={};
const ixsg=x=>x>0?'+':'';
function renderIdx(j){const el=$('#idx');let h='';
  for(const it of j.items||[]){if(it.ltp==null){h+=`<span class="ix"><span class="n">${esc(it.name)}</span><span class="v">—</span></span>`;continue}
    const d=it.chg||0,cls=d>0?'up':d<0?'dn':'',old=IXP[it.key],fl=old==null||old===it.ltp?'':(it.ltp>old?' fu':' fd');IXP[it.key]=it.ltp;
    h+=`<span class="ix ${cls}${fl}" title="Open ${fmt(it.open)} · High ${fmt(it.high)} · Low ${fmt(it.low)} · Prev close ${fmt(it.prev)}"><span class="n">${esc(it.name)}</span><span class="v">${fmt(it.ltp)}</span><span class="c">${it.chg==null?'':ixsg(d)+fmt(d)+' ('+ixsg(d)+fmt(it.pct)+'%)'}</span></span>`}
  if(j.need_login)h+=`<span class="ixs err" title="${esc(j.error)}"><span class="dot"></span>${j.items&&j.items.length?esc(j.source)+' login expired':'Live indices need '+esc(j.source)}</span><button class="sm" id="ixlogin">Login ${esc(j.source)}</button>`;
  else if(j.error)h+=`<span class="ixs err" title="${esc(j.error)}"><span class="dot"></span>${esc(j.error.slice(0,70))}</span>`;
  else if(j.asof)h+=`<span class="ixs"><span class="dot ${j.market_open?'on':''}"></span>${esc(j.source||'Kite')} · ${j.market_open?'every '+j.every+'s':'market closed'} · ${esc(j.asof)}</span>`;
  else h+=`<span class="ixs"><span class="dot"></span>Kite · connecting…</span>`;
  el.innerHTML=h;const b=$('#ixlogin');if(b)b.onclick=()=>setView('set')}
async function pollIdx(){clearTimeout(IXT);let wait=5000;
  try{if(document.visibilityState!=='hidden'){const j=await (await fetch('/api/indices')).json();renderIdx(j);wait=!j.asof&&!j.error?1000:j.market_open?5000:10000}}catch(e){}
  IXT=setTimeout(pollIdx,wait)}
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')pollIdx()});
pollIdx();
// ================= WHOLE-DASHBOARD THEME · STATUS PILL · MAIN REFRESH =================
function frameDoc(id){try{const f=$('#'+id);return f&&f.getAttribute('src')?f.contentDocument:null}catch(e){return null}}
function frameWin(id){try{const f=$('#'+id);return f&&f.getAttribute('src')?f.contentWindow:null}catch(e){return null}}
function syncFrames(){const t=document.documentElement.dataset.theme;
  const od=frameDoc('obframe');if(od&&od.documentElement&&od.getElementById('themeBtn')&&od.documentElement.dataset.theme!==t)od.getElementById('themeBtn').click();
  const cd=frameDoc('condorframe');if(cd&&cd.documentElement)cd.documentElement.dataset.theme=t;
  const rd=frameDoc('radarframe');if(rd&&rd.documentElement)rd.documentElement.dataset.theme=t}
function setTheme(t){document.documentElement.dataset.theme=t;store.set('nse-theme',t);store.set('ob-theme',t);
  const o={layout:{background:{color:CTH().bg},textColor:CTH().tx},grid:{vertLines:{color:CTH().gr},horzLines:{color:CTH().gr}},rightPriceScale:{borderColor:CTH().bd},timeScale:{borderColor:CTH().bd}};
  [chart,schart,btChart].forEach(c=>{try{if(c)c.applyOptions(o)}catch(e){}});try{if(E200S)E200S.applyOptions({color:CTH().e200})}catch(e){}
  if(SDRAW)SDRAW();
  if(FLOW){flowDiagram();paintPause();const S=Object.fromEntries(FLOW.stocks.map(s=>[s.sym,s]));document.querySelectorAll('.fcard[data-drawn]').forEach(c=>drawFlowCard(c,S[c.dataset.s]))}
  syncFrames()}
$('#themeBtn').onclick=()=>setTheme(LT()?'dark':'light');
['obframe','condorframe','radarframe'].forEach(id=>$('#'+id).addEventListener('load',syncFrames));
let SRCL='';
const istT=()=>new Date().toLocaleTimeString('en-GB',{hour12:false,timeZone:'Asia/Kolkata'});
function paintStat(){const el=$('#mstat');
  if(VIEW==='ob'){const st=(frameDoc('obframe')||{getElementById:()=>null}).getElementById('status');
    const tx=st?st.textContent.trim():'',cl=st?[...st.classList].filter(c=>c!=='status'):[];
    if(tx&&!/starting/.test(tx)&&(!cl.length||cl.includes('err')||/loading|DEMO/.test(tx))){
      el.className='mstat '+cl.join(' ');el.innerHTML=st.innerHTML;el.title='Order block: '+tx+' · click for Settings & login';return}}
  const open=!!(AUTOST&&AUTOST.market_open);el.className='mstat'+(AUTOST?(open?' live':' closed'):'');el.title='Settings & login (market status · data source · IST time)';
  el.innerHTML=`<i class="dot"></i><span>${AUTOST?(open?'LIVE':'MARKET CLOSED'):'—'}${SRCL?' · '+esc(SRCL.toUpperCase()):''} · ${istT()}</span>`}
setInterval(paintStat,1000);
async function refreshAll(){const b=$('#rall');if(b.classList.contains('spin'))return;b.classList.add('spin');
  const T=[],go=f=>T.push(Promise.resolve().then(f).catch(()=>{}));
  go(loadBroker);go(pollIdx);go(()=>loadStars().then(starRedraw));go(refresh);
  go(async()=>{const cur=$('#date').value,wl=!cur||cur==='—'||cur===LATEST;const ds=await loadDates(wl?undefined:cur);await loadResults(wl?ds[0]:cur)});
  go(async()=>{const sel=$('#sfile'),cur=sel.value,first=sel.options.length?sel.options[0].value:'',wl=!cur||cur===first;
    const fs=await smcFiles(wl?undefined:cur);if(fs.length)await loadSmc(wl?fs[0]:cur)});
  go(loadFlow);
  go(()=>{const w=frameWin('obframe');if(w&&typeof w.refresh==='function')return w.refresh(true)});
  go(()=>{const w=frameWin('condorframe');if(w&&typeof w.refreshNow==='function')return w.refreshNow()});
  go(()=>{const w=frameWin('radarframe');if(w&&typeof w.refreshNow==='function')return w.refreshNow()});
  go(()=>posLoad(true).then(()=>{if(PTAB==='hist')return histLoad()}));if(VIEW==='set')go(setLoad);
  await Promise.all(T);await new Promise(r=>setTimeout(r,350));b.classList.remove('spin');paintStat();
  toast(`<b>⟳ Refreshed every tab</b> · ${istT()} IST<br><span class="mut">Breakout · SMC · Order flow · indices · Order block · Iron condor · Options radar · Positions</span>`,2600)}
$('#rall').onclick=refreshAll;
function openObSettings(){const f=$('#obframe');
  if(!f.getAttribute('src'))f.setAttribute('src','/ob/#settings');
  else{try{const w=f.contentWindow;if(w&&typeof w.setTab==='function')w.location.hash='settings';else f.setAttribute('src','/ob/#settings')}catch(e){f.setAttribute('src','/ob/#settings')}}
  setView('ob')}
$('#mstat').onclick=()=>setView('set');

// ================= LIVE POSITIONS (Kite · FYERS · Shoonya, read-only) =================
const BL={kite:'Kite',fyers:'FYERS',shoonya:'Shoonya'},BK={kite:['k','K','Zerodha Kite'],fyers:['f','F','FYERS'],shoonya:['s','S','Shoonya']};
let PDATA=null,PT=null,PF=store.get('pf','all'),PTAB='open',PMODE=store.get('pmode','strat'),PQ='',PFIRED={},PSEEN={};
const bkb=b=>`<span class="bkb blg ${BK[b][0]}" title="${BL[b]}">${BK[b][1]}</span>`;
const pc=x=>x==null?'':x>0?'pos':x<0?'neg':'';
const sg=x=>x>0?'+':x<0?'−':'';
function inr(x,d){if(x==null||isNaN(x))return '—';const a=Math.abs(x);return sg(x)+'₹'+a.toLocaleString('en-IN',{maximumFractionDigits:d||0,minimumFractionDigits:d||0})}
function lakh(x){x=Math.abs(x||0);return x>=1e7?'₹'+(x/1e7).toFixed(2)+' Cr':x>=1e5?'₹'+(x/1e5).toFixed(2)+' L':'₹'+Math.round(x).toLocaleString('en-IN')}
const psum=(a,k)=>a.reduce((t,r)=>t+(r[k]||0),0);
const isOpt=r=>r.typ==='CE'||r.typ==='PE';
function pRows(){if(!PDATA)return[];const q=PQ.trim().toUpperCase();
  return PDATA.positions.filter(r=>(PF==='all'||r.b===PF)&&(!q||r.disp.toUpperCase().includes(q)||r.tsym.toUpperCase().includes(q)))}
function stratName(rows){const o=rows.filter(isOpt),f=rows.filter(r=>r.typ==='FUT');if(!o.length)return f.length?'Futures':'';
  const sc=o.filter(r=>r.typ==='CE'&&r.qty<0),lc=o.filter(r=>r.typ==='CE'&&r.qty>0),sp=o.filter(r=>r.typ==='PE'&&r.qty<0),lp=o.filter(r=>r.typ==='PE'&&r.qty>0);
  if(f.length)return 'Futures + options';const n=''+sc.length+lc.length+sp.length+lp.length;
  if(n==='1111')return sc[0].strike===sp[0].strike?'Iron butterfly':'Iron condor';
  if(n==='1010')return sc[0].strike===sp[0].strike?'Short straddle':'Short strangle';
  if(n==='0101')return lc[0].strike===lp[0].strike?'Long straddle':'Long strangle';
  if(n==='1100')return lc[0].strike>sc[0].strike?'Bear call spread':'Bull call spread';
  if(n==='0011')return lp[0].strike<sp[0].strike?'Bull put spread':'Bear put spread';
  return {'1000':'Short call','0100':'Long call','0010':'Short put','0001':'Long put'}[n]||`${o.length} legs`}
function pGroups(rows,UB){UB=UB||PDATA.brokers;
  if(PMODE==='flat')return[{flat:true,rows:rows.slice().sort((a,b)=>(a.b+a.und+a.exp+(a.strike||0)).localeCompare(b.b+b.und+b.exp+(b.strike||0)))}];
  if(PMODE==='broker'){return['kite','fyers','shoonya'].map(b=>({b,title:`${BL[b]}${UB[b]&&UB[b].user?' · '+UB[b].user:''}`,
    rows:rows.filter(r=>r.b===b).sort((x,y)=>(x.und+x.exp+x.typ+(x.strike||0)).localeCompare(y.und+y.exp+y.typ+(y.strike||0)))})).filter(g=>g.rows.length)}
  const g={},rest=[];
  rows.filter(isOpt).forEach(r=>{const k=r.b+'|'+r.und+'|'+r.exp;(g[k]=g[k]||{b:r.b,und:r.und,sub:r.sub,rows:[],opt:true}).rows.push(r)});
  rows.filter(r=>!isOpt(r)).forEach(r=>{const k=r.b+'|'+r.und+'|'+r.exp;if(r.typ==='FUT'&&g[k])g[k].rows.push(r);else rest.push(r)});
  const out=Object.values(g).map(x=>({...x,title:`${x.und} ${x.sub} · ${stratName(x.rows)}`,rows:x.rows.sort((a,b)=>(a.typ+(a.strike||0)).localeCompare(b.typ+(b.strike||0)))}));
  out.sort((a,b)=>Math.abs(psum(b.rows,'pnl'))-Math.abs(psum(a.rows,'pnl')));
  if(rest.length){const bs=[...new Set(rest.map(r=>r.b))];out.push({title:'Futures & stocks',multi:bs,rows:rest})}
  return out}
function rangeRow(g){const sp=PDATA.spot[g.und],o=g.rows.filter(r=>isOpt(r)&&r.qty);if(!sp||!o.length)return '';
  const K=(t,s)=>o.filter(r=>r.typ===t&&(s<0?r.qty<0:r.qty>0)).map(r=>r.strike);
  const sc=K('CE',-1),spp=K('PE',-1),lc=K('CE',1),lp=K('PE',1);
  const sCE=sc.length?Math.min(...sc):null,sPE=spp.length?Math.max(...spp):null;
  const wh=lc.filter(k=>sCE==null||k>=sCE),wl=lp.filter(k=>sPE==null||k<=sPE);
  const ks=o.map(r=>r.strike).concat([sp]);let lo=Math.min(...ks),hi=Math.max(...ks);const pad=(hi-lo)*.12||sp*.02;lo-=pad;hi+=pad;
  const X=v=>Math.max(0,Math.min(100,(v-lo)/(hi-lo)*100)).toFixed(2);
  let bg='var(--row)';
  if(sCE!=null||sPE!=null){const a=sPE!=null?X(sPE):0,b=sCE!=null?X(sCE):100,la=wl.length?X(Math.max(...wl)):a,hb=wh.length?X(Math.min(...wh)):b;
    const R='rgba(239,68,68,.35)',A='rgba(245,158,11,.30)',G='rgba(34,197,94,.30)';
    bg=`linear-gradient(90deg,${R} 0 ${la}%,${A} ${la}% ${a}%,${G} ${a}% ${b}%,${A} ${b}% ${hb}%,${R} ${hb}%)`}
  const far=(k,t)=>{const d=(k/sp-1)*100;return `short ${t} ${k.toLocaleString('en-IN')} is ${d>0?'+':'−'}${Math.abs(d).toFixed(1)}% away`};
  const info=[`Spot ${fmt(sp,0)}`].concat(sCE!=null?[far(sCE,'CE')]:[]).concat(sPE!=null?[far(sPE,'PE')]:[]).join(' · ');
  const ticks=o.map(r=>`<i style="left:${X(r.strike)}%"></i>`).join('');
  const lbl=[...(sPE!=null?[[sPE,'PE']]:[]),...(sCE!=null?[[sCE,'CE']]:[])].map(([k,t])=>`<span style="left:${X(k)}%">${k.toLocaleString('en-IN')} ${t}</span>`).join('');
  return `<tr class="grpx"><td colspan="9"><div class="pn" style="text-align:right;margin-top:4px">${info}</div><div class="rng" style="background:${bg}">${ticks}<b style="left:${X(sp)}%"></b>${lbl}<span style="left:${X(sp)}%;color:var(--text);font-weight:700">spot ${fmt(sp,0)}</span></div></td></tr>`}
function pRow(r){const pct=r.avg&&r.qty?(r.ltp/r.avg-1)*100*(r.qty<0?-1:1):null,day=r.prev?(r.ltp/r.prev-1)*100:null,al=(PDATA.legs||{})[r.key];
  return `<tr><td class="l">${bkb(r.b)}<span class="sym">${esc(r.disp)}<small>${esc(r.sub)}</small></span></td><td class="l"><span class="prd">${esc(r.prd)}</span></td>`+
    `<td class="q ${r.qty<0?'s':'b'}">${r.qty>0?'+':''}${r.qty.toLocaleString('en-IN')}</td><td>${fmt(r.avg)}</td><td><b>${fmt(r.ltp)}</b></td>`+
    `<td class="${pc(day)}">${day==null?'—':(day>0?'+':'')+day.toFixed(2)+'%'}</td><td class="${pc(r.pnl)}"><b>${inr(r.pnl)}</b></td>`+
    `<td class="${pc(pct)}">${pct==null?'—':(pct>0?'+':'')+pct.toFixed(1)+'%'}</td>`+
    `<td class="alc" data-al="${esc(r.key)}" title="Beep when the price crosses this level - click to set / clear">${al?(r.qty<0?'≥ ':'≤ ')+fmt(al):'<span class="mut">+ alert</span>'}</td></tr>`}
function cRow(r){return `<tr class="closedrow"><td class="l">${bkb(r.b)}<span class="sym">${esc(r.disp)}<small>${esc(r.sub)}</small></span></td><td class="l"><span class="prd">${esc(r.prd)}</span></td>`+
  `<td>0 <small>(B ${r.bq} · S ${r.sq})</small></td><td>${r.avg?fmt(r.avg):'—'}</td><td>${fmt(r.ltp)}</td><td>—</td><td class="${pc(r.pnl)}"><b>${inr(r.pnl)}</b></td><td>—</td><td>closed</td></tr>`}
const PHEAD='<tr><th class="l">Instrument</th><th class="l">Product</th><th>Qty</th><th>Avg</th><th>LTP</th><th>Day %</th><th>P&amp;L</th><th>P&amp;L %</th><th>Alert</th></tr>';
function grpHead(g,n,unit){const m=psum(g.rows,'pnl');
  const who=g.b?bkb(g.b)+(g.opt?`<span class="gs" style="margin-left:0">${BL[g.b]}</span>`:''):(g.multi?`<span class="gs" style="margin-left:0">${g.multi.map(b=>BL[b]).join(' · ')}</span>`:'');
  return `<tr class="grp"><td colspan="9">${who}<span class="gt">${esc(g.title)}</span><span class="gs">${n} ${unit}</span><span class="gm ${pc(m)}">${inr(m)}</span></td></tr>`}
function holdView(){const q=PQ.trim().toUpperCase();const hs=(PDATA.holdings||[]).filter(h=>(PF==='all'||h.b===PF)&&(!q||String(h.sym).toUpperCase().includes(q)));
  $('#pthead').innerHTML='<tr><th class="l">Stock</th><th class="l">Broker</th><th>Qty</th><th>Avg</th><th>LTP</th><th>Day %</th><th>Day P&amp;L</th><th>P&amp;L</th><th>P&amp;L %</th></tr>';
  const hr=h=>{const day=h.prev?(h.ltp/h.prev-1)*100:null,pct=h.avg?(h.ltp/h.avg-1)*100:null;
    return `<tr><td class="l">${bkb(h.b)}<span class="sym">${esc(h.sym)}</span></td><td class="l mut">${BL[h.b]}</td><td>${h.qty.toLocaleString('en-IN')}</td><td>${fmt(h.avg)}</td><td><b>${fmt(h.ltp)}</b></td>`+
    `<td class="${pc(day)}">${day==null?'—':(day>0?'+':'')+day.toFixed(2)+'%'}</td><td class="${pc(h.day)}">${h.day==null?'—':inr(h.day)}</td><td class="${pc(h.pnl)}"><b>${inr(h.pnl)}</b></td><td class="${pc(pct)}">${pct==null?'—':(pct>0?'+':'')+pct.toFixed(1)+'%'}</td></tr>`};
  let h='';const grp=PMODE==='broker'?['kite','fyers','shoonya'].map(b=>[b,hs.filter(x=>x.b===b)]).filter(x=>x[1].length):[[null,hs.slice().sort((a,b)=>b.ltp*b.qty-a.ltp*a.qty)]];
  grp.forEach(([b,rows])=>{if(b)h+=`<tr class="grp"><td colspan="9">${bkb(b)}<span class="gt">${BL[b]}</span><span class="gs">${rows.length} stocks · value ${lakh(rows.reduce((t,x)=>t+x.ltp*x.qty,0))}</span><span class="gm ${pc(psum(rows,'pnl'))}">${inr(psum(rows,'pnl'))}</span></td></tr>`;h+=rows.map(hr).join('')});
  if(hs.length){const v=hs.reduce((t,x)=>t+x.ltp*x.qty,0),d=hs.reduce((t,x)=>t+(x.day||0),0);
    h+=`<tr class="grp"><td colspan="9"><span class="gt">Total</span><span class="gs">${hs.length} stocks · value ${lakh(v)} · today <span class="${pc(d)}">${inr(d)}</span></span><span class="gm ${pc(psum(hs,'pnl'))}">${inr(psum(hs,'pnl'))}</span></td></tr>`}
  $('#ptbody').innerHTML=h;
  const loading=Object.values(PDATA.brokers).some(x=>x.ok&&x.hold_age==null);
  $('#pempty').innerHTML=hs.length?'':loading?'Loading holdings…':'No holdings'+(PF!=='all'?' at '+BL[PF]:'')+'.'}
function posTable(){if(PTAB==='hold')return holdView();if(PTAB==='hist')return histView();
  const rows=pRows(),open=rows.filter(r=>r.qty),closed=rows.filter(r=>!r.qty&&(r.bq||r.sq));
  $('#pthead').innerHTML=PHEAD;let h='';
  if(PTAB==='open'){pGroups(open).forEach(g=>{if(!g.flat)h+=grpHead(g,g.rows.length,g.opt?'legs':(PMODE==='broker'?'open':'positions'));h+=g.rows.map(pRow).join('');if(g.opt)h+=rangeRow(g)});
    if(closed.length)h+=`<tr class="grp"><td colspan="9"><span class="gt">Closed today</span><span class="gs">${closed.length} positions · realised</span><span class="gm ${pc(psum(closed,'pnl'))}">${inr(psum(closed,'pnl'))}</span></td></tr>`+closed.map(cRow).join('')}
  else h=closed.map(cRow).join('');
  $('#ptbody').innerHTML=h;
  const anyIn=Object.values(PDATA.brokers).some(x=>x.logged_in),anyOk=Object.values(PDATA.brokers).some(x=>x.ok);
  $('#pempty').innerHTML=h?'':!anyIn?'Log in to Kite, FYERS or Shoonya to see your positions here. <button class="sm" onclick="setView(\'set\')">Open Settings</button>':
    !anyOk?'Loading positions…':(PTAB==='open'?'No open positions':'Nothing closed today')+(PF!=='all'?' at '+BL[PF]:'')+(PQ?' for “'+esc(PQ)+'”':'')+'.'}
function curveSvg(cv,W,H,o){o=o||{};const pts=cv||[];if(pts.length<2)return o.small?'':`<div class="pn" style="padding:40px 0;text-align:center">The P&amp;L line starts when the market is open and a broker is logged in (one point every 15 s).</div>`;
  let lo=Math.min(0,...pts.map(p=>p[1])),hi=Math.max(0,...pts.map(p=>p[1]));const pd=(hi-lo)*.12||1000;lo-=pd;hi+=pd;
  const pad=o.small?3:8,bot=o.small?0:14,X=t=>pad+(W-2*pad)*Math.max(0,Math.min(22500,t))/22500,Y=y=>pad+(H-2*pad-bot)*(hi-y)/(hi-lo);
  const last=pts[pts.length-1][1],col=last>=0?'#22c55e':'#ef4444',d=pts.map(p=>X(p[0]).toFixed(1)+','+Y(p[1]).toFixed(1)).join(' '),id='pg'+W;
  let s=`<svg width="100%" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" style="display:block${o.small?';width:'+W+'px':''}"><defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${col}" stop-opacity=".32"/><stop offset="1" stop-color="${col}" stop-opacity="0"/></linearGradient></defs>`;
  if(!o.small){const step=Math.pow(10,Math.floor(Math.log10((hi-lo)/2)));[...new Set([0,Math.floor(hi/step)*step,Math.ceil(lo/step)*step])].forEach(v=>{if(v>hi||v<lo)return;
      s+=`<line x1="${pad}" x2="${W-pad}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}" stroke="var(--line)" ${v?'stroke-dasharray="3 4"':''}/><text x="${W-pad}" y="${(Y(v)-3).toFixed(1)}" text-anchor="end" font-size="10" fill="var(--muted)">${v?(v>0?'+':'−')+(Math.abs(v)>=1000?(Math.abs(v)/1000).toFixed(Math.abs(v)%1000?1:0)+'k':Math.abs(v)):'0'}</text>`});
    [['10:00',2700],['11:00',6300],['12:00',9900],['13:00',13500],['14:00',17100],['15:00',20700]].forEach(([l,t])=>s+=`<text x="${X(t).toFixed(1)}" y="${H-2}" text-anchor="middle" font-size="10" fill="var(--muted)">${l}</text>`)}
  s+=`<polygon fill="url(#${id})" points="${X(pts[0][0]).toFixed(1)},${Y(0).toFixed(1)} ${d} ${X(pts[pts.length-1][0]).toFixed(1)},${Y(0).toFixed(1)}"/><polyline fill="none" stroke="${col}" stroke-width="2" stroke-linejoin="round" points="${d}"/>`;
  s+=`<circle cx="${X(pts[pts.length-1][0]).toFixed(1)}" cy="${Y(last).toFixed(1)}" r="${o.small?3:4}" fill="${col}" stroke="var(--panel)" stroke-width="2"/>`;
  if(!o.small){const hiP=pts.reduce((a,p)=>p[1]>a[1]?p:a),loP=pts.reduce((a,p)=>p[1]<a[1]?p:a),tm=t=>{const m=555+Math.floor(t/60);return Math.floor(m/60)+':'+String(m%60).padStart(2,'0')};
    if(hiP[1]>0)s+=`<text x="${Math.min(W-60,Math.max(60,X(hiP[0]))).toFixed(1)}" y="${(Y(hiP[1])-7).toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="700" fill="var(--gtx)">High ${inr(hiP[1])} · ${tm(hiP[0])}</text>`;
    if(loP[1]<0)s+=`<text x="${Math.min(W-60,Math.max(60,X(loP[0]))).toFixed(1)}" y="${(Y(loP[1])+15).toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="700" fill="var(--rtx2)">Low ${inr(loP[1])} · ${tm(loP[0])}</text>`}
  return s+'</svg>'}
function renderPos(){if(!PDATA)return;const P=PDATA,B=P.brokers;
  const all=P.positions.filter(r=>r.qty);$('#pcount').textContent=all.length||'';
  if(VIEW!=='pos')return;
  // account cards
  $('#pacc').innerHTML=['kite','fyers','shoonya'].map(b=>{const x=B[b],L=BK[b];let st,right='',cls='';
    if(x.off){st=`<span class="dd"></span><span>not shown (Settings → Positions)</span>`;right=`<button class="ghost sm" data-goset="1">Settings</button>`}
    else if(!x.configured){st=`<span class="dd"></span><span>API keys not added</span>`;right=`<button class="ghost sm" data-goset="1">Add keys</button>`}
    else if(!x.logged_in){st=`<span class="dd"></span><span>not logged in today</span>`;right=`<button class="sm" data-login="${b}">Log in</button>`}
    else if(!x.ok&&x.err){cls='err';st=`<span class="dd err"></span><span title="${esc(x.err)}">${esc(x.err)}</span>`;right=x.auth?`<button class="sm" data-login="${b}">Log in again</button>`:''}
    else if(!x.ok){st=`<span class="dd"></span><span>loading…</span>`}
    else{st=`<span class="dd on"></span><span>live · ${x.age??0}s ago</span>`;right=`<div class="m ${pc(x.pnl)}">${inr(x.pnl)}</div><div class="o">${x.open} open${x.closed?' · '+x.closed+' closed':''} · P&amp;L</div>`}
    return `<div class="ac ${cls}"><div class="blg ${L[0]}">${L[1]}</div><div style="min-width:0"><div class="nm">${L[2]} <span class="id">${esc(x.user||'')}</span></div><div class="st">${st}</div></div><div class="r">${right}</div></div>`}).join('')+
    `<div class="fbar"><div class="seg" id="pfseg">${['all','kite','fyers','shoonya'].map(b=>`<button data-pf="${b}" class="${PF===b?'on':''}">${b==='all'?'All brokers':BL[b]}</button>`).join('')}</div>`+
    `<span class="ixs"><span class="dot ${P.market==='open'?'on':''}"></span>${P.market==='open'?'live · every 5 s':'market closed · every 5 s'} · ${P.time}</span></div>`;
  // KPIs
  const rows=pRows(),open=rows.filter(r=>r.qty),bs=PF==='all'?['kite','fyers','shoonya']:[PF];
  const tot=psum(rows,'pnl'),real=psum(rows,'real'),unr=psum(rows,'unreal');
  const m=bs.map(b=>B[b].margin).filter(Boolean),used=psum(m,'used'),mt=psum(m,'total'),cv=P.curve||[];
  const hiP=cv.length?Math.max(...cv.map(p=>p[1])):null,loP=cv.length?Math.min(...cv.map(p=>p[1])):null;
  const sh=open.filter(r=>r.qty<0).length,lg=open.length-sh,nst=PMODE==='strat'?pGroups(open).filter(g=>g.opt).length:new Set(open.filter(isOpt).map(r=>r.b+r.und+r.exp)).size;
  const A=P.alerts||{},aon=Object.values(A).filter(a=>a.on).length+Object.keys(P.legs||{}).length,hits=Object.keys(PFIRED).length;
  $('#pkpi').innerHTML=
    `<div class="kp big ${tot<0?'dn':''}"><div class="l">Total P&amp;L · ${PF==='all'?'all brokers':BL[PF]}</div><div class="v ${pc(tot)}">${inr(tot)}</div>`+
    `<div class="s">open ${inr(unr)} · realised ${inr(real)}${used?` · ${(tot/used*100).toFixed(2)}% of margin used`:''}</div>${PF==='all'?`<div class="spark">${curveSvg(cv,190,44,{small:true})}</div>`:''}</div>`+
    `<div class="kp"><div class="l">Open positions</div><div class="v">${open.length} <span style="font-size:14px;color:var(--muted)">legs</span></div><div class="s">${sh} short · ${lg} long · ${nst} option ${nst===1?'strategy':'strategies'}</div></div>`+
    `<div class="kp"><div class="l">Day high / low P&amp;L</div>${hiP==null||PF!=='all'?`<div class="v mut">—</div><div class="s">${PF!=='all'?'shown for all brokers together':'starts with the market'}</div>`:
      `<div class="v ${pc(hiP)}">${inr(hiP)}</div><div class="s">low ${inr(loP)}${hiP>0?` · now ${Math.max(0,(1-cv[cv.length-1][1]/hiP)*100).toFixed(1)}% below the high`:''}</div>`}</div>`+
    `<div class="kp"><div class="l">Margin used</div><div class="v">${m.length?lakh(used):'—'}</div><div class="s">${m.length?`available ${lakh(mt-used)} · ${mt?Math.round(used/mt*100):0}% used`:'from each broker\'s funds'}</div>${mt?`<div class="mbar"><i style="width:${Math.min(100,used/mt*100).toFixed(1)}%;background:${used/mt>.85?'var(--red)':used/mt>.6?'var(--amber)':'var(--green)'}"></i></div>`:''}</div>`+
    `<div class="kp"><div class="l">Alerts</div><div class="v" style="font-size:18px">${aon} on <span style="font-size:13px;color:var(--muted)">· ${hits} hit today</span></div><div class="s">beep + pop-up · nothing is auto-exited</div></div>`;
  // tabs + table
  $('#pn-open').textContent=open.length;$('#pn-closed').textContent=rows.filter(r=>!r.qty&&(r.bq||r.sq)).length;
  $('#pn-hold').textContent=(P.holdings||[]).filter(h=>PF==='all'||h.b===PF).length||(PTAB==='hold'?'0':'·');
  document.querySelectorAll('#ptabs button').forEach(b=>b.classList.toggle('on',b.dataset.t===PTAB));
  document.querySelectorAll('#pmode button').forEach(b=>b.classList.toggle('on',b.dataset.m===PMODE));
  posTable();
  // chart, brokers, alerts
  $('#pn-hist').textContent=HDAYS?hDays().length:'·';
  if(PTAB==='hist'){histSide()}else{$('#pcurvettl').textContent="Today's P&L";$('#pcurvelbl').textContent='9:15 → now · '+(PF==='all'?'all brokers':BL[PF]);
  $('#pcurve').innerHTML=curveSvg(cv,400,190);
  const li=['kite','fyers','shoonya'].filter(b=>B[b].logged_in),mx=Math.max(1,...li.map(b=>Math.abs(B[b].pnl)));
  $('#pbrk').innerHTML=li.length?li.map(b=>{const v=B[b].pnl,w=(Math.abs(v)/mx*48).toFixed(1);
      return `<div class="brow"><span>${bkb(b)}${BL[b]}</span><div class="tr"><i style="${v>=0?'left':'right'}:50%;width:${w}%;background:${v>=0?'var(--green)':'var(--red)'}"></i></div><b class="${pc(v)}" style="text-align:right">${B[b].ok?inr(v):'—'}</b></div>`}).join('')+
    `<div style="border-top:1px solid var(--line);margin-top:10px;padding-top:6px">`+li.map(b=>{const g=B[b].margin;
      return `<div class="mg"><span>${bkb(b)}${BL[b]}</span><div class="t"><i style="width:${g&&g.total?Math.min(100,g.used/g.total*100).toFixed(1):0}%"></i></div><span>${g?lakh(g.used)+' / '+lakh(g.total):'—'}</span></div>`}).join('')+
    `<div class="pn">margin used / total, from each broker's funds API</div></div>`:'<div class="pn">No broker logged in today.</div>';}
  const AL=[['target','Total P&L reaches target',v=>'+₹'+v.toLocaleString('en-IN'),'pos'],['stop','Total P&L falls to stop',v=>'−₹'+v.toLocaleString('en-IN'),'neg'],
    ['leg','Any one position loses more than',v=>'−₹'+v.toLocaleString('en-IN'),'neg'],['near','Spot within this % of a short strike',v=>v+'%',''],['trail',"P&L falls this % from the day's high",v=>v+'%','']];
  $('#palerts').innerHTML=AL.map(([k,l,f,c])=>`<div class="al"><button class="sw ${A[k]&&A[k].on?'on':''}" data-asw="${k}" title="on / off"></button>${l}<span class="x ${c}" data-av="${k}" title="click to change">${A[k]?f(A[k].v):'—'}</span></div>`).join('')+
    `<div class="pn" style="margin-top:6px">Each alert rings once a day. Price alerts per position: click “+ alert” in the table.</div>`}

// ================= HISTORY: every trading day is auto-saved (scanner_output/positions) =================
let HDAYS=null,HSEL=null,HDAY=null,HAT=0;
const dlbl=d=>new Date(d+'T00:00:00').toLocaleDateString('en-IN',{weekday:'short',day:'2-digit',month:'short'});
const mlbl=d=>new Date(d+'T00:00:00').toLocaleDateString('en-IN',{month:'long',year:'numeric'});
async function histLoad(){HAT=Date.now();try{HDAYS=await (await fetch('/api/positions/days')).json()}catch(e){}
  if(HSEL)await histDay(HSEL,true);renderPos()}
async function histDay(d,quiet){HSEL=d;try{HDAY=await (await fetch('/api/positions/day?d='+d)).json()}catch(e){HDAY=null}if(!quiet)renderPos()}
const dPnl=x=>PF==='all'?x.pnl:(x.brokers&&x.brokers[PF]?x.brokers[PF].pnl:null);
function hDays(){return(HDAYS&&HDAYS.days||[]).filter(x=>PF==='all'||(x.brokers&&x.brokers[PF]))}
function hRow(r){const pct=r.avg&&r.qty?(r.ltp/r.avg-1)*100*(r.qty<0?-1:1):null,day=r.prev?(r.ltp/r.prev-1)*100:null;
  return `<tr><td class="l">${bkb(r.b)}<span class="sym">${esc(r.disp)}<small>${esc(r.sub)}</small></span></td><td class="l"><span class="prd">${esc(r.prd)}</span></td>`+
    `<td class="q ${r.qty<0?'s':'b'}">${r.qty>0?'+':''}${r.qty.toLocaleString('en-IN')}</td><td>${fmt(r.avg)}</td><td><b>${fmt(r.ltp)}</b></td>`+
    `<td class="${pc(day)}">${day==null?'—':(day>0?'+':'')+day.toFixed(2)+'%'}</td><td class="${pc(r.pnl)}"><b>${inr(r.pnl)}</b></td>`+
    `<td class="${pc(pct)}">${pct==null?'—':(pct>0?'+':'')+pct.toFixed(1)+'%'}</td><td><span class="mut">open at close</span></td></tr>`}
function histView(){
  if(!HDAYS){$('#pthead').innerHTML='';$('#ptbody').innerHTML='';$('#pempty').innerHTML='Loading saved days…';return}
  if(HSEL)return histDayView();
  const ds=hDays();
  $('#pthead').innerHTML='<tr><th class="l">Day</th><th class="l">Brokers</th><th>Positions</th><th>Realised</th><th>Open at close</th><th>Total P&amp;L</th><th>Day high</th><th>Day low</th><th>Saved</th></tr>';
  let h='';
  if(ds.length){const v=ds.map(dPnl).filter(x=>x!=null),w=v.filter(x=>x>0).length,l=v.filter(x=>x<0).length,tot=v.reduce((a,b)=>a+b,0);
    const best=ds.reduce((a,x)=>dPnl(x)!=null&&(a==null||dPnl(x)>dPnl(a))?x:a,null),worst=ds.reduce((a,x)=>dPnl(x)!=null&&(a==null||dPnl(x)<dPnl(a))?x:a,null);
    h+=`<tr class="grp"><td colspan="9"><div class="hbar"><span class="gt">All saved days</span><span class="gs" style="margin-left:0">${ds.length} days · ${w} green · ${l} red${v.length?` · win rate ${Math.round(w/v.length*100)}%`:''}`+
      `${best?` · best <span class="pos">${inr(dPnl(best))}</span> ${dlbl(best.date)}`:''}${worst&&dPnl(worst)<0?` · worst <span class="neg">${inr(dPnl(worst))}</span> ${dlbl(worst.date)}`:''}</span>`+
      `<a href="/api/positions/day.csv?d=all" download>⬇ Excel (CSV) · all days</a><span class="gm ${pc(tot)}" style="margin-left:auto">${inr(tot)}</span></div></td></tr>`;
    let mon='';
    ds.forEach(x=>{const m=x.date.slice(0,7);
      if(m!==mon){mon=m;const mm=ds.filter(y=>y.date.startsWith(m)),mv=mm.map(dPnl).filter(z=>z!=null),mt=mv.reduce((a,b)=>a+b,0);
        h+=`<tr class="grp"><td colspan="9"><span class="gt">${mlbl(x.date)}</span><span class="gs">${mm.length} days · ${mv.filter(z=>z>0).length} green · ${mv.filter(z=>z<0).length} red</span><span class="gm ${pc(mt)}">${inr(mt)}</span></td></tr>`}
      const p=dPnl(x),bx=x.brokers?Object.keys(x.brokers).filter(b=>PF==='all'||b===PF):[],B=PF!=='all'&&x.brokers?x.brokers[PF]:x;
      const today=x.date===HDAYS.today;
      h+=`<tr class="hdrow" data-hd="${x.date}" title="Open this day"><td class="l"><b>${dlbl(x.date)}</b>${today?' <span class="hchip">today</span>':''}</td>`+
        `<td class="l">${x.curve_only?'<span class="mut">P&amp;L line only</span>':bx.map(bkb).join(' ')}</td>`+
        `<td>${x.curve_only?'—':(PF==='all'?x.legs:(B.legs??'—'))}</td><td class="${pc(B.real)}">${x.curve_only||B.real==null?'—':inr(B.real)}</td>`+
        `<td class="${pc(B.unreal)}">${x.curve_only||B.unreal==null?'—':inr(B.unreal)}</td><td class="${pc(p)}"><b>${p==null?'—':inr(p)}</b></td>`+
        `<td class="${pc(x.high)}">${PF!=='all'||x.high==null?'—':inr(x.high)}</td><td class="${pc(x.low)}">${PF!=='all'||x.low==null?'—':inr(x.low)}</td>`+
        `<td class="mut">${x.saved||''}${today&&!x.final&&!x.curve_only?' · live':''}</td></tr>`})}
  $('#ptbody').innerHTML=h;
  $('#pempty').innerHTML=ds.length?'':'No saved days yet'+(PF!=='all'?' for '+BL[PF]:'')+'. Your positions are saved by themselves every minute while the market is open (the dashboard only needs to be running and a broker logged in), and once more after 3:30 PM.'}
function histDayView(){const D=HDAY||{},q=PQ.trim().toUpperCase(),UB=D.brokers||{};
  let rows=Object.entries(UB).filter(([b])=>PF==='all'||b===PF).flatMap(([b,x])=>x.rows||[]);
  rows=rows.filter(r=>!q||String(r.disp).toUpperCase().includes(q)||String(r.tsym).toUpperCase().includes(q));
  const open=rows.filter(r=>r.qty),closed=rows.filter(r=>!r.qty&&(r.bq||r.sq)),all=open.concat(closed),tot=psum(all,'pnl');
  $('#pthead').innerHTML='<tr><th class="l">Instrument</th><th class="l">Product</th><th>Qty</th><th>Avg</th><th>LTP</th><th>Day %</th><th>P&amp;L</th><th>P&amp;L %</th><th>Status</th></tr>';
  let h=`<tr class="grp"><td colspan="9"><div class="hbar"><button class="lk" data-hback="1">◀ All days</button><span class="gt">${dlbl(HSEL)}</span>`+
    `<span class="gs" style="margin-left:0">${D.curve_only?'only the P&amp;L line was saved this day':`saved ${D.saved||''}${D.final?' · after close':' · updating every minute'}`}</span>`+
    `${D.curve_only?'':`<a href="/api/positions/day.csv?d=${HSEL}" download>⬇ Excel (CSV)</a>`}<span class="gm ${pc(tot)}" style="margin-left:auto">${D.curve_only?'':inr(tot)}</span></div></td></tr>`;
  if(open.length){pGroups(open,UB).forEach(g=>{if(!g.flat)h+=grpHead(g,g.rows.length,g.opt?'legs':(PMODE==='broker'?'open':'positions'));h+=g.rows.map(hRow).join('')})}
  if(closed.length){if(PMODE==='flat')h+=`<tr class="grp"><td colspan="9"><span class="gt">Closed</span><span class="gs">${closed.length} positions · realised</span><span class="gm ${pc(psum(closed,'pnl'))}">${inr(psum(closed,'pnl'))}</span></td></tr>`+closed.map(cRow).join('');
    else pGroups(closed,UB).forEach(g=>{h+=grpHead({...g,title:g.flat?'Closed':(g.title.replace(/ · [^·]*$/,'')+' · closed')},g.rows.length,'closed');h+=g.rows.map(cRow).join('')})}
  $('#ptbody').innerHTML=h;
  $('#pempty').innerHTML=all.length||D.curve_only?'':'No positions'+(PF!=='all'?' at '+BL[PF]:'')+(PQ?' for “'+esc(PQ)+'”':'')+' on this day.'}
function barsSvg(ds,W,H){ds=ds.filter(x=>dPnl(x)!=null).slice(0,30).reverse();
  if(!ds.length)return '<div class="pn" style="padding:40px 0;text-align:center">Saved days will show here as daily P&amp;L bars.</div>';
  const v=ds.map(dPnl),mx=Math.max(1,...v.map(Math.abs)),pad=8,bot=16,mid=pad+(H-pad-bot)/2,bw=(W-2*pad)/ds.length;
  let s=`<svg width="100%" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" style="display:block"><line x1="${pad}" x2="${W-pad}" y1="${mid}" y2="${mid}" stroke="var(--line)"/>`;
  ds.forEach((x,i)=>{const p=v[i],hh=Math.abs(p)/mx*((H-pad-bot)/2-4),y=p>=0?mid-hh:mid;
    s+=`<rect data-hd="${x.date}" x="${(pad+i*bw+bw*.15).toFixed(1)}" y="${y.toFixed(1)}" width="${(bw*.7).toFixed(1)}" height="${Math.max(1,hh).toFixed(1)}" rx="2" fill="${p>=0?'#22c55e':'#ef4444'}" style="cursor:pointer"><title>${dlbl(x.date)}: ${inr(p)}</title></rect>`});
  [0,ds.length-1].forEach(i=>s+=`<text x="${(pad+i*bw+bw/2).toFixed(1)}" y="${H-3}" text-anchor="${i?'end':'start'}" font-size="10" fill="var(--muted)">${dlbl(ds[i].date).replace(/^\w+,?\s*/,'')}</text>`);
  return s+'</svg>'}
function histSide(){const lbl=$('#pcurvelbl');$('#pcurvettl').textContent=HSEL?'P&L that day':'Daily P&L';
  if(HSEL&&HDAY){lbl.textContent=dlbl(HSEL)+' · '+(PF==='all'?'all brokers':BL[PF]);$('#pcurve').innerHTML=PF==='all'?curveSvg(HDAY.curve||[],400,190):'<div class="pn" style="padding:40px 0;text-align:center">The P&amp;L line is saved for all brokers together.</div>';
    const B=HDAY.brokers||{},bs=Object.keys(B),mx=Math.max(1,...bs.map(b=>Math.abs(B[b].pnl)));
    $('#pbrk').innerHTML=bs.length?bs.map(b=>{const v=B[b].pnl,w=(Math.abs(v)/mx*48).toFixed(1);
      return `<div class="brow"><span>${bkb(b)}${BL[b]}</span><div class="tr"><i style="${v>=0?'left':'right'}:50%;width:${w}%;background:${v>=0?'var(--green)':'var(--red)'}"></i></div><b class="${pc(v)}" style="text-align:right">${inr(v)}</b></div>`}).join('')+
      `<div style="border-top:1px solid var(--line);margin-top:10px;padding-top:6px">`+bs.map(b=>{const g=B[b].margin;
      return `<div class="mg"><span>${bkb(b)}${BL[b]}</span><div class="t"><i style="width:${g&&g.total?Math.min(100,g.used/g.total*100).toFixed(1):0}%"></i></div><span>${g?lakh(g.used)+' / '+lakh(g.total):'—'}</span></div>`}).join('')+
      `<div class="pn">margin used that day / total</div></div>`:'<div class="pn">No broker data saved for this day.</div>';return}
  const ds=hDays();lbl.textContent='last '+Math.min(30,ds.length||30)+' saved days';$('#pcurve').innerHTML=barsSvg(ds,400,190);
  const tot={};ds.forEach(x=>Object.entries(x.brokers||{}).forEach(([b,y])=>{if(PF==='all'||b===PF)tot[b]=(tot[b]||0)+y.pnl}));
  const bs=Object.keys(tot),mx=Math.max(1,...bs.map(b=>Math.abs(tot[b])));
  $('#pbrk').innerHTML=bs.length?bs.map(b=>{const v=tot[b],w=(Math.abs(v)/mx*48).toFixed(1);
    return `<div class="brow"><span>${bkb(b)}${BL[b]}</span><div class="tr"><i style="${v>=0?'left':'right'}:50%;width:${w}%;background:${v>=0?'var(--green)':'var(--red)'}"></i></div><b class="${pc(v)}" style="text-align:right">${inr(v)}</b></div>`}).join('')+
    `<div class="pn">total of all saved days · files in ${esc(HDAYS.folder||'scanner_output/positions')}</div>`:'<div class="pn">Broker totals appear after the first saved day.</div>'}
// events
document.addEventListener('click',async e=>{const t=e.target.closest&&e.target.closest('[data-pf],[data-login],[data-goset],[data-asw],[data-av],[data-al],[data-hd],[data-hback],#ptabs button,#pmode button');if(!t)return;
  if(t.dataset.pf){PF=t.dataset.pf;store.set('pf',PF);renderPos();return}
  if(t.dataset.login){startLogin(t.dataset.login);return}
  if(t.dataset.goset){setView('set');return}
  if(t.dataset.hd){if(PTAB!=='hist')PTAB='hist';await histDay(t.dataset.hd);$('#view-pos').scrollIntoView&&window.scrollTo(0,0);return}
  if(t.dataset.hback){HSEL=null;HDAY=null;renderPos();return}
  if(t.dataset.t){if(t.dataset.t==='hist'&&PTAB==='hist'&&HSEL){HSEL=null;HDAY=null}PTAB=t.dataset.t;renderPos();if(PTAB==='hold')posLoad();if(PTAB==='hist')histLoad();return}
  if(t.dataset.m){PMODE=t.dataset.m;store.set('pmode',PMODE);renderPos();return}
  if(t.dataset.asw){const k=t.dataset.asw,a=PDATA.alerts[k];const j=await post('/api/positions/alerts',{alerts:{[k]:{on:!a.on}}});if(j.alerts){PDATA.alerts=j.alerts;renderPos()}return}
  if(t.dataset.av){const k=t.dataset.av,a=PDATA.alerts[k];const v=prompt('New value'+(k==='near'||k==='trail'?' (%)':' (₹)'),a.v);if(v==null||isNaN(parseFloat(v)))return;
    const j=await post('/api/positions/alerts',{alerts:{[k]:{v:Math.abs(parseFloat(v)),on:true}}});if(j.alerts){PDATA.alerts=j.alerts;renderPos()}return}
  if(t.dataset.al){const k=t.dataset.al,r=PDATA.positions.find(x=>x.key===k);if(!r)return;const cur=(PDATA.legs||{})[k];
    const v=prompt(`${r.disp} ${r.sub} (${BL[r.b]}) - beep when the price goes ${r.qty<0?'UP to':'DOWN to'} (empty = remove the alert)`,cur||'');if(v==null)return;
    const j=await post('/api/positions/alerts',{legs:{[k]:v.trim()===''?null:Math.abs(parseFloat(v))||null}});if(j.legs){PDATA.legs=j.legs;renderPos()}}});
$('#psearch').addEventListener('input',e=>{PQ=e.target.value;renderPos()});
// alerts: beep + pop-up once a day each
function beep(){try{const A=window._pac||(window._pac=new (window.AudioContext||window.webkitAudioContext)());if(A.state==='suspended')A.resume();
  [0,.28,.56].forEach(t=>{const o=A.createOscillator(),g=A.createGain();o.frequency.value=880;o.connect(g);g.connect(A.destination);
    g.gain.setValueAtTime(.0001,A.currentTime+t);g.gain.exponentialRampToValueAtTime(.35,A.currentTime+t+.02);g.gain.exponentialRampToValueAtTime(.0001,A.currentTime+t+.22);o.start(A.currentTime+t);o.stop(A.currentTime+t+.25)})}catch(e){}}
const pfKey=()=>'posfired-'+todayIST();
try{PFIRED=JSON.parse(localStorage.getItem(pfKey())||'{}')}catch(e){PFIRED={}}
function pfire(id,html){if(PFIRED[id])return;PFIRED[id]=Date.now();store.set(pfKey(),JSON.stringify(PFIRED));beep();
  toast(`<b>🔔 Position alert</b> · ${istT()}<br>${html}<br><span class="mut">Monitor only - no order was placed.</span>`,20000)}
function checkAlerts(P){if(!P||!P.alerts)return;const A=P.alerts,L=P.legs||{},br=Object.values(P.brokers).filter(x=>x.logged_in);
  if(!br.length||br.some(x=>!x.ok))return;                 // a broker is loading / failing: totals would be wrong
  const open=P.positions.filter(r=>r.qty),tot=psum(P.positions,'pnl'),cv=P.curve||[],hi=cv.length?Math.max(...cv.map(p=>p[1])):0;
  if(A.target.on&&tot>=A.target.v)pfire('target',`Total P&amp;L <b class="pos">${inr(tot)}</b> reached your target ${inr(A.target.v)}`);
  if(A.stop.on&&tot<=-A.stop.v)pfire('stop',`Total P&amp;L <b class="neg">${inr(tot)}</b> hit your stop −₹${A.stop.v.toLocaleString('en-IN')}`);
  if(A.leg.on)open.filter(r=>r.pnl<=-A.leg.v).forEach(r=>pfire('leg|'+r.key,`${esc(r.disp)} ${esc(r.sub)} (${BL[r.b]}) is at <b class="neg">${inr(r.pnl)}</b>`));
  if(A.near.on)open.filter(r=>isOpt(r)&&r.qty<0&&P.spot[r.und]).forEach(r=>{const sp=P.spot[r.und];
    if(Math.abs(sp/r.strike-1)*100<=A.near.v)pfire('near|'+r.key,`${esc(r.und)} spot ${fmt(sp)} is within ${A.near.v}% of your short ${r.strike} ${r.typ} (${BL[r.b]})`)});
  if(A.trail.on&&hi>0&&tot<=hi*(1-A.trail.v/100))pfire('trail',`Total P&amp;L ${inr(tot)} is ${A.trail.v}% below today's high ${inr(hi)}`);
  open.forEach(r=>{const p=L[r.key];if(p&&(r.qty<0?r.ltp>=p:r.ltp<=p))pfire('px|'+r.key+'|'+p,`${esc(r.disp)} ${esc(r.sub)} (${BL[r.b]}) LTP ${fmt(r.ltp)} crossed your alert ${fmt(p)}`)})}
async function posLoad(force){clearTimeout(PT);try{const qs=[];if(PTAB==='hold'&&VIEW==='pos')qs.push('h=1');if(force===true)qs.push('f=1');const r=await fetch('/api/positions'+(qs.length?'?'+qs.join('&'):''));PDATA=await r.json();renderPos();checkAlerts(PDATA)}catch(e){}
  if(!PDATA)return;const B=Object.values(PDATA.brokers),live=PDATA.market==='open';
  const alertsOn=Object.values(PDATA.alerts||{}).some(a=>a.on)||Object.keys(PDATA.legs||{}).length>0;
  const loading=B.some(x=>x.logged_in&&!x.ok&&!x.err)||(PTAB==='hold'&&B.some(x=>x.ok&&x.hold_age==null));
  if(VIEW==='pos'&&PTAB==='hist'&&Date.now()-HAT>60000&&(!HSEL||HSEL===(HDAYS&&HDAYS.today)))histLoad();
  let wait=null;if(VIEW==='pos')wait=loading?1500:5000;else if(alertsOn&&live)wait=5000;
  if(wait)PT=setTimeout(posLoad,wait)}
async function startLogin(b){const j=await (await fetch('/api/broker?source='+b)).json();
  if(j.error||!j.login_url){setView('set');setTimeout(()=>setMsg(b,false,j.error||'Add the API keys first.'),400);return}location.href=j.login_url}
// ================= SETTINGS & LOGIN (opened by the status button) =================

// ---- data source per tab (central hub) ----
const HUBTABS=[['scan','Breakout scan',"daily candles + today's live candle",['yahoo','kite','fyers','shoonya']],
  ['smc','SMC','1h / 15m / 5m candles (Daily candles come from the Breakout source)',['yahoo','kite','fyers','shoonya']],
  ['flow','Order flow','5-minute candles of the F&O stocks',['yahoo','kite','fyers','shoonya']],
  ['idx','Live indices','NIFTY · BANK NIFTY · SENSEX in the header',['kite','fyers','shoonya']],
  ['ob','Order block','5-minute candles + live prices of the F&O stocks',['kite','fyers']],
  ['condor','Iron condor','option chains + your option positions (Kite only)',['kite']],
  ['radar','Options radar','option chain, OI, IV + daily history - NIFTY · BANKNIFTY · SENSEX · BANKEX · F&O stocks',['kite','fyers','nse']],
  ['pos','Positions','positions, margins, holdings - tick the accounts to show',null]];
const SNAME=x=>x==='yahoo'?'Yahoo':x==='nse'?'NSE website':BL[x];
function hubNote(t,v){if(v==='fyers'&&(t==='smc'||t==='flow'))return 'FYERS allows ~40 calls a minute: ~5 min per 200 stocks the first time, then only the newest day.';
  if(v==='shoonya'&&t==='scan')return 'Shoonya has no multi-stock quote call: a full live scan takes ~4-5 min (Kite: seconds).';
  if(v==='yahoo'&&t==='scan')return "Free, no login. Today's candle is delayed in market hours.";
  if(v==='yahoo')return 'Free, no login. Candles can be a few minutes late.';
  if(t==='idx'&&v==='fyers')return 'FYERS: every 10 s (its 50 calls/min limit).';
  if(t==='radar'&&v==='kite')return "Covers SENSEX / BANKEX. IV is worked out from the option prices; the OI change needs yesterday's OI, read once a day in the background (~20 s per symbol).";
  if(t==='radar'&&v==='fyers')return 'Covers SENSEX / BANKEX. One option-chain call per symbol, OI change included.';
  if(t==='radar'&&v==='nse')return 'Free, no login, NSE IVs - but NSE often blocks automated requests, and it has no SENSEX / BANKEX.';return ''}
function hubStatus(t,v,H){const L=H.logged_in||{};
  if(t==='pos'){const on=(H.sources.pos||[]);return on.length?on.map(b=>L[b]?`<span class="pos">● ${BL[b]}</span>`:`<span class="neg">○ ${BL[b]} not logged in</span>`).join(' · '):'<span class="neg">no account ticked</span>'}
  if(t==='radar'){const R=H.radar||{},st=R.at&&R.src===v?(R.err?` · <span class="neg" title="${esc(R.err)}">✗ ${esc(R.err.slice(0,80))}</span>`:` · <span class="mut">${esc(R.sym)} loaded ${esc(R.at)}</span>`):'';
    return (v==='nse'?'<span class="pos">● no login needed</span>':L[v]?`<span class="pos">● ${BL[v]} logged in</span>`:`<span class="neg">○ log in to ${BL[v]} above</span>`)+st}
  if(v==='yahoo')return '<span class="pos">● no login needed</span>';
  const li=L[v];let x=li?`<span class="pos">● ${BL[v]} logged in</span>`:`<span class="neg">○ log in to ${BL[v]} above</span>`;
  if(t==='ob'){const o=H.ob||{};
    if(!o.loaded)x+=` · <span class="mut">${o.loading?'starting…':esc(o.msg||'not started')}</span> <button class="ghost sm" data-obstart="1">${o.loading?'…':'Start now'}</button>`;
    else if(o.state==='ready')x+=` · <span class="pos">connected · ready</span>`;
    else if(o.state==='loading')x+=` · <span class="mut">loading${o.total?` ${o.progress||0}/${o.total}`:''}…</span>`;
    else if(o.state==='error')x+=` · <span class="neg" title="${esc(o.msg)}">✗ ${esc(String(o.msg).slice(0,90))}</span> <button class="ghost sm" data-obstart="1">Retry</button>`;
    else x+=` · <span class="neg">${esc(o.msg||'not connected')}</span>`+(li?` <button class="ghost sm" data-obstart="1">Connect now</button>`:'')}
  if(t==='condor'){const c=H.condor||{};if(c.err)x+=` · <span class="neg" title="${esc(c.err)}">✗ ${esc(c.err.slice(0,80))}</span>`;else if(c.loaded&&c.token)x+=' · <span class="pos">running</span>'}
  if(t==='idx'){const i=H.idx||{};if(i.error)x+=` · <span class="neg">${esc(i.error.slice(0,80))}</span>`;else if(i.asof)x+=` · <span class="mut">updated ${esc(i.asof)}</span>`}
  return x}
function renderHub(){const H=(SCFG&&SCFG.hub)||null;if(!H||!$('#hubtbl'))return;const S=H.sources;
  $('#hubtbl').innerHTML=`<table class="hubt"><thead><tr><th class="l">Tab</th><th class="l">Data from</th><th class="l">Status</th></tr></thead><tbody>`+HUBTABS.map(([t,l,d,opts])=>{
    const v=S[t];let ctl;
    if(t==='pos')ctl=`<div class="seg">${['kite','fyers','shoonya'].map(b=>`<button data-hpos="${b}" class="${(S.pos||[]).includes(b)?'on':''}">${(S.pos||[]).includes(b)?'✓ ':''}${BL[b]}</button>`).join('')}</div>`;
    else if(opts.length===1)ctl=`<div class="seg"><button class="on" disabled>${SNAME(opts[0])}</button></div>`;
    else ctl=`<div class="seg">${opts.map(x=>`<button data-hub="${t}" data-v="${x}" class="${v===x?'on':''}">${SNAME(x)}</button>`).join('')}</div>`+
      (t==='scan'&&v!=='yahoo'?` <button class="ghost sm" data-st="${v}" data-msg="hub-${t}">Test</button>`:'');
    const n=hubNote(t,v);
    return `<tr><td class="l"><b>${l}</b><div class="pn mut">${esc(d)}</div></td><td class="l">${ctl}${n?`<div class="pn mut" style="margin-top:4px">${esc(n)}</div>`:''}</td>`+
      `<td class="l">${hubStatus(t,v,H)}${HUBMSG[t]?`<div class="smsg ${HUBMSG[t][0]?'ok':'err'}">${esc(HUBMSG[t][1])}</div>`:''}</td></tr>`}).join('')+'</tbody></table>';
  // board rules
  const R=H.ob_rules,o=H.ob||{};$('#obrsub').textContent=R?'saved in order_block_config.json':'';
  $('#obrules').innerHTML=R?`<div class="obr">${R.map(r=>`<label>${esc(r.label)}${r.type==='bool'?`<select data-obr="${r.k}"><option value="true" ${r.v?'selected':''}>on</option><option value="false" ${!r.v?'selected':''}>off</option></select>`:
      `<input data-obr="${r.k}" value="${esc(String(r.v))}" ${r.type==='num'?'inputmode="decimal"':''}>`}</label>`).join('')}</div><div class="cbd"><button class="ghost" id="obrsave">Save rules</button><span class="smsg" id="smsg-obr"></span></div>`:
    `<div class="cbd"><span class="pn mut">${o.loading?'The Order block engine is starting (the first time Python installs Flask - about a minute)…':esc(o.err||'The Order block engine starts when you open its tab.')}</span><button class="ghost" data-obstart="1">Start it now</button></div>`;
  document.querySelectorAll('#hubtbl [data-hub]').forEach(e=>e.onclick=async()=>{const t=e.dataset.hub,v=e.dataset.v;hubMsg(t,true,'Saving…');
    const r=await post('/api/sources',{tab:t,value:v});if(r.error){hubMsg(t,false,r.error);return}SCFG.hub=r;if(t==='scan'){SCFG.current_source=v;loadBroker()}
    if(t==='idx')pollIdx();if(t==='radar'){const w=frameWin('radarframe');if(w&&typeof w.refreshNow==='function')setTimeout(()=>w.refreshNow(),300)}if(t==='ob'){const f=frameWin('obframe');if(f&&typeof f.refresh==='function')setTimeout(()=>f.refresh(true),800)}
    hubMsg(t,true,`${HUBTABS.find(x=>x[0]===t)[1]} now uses ${SNAME(v)}.`+(v!=='yahoo'&&v!=='nse'&&!r.logged_in[v]?` Log in to ${BL[v]} above.`:t==='radar'?' (next Analyze)':t==='scan'?' (next scan)':t==='smc'?' (next SMC scan)':t==='flow'?' (next refresh)':''));hubPoll()});
  document.querySelectorAll('#hubtbl [data-hpos]').forEach(e=>e.onclick=async()=>{const b=e.dataset.hpos,cur=new Set(H.sources.pos||[]);cur.has(b)?cur.delete(b):cur.add(b);
    const r=await post('/api/sources',{tab:'pos',value:[...cur]});if(!r.error){SCFG.hub=r;renderHub();posLoad()}});
  document.querySelectorAll('#hubtbl [data-st]').forEach(e=>e.onclick=async()=>{const b=e.dataset.st,t=e.dataset.msg.replace('hub-','');hubMsg(t,true,'Testing…');const r=await post('/api/test',{source:b});hubMsg(t,r.ok,r.msg)});
  document.querySelectorAll('#setbody [data-obstart]').forEach(e=>e.onclick=async()=>{e.disabled=true;const r=await post('/api/ob/start',{});if(!r.error){SCFG.hub=r;renderHub()}hubPoll()});
  const sv=$('#obrsave');if(sv)sv.onclick=async()=>{const v={};document.querySelectorAll('#obrules [data-obr]').forEach(x=>{const r=R.find(y=>y.k===x.dataset.obr);
      v[x.dataset.obr]=r.type==='num'?parseFloat(x.value):r.type==='bool'?x.value==='true':x.value});
    const r=await post('/api/ob/rules',{rules:v});setMsg('obr',r.ok,r.ok?'Saved - the Order block tab uses them now.':r.msg);if(r.ok){SCFG.hub.ob_rules=r.rules;const f=frameWin('obframe');if(f&&typeof f.refresh==='function')f.refresh(true)}}}
let HUBT=null;const HUBMSG={};
function hubMsg(t,ok,text){HUBMSG[t]=[ok,text];clearTimeout(HUBMSG['_'+t]);HUBMSG['_'+t]=setTimeout(()=>{delete HUBMSG[t];renderHub()},12000);renderHub()}
async function hubPoll(){clearTimeout(HUBT);if(VIEW!=='set')return;try{const r=await (await fetch('/api/sources')).json();if(SCFG){SCFG.hub=r;
    const ae=document.activeElement;if(!(ae&&ae.closest&&ae.closest('#obrules')))renderHub()}}catch(e){}HUBT=setTimeout(hubPoll,4000)}
let SCFG=null;const SFLD={kite:[['api_key','API key','text'],['api_secret','API secret','password']],
  fyers:[['client_id','App ID (client_id)','text'],['secret_key','Secret key','password'],['redirect_uri','Redirect URL (must match your FYERS app exactly)','text']],
  shoonya:[['client_id','Client ID (Profile → API Key, like FA12345_U)','text'],['secret_code','Secret code','password'],['ip','Whitelisted IP (as saved on your Shoonya API page - optional, for the check below)','text']]};
const SUSE={kite:['Scans','Live indices','Order block','Iron condor','Positions'],fyers:['Scans','Order block','Positions'],shoonya:['Scans','Positions']};
async function setLoad(){try{SCFG=await (await fetch('/api/config')).json()}catch(e){return}renderSet();hubPoll();
  if(!SCFG.public_ip&&!setLoad.t)setLoad.t=setTimeout(()=>{setLoad.t=null;if(VIEW==='set')setLoad()},2500)}
function setMsg(b,ok,t){const e=$('#smsg-'+b);if(e){e.className='smsg '+(ok?'ok':'err');e.textContent=t||''}}
function renderSet(){if(!SCFG)return;const C=SCFG,cb=C.redirect,ip=C.public_ip;
  const card=b=>{const c=C[b]||{},li=C.logged_in[b],L=BK[b],keys=SFLD[b].filter(f=>f[0]!=='ip'&&f[0]!=='redirect_uri').every(f=>c[f[0]]);
    const stt=!keys?`<span class="stt key">○ Keys needed</span>`:li?`<span class="stt ok">● Logged in${C.users[b]?' · '+esc(C.users[b]):''} · ${b==='kite'?'till 6:00 AM':'today'}</span>`:`<span class="stt no">○ Not logged in today</span>`;
    const sub={kite:'Kite Connect (₹500/month plan)',fyers:'FYERS API v3 (free)',shoonya:'Shoonya API (free) · OAuth login'}[b];
    const help={kite:`<ol><li>developers.kite.trade → your <b>Connect</b> app → Redirect URL: <code>${cb}</code></li></ol>`,
      fyers:`<ol><li>myapi.fyers.in → your app → Redirect URL: <code>${cb}</code></li></ol>`,
      shoonya:`<ol><li>trade.shoonya.com → Profile → <b>API Key</b>: copy Client ID + Secret code, set Redirect URL to <code>${cb}</code></li><li>Shoonya only answers from your <b>whitelisted static IP</b> (same page).</li></ol>`}[b];
    let ipb='';if(b==='shoonya'){const want=(c.ip||'').trim();
      ipb=!ip?`<div class="ipb">This PC's internet IP: <b>checking…</b></div>`:!want?`<div class="ipb">This PC's internet IP is <b>${esc(ip)}</b> - it must be the Primary IP on your Shoonya API page.</div>`:
        want===ip?`<div class="ipb ok">✓ This PC's internet IP <b>${esc(ip)}</b> matches the whitelisted IP</div>`:`<div class="ipb bad">✗ This PC's internet IP is <b>${esc(ip)}</b> but the whitelisted IP is <b>${esc(want)}</b> - Shoonya will refuse calls. Update it on your Shoonya API page.</div>`}
    return `<div class="bc ${b==='shoonya'?'sh':''}"><div class="hd"><div class="blg ${L[0]}">${L[1]}</div><div><b>${L[2]}</b><div class="sub">${sub}</div></div>${stt}</div>`+
      SFLD[b].map(([k,l,t])=>`<label>${l}<input id="sk-${b}-${k}" type="${t}" value="${t==='password'?'':esc(c[k]||(k==='redirect_uri'?cb:''))}" placeholder="${t==='password'&&c[k]?'saved '+esc(c[k])+' (leave blank to keep)':''}" autocomplete="off" spellcheck="false"></label>`).join('')+
      help+ipb+`<div class="use">Used for: ${SUSE[b].map(x=>`<span class="chip">${x}</span>`).join('')}</div>`+
      `<div class="btns"><button class="ghost" data-ss="${b}">Save</button>${li?`<button class="ghost" data-st="${b}">Test</button><button class="ghost" data-sl="${b}">Log in again</button><button style="background:var(--red)" data-so="${b}">Log out</button>`:`<button data-sl="${b}" ${b==='shoonya'?'style="background:#7c3aed"':''}>Log in${b==='shoonya'?' with Shoonya':''}</button>`}</div><div class="smsg" id="smsg-${b}"></div></div>`};
  const H=C.hub||{sources:{},logged_in:C.logged_in};
  $('#setbody').innerHTML=`<div class="sub" style="letter-spacing:.1em">⚙ SETTINGS</div><h2>Settings &amp; login</h2>`+
    `<p class="lead">One login per broker per day, one place for all data: every tab gets its data through these logins and the source you pick for it below.</p>`+
    `<div class="bgrid">${['kite','fyers','shoonya'].map(card).join('')}</div>`+
    `<div class="pst">Login didn't come back to the dashboard? Paste the address you landed on: <input id="spaste" placeholder="https://127.0.0.1:8000/callback?..."><button class="ghost" id="spastebtn">Submit</button><span class="smsg" id="smsg-paste"></span></div>`+
    `<div class="card" style="margin-top:14px"><h3>Data source for each tab <span class="sub" style="margin-left:auto">all fetching goes through the logins above · shared rate limits · shared candle cache</span></h3><div id="hubtbl"></div></div>`+
    `<div class="card" style="margin-top:14px"><h3>Order block · board rules <span class="sub" style="margin-left:auto" id="obrsub"></span></h3><div id="obrules"></div></div>`;
  renderHub();
  const vals=b=>Object.fromEntries(SFLD[b].map(([k])=>[k,($('#sk-'+b+'-'+k)||{}).value||'']));
  const save=async b=>{const r=await post('/api/config',{broker:b,values:vals(b)});if(r.error){setMsg(b,false,r.error);return false}SCFG=r;return true};
  document.querySelectorAll('#setbody [data-ss]').forEach(e=>e.onclick=async()=>{const b=e.dataset.ss;if(await save(b)){renderSet();setMsg(b,true,'Saved.')}});
  document.querySelectorAll('#setbody [data-sl]').forEach(e=>e.onclick=async()=>{const b=e.dataset.sl;if(await save(b))startLogin(b)});
  document.querySelectorAll('#setbody [data-so]').forEach(e=>e.onclick=async()=>{const b=e.dataset.so;const r=await post('/api/logout',{broker:b});if(!r.error){SCFG=r;renderSet();setMsg(b,true,'Logged out on this PC.');loadBroker();posLoad()}});
  document.querySelectorAll('#setbody [data-st]').forEach(e=>e.onclick=async()=>{const b=e.dataset.st,m=e.dataset.msg||b;setMsg(m,true,'Testing…');const r=await post('/api/test',{source:b});setMsg(m,r.ok,r.msg)});
  $('#spastebtn').onclick=async()=>{const u=$('#spaste').value.trim();const s=/request_token=/.test(u)?'kite':/auth_code=/.test(u)?'fyers':/[?&]code=/.test(u)?'shoonya':null;
    if(!s){setMsg('paste',false,'No request_token / auth_code / code found in that address.');return}
    const r=await post('/api/login',{source:s,url:u});setMsg('paste',r.ok,r.msg);if(r.ok){await setLoad();setMsg('paste',true,r.msg);loadBroker();posLoad()}}}
posLoad();
loadStars().then(starRedraw);
(async()=>{renderTabs();renderHead();loadBroker();smcHead();smcTabs();smcTable();smcLayersUI();setView(VIEW);smcFiles().then(fs=>{if(fs.length)loadSmc(fs[0])});if(new URLSearchParams(location.search).has('data')){history.replaceState(null,'','/#settings');setView('set')}const ds=await loadDates();await loadResults(ds[0]);loadBacktest();
  refresh()})();
</script></body></html>"""


# ----------------------------------------------------------------------------------------------
# BUILT-IN ORDER BLOCK SCANNER: the complete order_block_scanner.py (zlib + base64). Do not edit by hand -
# to update it, replace this block with a new copy (sha256 of the original file below).
# ----------------------------------------------------------------------------------------------
OB_VERSION = "order_block_scanner.py of 3 Dec 2026, sha256 5fbc8bef4df4"
OB_B64 = (
    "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"
    "QODIf+mMCPWSbOBdkFkRmlAlL032tTMClcgd39HY8Fv3Zj5OLhTaH1UjoRTnNJYYie/e5W96eOeXgQmHsYw0ZW8RcanLGMql4v/PE/r9uQepwW"
    "ljBoO78VXX+RyLrYORsupwpGXHAgutnXgnPw1cmpFx7ZJunkbk7VDd6OalP2H9YFcpPPPz0CTSeoKEEqOBqwikDXRVpkfKCLpKW/X2ws3ELn+M"
    "URqDEHzyc1JW0QQmZVMUSybxrll3XqDEtbDFLTnmah8Tg9FbmVTD6YOgFM2d80XeObYvJz6MBvFRAaY+uip8fkOW5CDu8WTEni+p5kiALoslM7"
    "/p6hI2AWnmzJKpRNPKvj2CWDXo2RuwJlnF4opdooZTCwlGk/O5k9cto1LqN/t+jSKnw4iDExhS1yrK8y8JQo5DWxKU4uv3Z3Jlh8oRV9MN72e+"
    "ykm5vqbrm4iPK9fDaTR/RJLSfknGRsMAwEc/F/WND3ZEyrtPqmN0MSjEWTCTHlmjIo06Vx74izsJcA93sPkPo3+sE4+VqZEvr+GZyt3N0Jr7Er"
    "FuktKXMzpqK3oQUf22ovz+uj4R307qUC1Hiy0izwR1Us+Pzq1eqVmuDiLwBiSvOs+ntthNi6cJByZ0bQ0ZKJHrJ+elrfKKfDCuXm6lo7uHAhX+"
    "Jv904Lz+a0vd082sMK7EuJqIZsPgBlfx8hcJ0cSTArKNdWZfXzVM2axZTcwums60xOE8UHfrWnEwyg+BiKN61vSWGtiS5xVWfETh8meyZYcv/E"
    "f/s0UdXgj4szCWmjaTHorGwlviTZFNJOE8Q/hUt1bGU0W6Nepz/M/QY2Sd5+7YlVr6lnH5Ml1oDweJcjnnFh5/XpKQlAW0slXb2BKgTm5LNsU5"
    "N+v+W3sumViL7qLMlrtJCzY/zxkhfzNE+VFA5Ofh8pf8oJCQ3rIAWpddxzLxYOHWDfdE8wXSywO7R+Cjm6iT104vuRn4nOaxdR+1WxDdAS7/5B"
    "gJPKOjFAnuY6ZIdJ+HhzcqoGLDxjCiMJ83ehktuxk+BMYFi5aVhWcHTYvSiR/eTecfm3q+8GX0NTN6QO5sOpVL1rXiKgc1L4XhoEPx6eugINlh"
    "yswnWAAUx1HTG36MNfJl5NNm925Opjm0wffXbCpMN9/YoEq4gbyeuXxZ3aI+nRFXjXqUMVGJNS4qfOojuDHLcQmcZIPJ4rABRYeGi+IsAsXzJ2"
    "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"
)


# ----------------------------------------------------------------------------------------------
# BUILT-IN IRON CONDOR DESK: the complete iron_condor_desk.py (zlib + base64). Do not edit by hand -
# to update the desk, replace this block with a new copy (sha256 of the original file below).
# ----------------------------------------------------------------------------------------------
CONDOR_DESK_VERSION = "iron_condor_desk_v15.py of 9 Dec 2026, sha256 ead7b01a3a6a"
CONDOR_DESK_B64 = (
    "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"
)


# ----------------------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="NSE Double-High EMA Breakout Scanner",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split("USAGE")[1])
    ap.add_argument("cmd", nargs="?", default="run", choices=["run", "scan", "serve", "backtest", "login", "test", "smc", "flow"],
                    help="run = dashboard + scan (default); smc = SMC scan; login = broker login; test = check broker API")
    ap.add_argument("--list", default="nifty200", choices=SMC_UNIVERSES,
                    help="smc: stock list (default nifty200)")
    ap.add_argument("--interval", default="1d", choices=["1d", "1h", "15m", "5m"], help="smc: candle size (default 1d)")
    ap.add_argument("--swing", type=int, default=2, help="smc: bars each side of a swing high/low (default 2)")
    ap.add_argument("--source", choices=list(SRC_NAMES), default=None,
                    help="data source (default: the one picked on the dashboard, else yahoo)")
    ap.add_argument("--backfill", choices=["yahoo", "broker"], default="yahoo",
                    help="with fyers/kite: who fills old/missing history (default yahoo = fast)")
    ap.add_argument("--symbols", help="comma list, e.g. WHEELS,MCX (default: all NSE EQ)")
    ap.add_argument("--universe", help="text file with symbols")
    ap.add_argument("--limit", type=int, help="only first N symbols (quick test)")
    ap.add_argument("--period", help="yfinance period (scan default 3y, backtest default 5y)")
    ap.add_argument("--refresh", action="store_true", help="ignore cached data")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--support-ema", type=int, help=f"support EMA (default {P['support_ema']})")
    ap.add_argument("--ema-tol", type=float, help=f"allowed pierce of support EMA (default {P['ema_tol']})")
    ap.add_argument("--near-pct", type=float, help=f"NEAR distance below R (default {P['near_pct']})")
    ap.add_argument("--min-depth", type=float, help=f"min pullback (default {P['min_depth']})")
    ap.add_argument("--max-depth", type=float, help=f"max pullback (default {P['max_depth']})")
    ap.add_argument("--high-lookback", type=int, help=f"High-1 = highest of prior N bars (default {P['pre_lookback']})")
    ap.add_argument("--min-base", type=int, help=f"min bars High-1 -> breakout (default {P['min_base']})")
    ap.add_argument("--min-price", type=float, help=f"close must be above this, Rs (default {P['min_price']:.0f})")
    ap.add_argument("--min-volume", type=int, help=f"min day volume in shares (default {P['min_day_vol']})")
    ap.add_argument("--min-turnover", type=float, help="min 20d avg turnover Rs cr (default 0 = off)")
    ap.add_argument("--level", choices=["high", "body"], help="resistance from wick high or candle body")
    args = ap.parse_args()
    for arg, key in [("support_ema", "support_ema"), ("ema_tol", "ema_tol"), ("near_pct", "near_pct"),
                     ("min_depth", "min_depth"), ("max_depth", "max_depth"), ("min_base", "min_base"), ("high_lookback", "pre_lookback"),
                     ("min_turnover", "min_turnover_cr"), ("level", "level"),
                     ("min_price", "min_price"), ("min_volume", "min_day_vol")]:
        v = getattr(args, arg)
        if v is not None:
            P[key] = v
    args.interactive = True
    if args.source is None:
        args.source = default_source()
    if args.cmd == "test":
        if args.source == "yahoo":
            raise SystemExit("Use: test --source fyers   or   test --source kite")
        ok, msg = test_connection(args.source)
        print(("OK  " if ok else "FAIL  ") + msg)
        return
    if args.cmd == "login":
        if args.source == "yahoo":
            raise SystemExit("Use: login --source fyers   or   login --source kite")
        try:
            cli_login(args.source)
        except BrokerError as e:
            raise SystemExit(str(e))
        return
    if args.cmd == "flow":
        run_flow(args)
        return
    if args.cmd == "smc":
        run_smc(args, smc_opts({"universe": args.list, "interval": args.interval, "swing": args.swing,
                                "symbols": args.symbols}))
        return
    if args.cmd == "scan":
        run_scan(args)
    elif args.cmd == "backtest":
        run_backtest(args)
    elif args.cmd == "serve":
        serve(args)
    else:
        serve(args, scan_first=True)


if __name__ == "__main__":
    main()
