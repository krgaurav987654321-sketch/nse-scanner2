# NSE Scanner in the cloud (PC off) – setup, about 15 minutes

GitHub's computers run your scanner **every weekday at about 4:15 PM IST**:
- Breakout scan (all NSE EQ)
- SMC scan (daily candles, Nifty 200)
- Order flow (F&O stocks, 5-minute candles)

All of this uses free Yahoo data, with no broker login.

- **Results:** every day's files are saved in the repo's `scanner_output` folder, exactly like on your PC.
- **Viewing:** a read-only copy of your dashboard (Breakout, SMC and Order flow tabs, with charts) is published at
  `https://<your-github-name>.github.io/nse-scanner/`. You can open it on your phone.
- **Not included:** Positions, Iron condor, Order block, Options radar, and anything else that needs Kite/FYERS/Shoonya.
  Those need your PC.

---

## 1 · Make the repo
1. Sign up / log in at **github.com** (free).
2. Click **+ → New repository**:
   - name it `nse-scanner`;
   - choose **Public**, because the free plan only publishes web pages for public repos. Your scan results and code will be visible to anyone who has the link. Your keys are never uploaded.
   - Click **Create**.

## 2 · Upload the files
On the new repo page, click **uploading an existing file** and drag in:

| File | From |
|---|---|
| `nse_breakout_scanner.py` | your PC (your newest version, renamed to exactly this) |
| `cloud_site.py`, `requirements_cloud.txt`, `.gitignore`, `README_CLOUD.md` | this zip |
| the `.github` folder | this zip (it holds `workflows/nse_scan.yml`) |
| `scanner_output/nse_equity_list.csv` and the `scanner_output/lists` folder | your PC. Optional, but recommended: if the NSE website blocks GitHub, the scanner uses these saved stock lists. |
| `scanner_output/scan_*.json/.csv`, `smc_*.json/.csv` | your PC. Optional: lets the web copy show your older days too. |

**❌ Never upload:** `broker_config.json`, `scanner_output/tokens/`, `order_block/`, `condor_config.json`.

Click **Commit changes**.

> **If the `.github` folder doesn't upload:** click **Add file → Create new file**, type the name
> `.github/workflows/nse_scan.yml`, paste the content of that file from the zip, and click **Commit**.

## 3 · Switch on the web page
Repo **Settings → Pages → Build and deployment → Source: GitHub Actions**.

## 4 · First run
1. Repo **Actions** tab → if GitHub asks, click **"I understand… enable workflows"**.
2. Click **NSE scanner (cloud)** on the left → **Run workflow** → **Run workflow**.
3. The first run downloads 3 years of Yahoo data for every stock, so it takes **20–40 min**. Later runs only fetch the new days and take about 5–10 min.
4. When it's green ✅, open `https://<your-github-name>.github.io/nse-scanner/`. Bookmark it on your phone.

From then on it runs by itself Monday–Friday at about 4:15 PM IST. GitHub sometimes starts it 10–30 min late.

You can also run it any time from your phone: open the **GitHub app → repo → Actions → NSE scanner (cloud) → Run workflow**.
A run during market hours gives the live (delayed) Yahoo candle, like your Run scan button.

## 5 · When you're back on your PC
1. Repo **Code → Download ZIP**.
2. Copy its `scanner_output/scan_*`, `smc_*` files and the `flow` folder into your PC's `scanner_output` folder.

Your normal dashboard now shows every day that was scanned while you were away. Pick the day in **Scan** / **Result**.

---

### Good to know
- **Order flow history:** the dashboard only keeps the latest Order flow. The cloud copy also saves every day as `scanner_output/flow/flow_<date>.json`.
- **Different SMC list:** repo **Settings → Secrets and variables → Actions → Variables → New variable**,
  name `SMC_LIST`, value `nifty500` (or `nifty50`, `nifty100`, `midcap150`, `smallcap250`, `fno`, `all`).
- **A step shows a ⚠ but the run is green:** that scan failed (usually Yahoo saying "too many requests") and the others still ran. Just click **Run workflow** again.
- **Charts:** charts in the web copy are saved for the newest 5 breakout days. The company/delivery panels only work on your PC.
- **Cost:** free. GitHub gives 2,000 free minutes a month on private repos and unlimited on public ones.
