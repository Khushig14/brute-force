import json
from pathlib import Path

REPORT_FILE = Path("output/report.json")
OUTPUT_FILE = Path("dashboard/dashboard.html")


def main():
    if not REPORT_FILE.exists():
        print("No output/report.json found. Run python3 main.py --confirm first.")
        return

    with REPORT_FILE.open() as f:
        report = json.load(f)
    results = report.get("cracking_results", [])

    total = len(results)
    cracked = sum(1 for r in results if r["cracked"])
    rate = (cracked / total * 100) if total else 0
    total_attempts = sum(r["attempts"] for r in results)
    max_attempts = max((r["attempts"] for r in results), default=1)

    rows = ""
    for r in results:
        status = "CRACKED" if r["cracked"] else "NOT CRACKED"
        status_class = "cracked" if r["cracked"] else "not-cracked"
        password = r["password"] if r["password"] else "-"
        rows += f"""
        <tr>
            <td>{r['username']}</td>
            <td class="{status_class}">{status}</td>
            <td>{password}</td>
            <td>{r['attempts']:,}</td>
            <td>{r['elapsed_seconds']}s</td>
        </tr>"""

    cracked_rows = ""
    for r in results:
        if r["cracked"]:
            cracked_rows += f"<tr><td>{r['username']}</td><td>{r['password']}</td><td>{r['attempts']:,}</td></tr>"
    if not cracked_rows:
        cracked_rows = "<tr><td colspan='3'>No accounts cracked in this run.</td></tr>"

    chart_bars = ""
    for r in sorted(results, key=lambda x: x["attempts"], reverse=True):
        bar_height = int(r["attempts"] / max_attempts * 100)
        bar_color = "#16a34a" if r["cracked"] else "#dc2626"
        chart_bars += f"""
        <div class="chart-col">
            <div class="chart-value">{r['attempts']:,}</div>
            <div class="chart-bar-track">
                <div class="chart-bar-fill" style="height:{bar_height}%; background:{bar_color};"></div>
            </div>
            <div class="chart-label">{r['username']}</div>
        </div>"""

    cross_section = ""
    if "cross_tool_verification" in report:
        crows = ""
        for c in report["cross_tool_verification"]:
            match_label = "Confirmed by all 3 tools" if c["all_agree"] else "Tools disagree"
            match_class = "cracked" if c["all_agree"] else "not-cracked"
            crows += f"""<tr><td>{c['username']}</td><td>{c['agent'] or '-'}</td>
            <td>{c['hashcat'] or '-'}</td><td>{c['john'] or '-'}</td>
            <td class="{match_class}">{match_label}</td></tr>"""
        cross_section = f"""
  <div class="section">
    <h2>Cross-tool verification</h2>
    <table>
      <tr><th>Username</th><th>Agent</th><th>Hashcat</th><th>John</th><th>Result</th></tr>
      {crows}
    </table>
  </div>"""

    html = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>Task 4 - Password Cracking Dashboard</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Arial, sans-serif; background:#ffffff; color:#1a1d27; margin:0; padding:32px; }}
  .page {{ max-width:1000px; margin:0 auto; }}
  h1 {{ margin-bottom:4px; }}
  h2 {{ margin-top:0; }}
  .subtitle {{ color:#6b7280; margin-bottom:28px; }}
  .metrics {{ display:flex; gap:16px; margin:0 auto 36px auto; flex-wrap:wrap; justify-content:center; }}
  .metric {{ background:#f4f5f7; border:1px solid #e5e7eb; border-radius:10px; padding:18px 28px; min-width:160px; text-align:center; }}
  .metric .value {{ font-size:28px; font-weight:700; color:#1a1d27; }}
  .metric .label {{ color:#6b7280; font-size:13px; margin-top:4px; }}
  table {{ width:100%; border-collapse:collapse; margin-bottom:16px; }}
  th, td {{ text-align:left; padding:10px 12px; border-bottom:1px solid #e5e7eb; }}
  th {{ color:#6b7280; font-size:13px; text-transform:uppercase; letter-spacing:0.03em; }}
  .cracked {{ color:#16a34a; font-weight:700; }}
  .not-cracked {{ color:#dc2626; font-weight:700; }}
  .section {{ margin-top:40px; }}
  .notes {{ background:#f4f5f7; border:1px solid #e5e7eb; border-radius:10px; padding:20px 24px; line-height:1.7; }}
  .notes ul {{ margin:0; padding-left:20px; }}
  .chart-container {{ display:flex; align-items:flex-end; justify-content:center; gap:28px; height:280px; padding:20px 10px 0 10px; }}
  .chart-col {{ display:flex; flex-direction:column; align-items:center; justify-content:flex-end; height:100%; width:60px; }}
  .chart-value {{ font-size:13px; font-weight:600; color:#1a1d27; margin-bottom:6px; }}
  .chart-bar-track {{ width:40px; height:220px; display:flex; align-items:flex-end; background:#f4f5f7; border-radius:6px 6px 0 0; overflow:hidden; }}
  .chart-bar-fill {{ width:100%; border-radius:6px 6px 0 0; }}
  .chart-label {{ margin-top:10px; font-weight:600; font-size:13px; color:#1a1d27; }}
</style>
</head>
<body>
<div class="page">
  <h1>Task 4: Cryptographic Defence Analysis</h1>
  <div class="subtitle">Self-built staged cracking agent, cross-verified with Hashcat and John the Ripper,
  against Metasploitable2's real /etc/shadow MD5-crypt hashes.</div>

  <div class="metrics">
    <div class="metric"><div class="value">{total}</div><div class="label">Accounts tested</div></div>
    <div class="metric"><div class="value">{cracked}</div><div class="label">Accounts cracked</div></div>
    <div class="metric"><div class="value">{rate:.1f}%</div><div class="label">Success rate</div></div>
    <div class="metric"><div class="value">{total_attempts:,}</div><div class="label">Total attempts</div></div>
  </div>

  <div class="section">
    <h2>Per-account results</h2>
    <table>
      <tr><th>Username</th><th>Status</th><th>Password</th><th>Attempts</th><th>Time</th></tr>
      {rows}
    </table>
  </div>

  <div class="section">
    <h2>Attempts required per account</h2>
    <div class="chart-container">
      {chart_bars}
    </div>
  </div>

  <div class="section">
    <h2>Cracked accounts: weakness evidence</h2>
    <table>
      <tr><th>Username</th><th>Password</th><th>Attempts</th></tr>
      {cracked_rows}
    </table>
  </div>
  {cross_section}

  <div class="section notes">
    <h2>Defensive Interpretation</h2>
    <ul>
      <li>The accounts cracked quickly used their own username as the password. This is the weakest password someone can choose.</li>
      <li>Accounts cracked using RockYou, such as sys and klog, used a password that many people use across the internet.</li>
      <li>Three separate tools, this custom agent, hashcat, and John the Ripper, all found the same results. This shows the findings are reliable and not caused by one tool alone.</li>
      <li>MD5-crypt is an old hashing method. It can be computed quickly, which makes large-scale password guessing practical on normal hardware.</li>
      <li>None of the accounts showed signs of a password policy. There was no minimum length, no complexity rule, and no block on common dictionary words.</li>
      <li>Using the account's own username as its password usually means the default password was never changed. This is a common cause of real-world security breaches.</li>
      <li>The root account resisted every attack. This shows that strong passwords were possible on this system, so the weak passwords on other accounts are a result of poor practice, not a limitation of the system.</li>
      <li>Recommended fixes: use unique passwords that are not based on the username, turn on multi-factor authentication, lock accounts after repeated failed logins, move to a modern hashing method such as bcrypt, scrypt, or Argon2, and check new passwords against known breached password lists such as RockYou.</li>
    </ul>
  </div>
</div>
</body>
</html>"""

    OUTPUT_FILE.write_text(html, encoding="utf-8")
    print(f"Wrote {OUTPUT_FILE.resolve()}")


if __name__ == "__main__":
    main()