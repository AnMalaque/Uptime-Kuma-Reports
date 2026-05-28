import sqlite3
import datetime
import sys
import argparse
import json

def generate_report(db_path, days=30, output_path="uptime_report.html"):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cutoff = datetime.datetime.now() - datetime.timedelta(days=days)
    cutoff_ts = int(cutoff.timestamp())

    cur.execute("SELECT DISTINCT timestamp FROM stat_daily WHERE timestamp >= ? ORDER BY timestamp", (cutoff_ts,))
    all_days = [r[0] for r in cur.fetchall()]
    day_labels = [datetime.datetime.fromtimestamp(d).strftime("%b %d") for d in all_days]

    cur.execute("SELECT id, name FROM monitor WHERE active=1 ORDER BY name")
    monitors = cur.fetchall()

    monitor_data = []
    for mid, mname in monitors:
        cur.execute("""
            SELECT timestamp, up, down FROM stat_daily
            WHERE monitor_id=? AND timestamp >= ?
            ORDER BY timestamp
        """, (mid, cutoff_ts))
        rows = {r[0]: (r[1], r[2]) for r in cur.fetchall()}

        daily = []
        total_up = 0
        total_down = 0
        for d in all_days:
            if d in rows:
                up, down = rows[d]
                total = up + down
                pct = round(up * 100.0 / total, 2) if total > 0 else None
            else:
                pct = None
            daily.append(pct)
            if d in rows:
                total_up += rows[d][0]
                total_down += rows[d][1]

        overall = round(total_up * 100.0 / (total_up + total_down), 2) if (total_up + total_down) > 0 else None
        monitor_data.append({
            "name": mname,
            "daily": daily,
            "overall": overall,
            "total_up": total_up,
            "total_down": total_down,
        })

    monitor_data.sort(key=lambda x: (x["overall"] if x["overall"] is not None else 100))

    conn.close()

    generated_at = datetime.datetime.now().strftime("%B %d, %Y %H:%M")
    date_from = datetime.datetime.fromtimestamp(all_days[0]).strftime("%B %d, %Y") if all_days else "N/A"
    date_to = datetime.datetime.fromtimestamp(all_days[-1]).strftime("%B %d, %Y") if all_days else "N/A"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Uptime Report</title>
<link href="https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@400;600;800&display=swap" rel="stylesheet">
<style>
  :root {{
    --bg: #0a0e17;
    --surface: #111827;
    --surface2: #1a2235;
    --border: #1e2d45;
    --accent: #00e5ff;
    --accent2: #ff4d6d;
    --accent3: #a3e635;
    --text: #e2e8f0;
    --muted: #64748b;
    --up: #22c55e;
    --down: #ef4444;
    --partial: #f59e0b;
    --nodata: #1e2d45;
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    background: var(--bg);
    color: var(--text);
    font-family: 'Syne', sans-serif;
    min-height: 100vh;
    padding: 0 0 60px;
  }}

  /* Header */
  .header {{
    background: linear-gradient(135deg, #0d1b2e 0%, #0a0e17 60%, #0d1b2e 100%);
    border-bottom: 1px solid var(--border);
    padding: 40px 48px 32px;
    position: relative;
    overflow: hidden;
  }}
  .header::before {{
    content: '';
    position: absolute;
    top: -60px; left: -60px;
    width: 300px; height: 300px;
    background: radial-gradient(circle, rgba(0,229,255,0.08) 0%, transparent 70%);
    pointer-events: none;
  }}
  .header::after {{
    content: '';
    position: absolute;
    bottom: -40px; right: 80px;
    width: 200px; height: 200px;
    background: radial-gradient(circle, rgba(163,230,53,0.06) 0%, transparent 70%);
    pointer-events: none;
  }}
  .header-top {{
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 16px;
  }}
  .logo-area h1 {{
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: #fff;
  }}
  .logo-area h1 span {{
    color: var(--accent);
  }}
  .logo-area p {{
    font-family: 'Space Mono', monospace;
    font-size: 0.75rem;
    color: var(--muted);
    margin-top: 6px;
  }}
  .meta {{
    font-family: 'Space Mono', monospace;
    font-size: 0.72rem;
    color: var(--muted);
    text-align: right;
    line-height: 1.8;
  }}

  /* Summary cards */
  .summary {{
    display: flex;
    gap: 16px;
    padding: 28px 48px;
    flex-wrap: wrap;
    border-bottom: 1px solid var(--border);
    background: var(--surface);
  }}
  .card {{
    flex: 1;
    min-width: 150px;
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 18px 22px;
    position: relative;
    overflow: hidden;
  }}
  .card::before {{
    content: '';
    position: absolute;
    top: 0; left: 0;
    width: 3px; height: 100%;
    border-radius: 2px 0 0 2px;
  }}
  .card.green::before {{ background: var(--up); }}
  .card.red::before {{ background: var(--down); }}
  .card.blue::before {{ background: var(--accent); }}
  .card.yellow::before {{ background: var(--partial); }}
  .card-label {{
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--muted);
    font-family: 'Space Mono', monospace;
  }}
  .card-value {{
    font-size: 2rem;
    font-weight: 800;
    margin-top: 6px;
    letter-spacing: -0.03em;
  }}
  .card.green .card-value {{ color: var(--up); }}
  .card.red .card-value {{ color: var(--down); }}
  .card.blue .card-value {{ color: var(--accent); }}
  .card.yellow .card-value {{ color: var(--partial); }}

  /* Filters */
  .filters {{
    padding: 20px 48px;
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    align-items: center;
    border-bottom: 1px solid var(--border);
    background: var(--surface);
  }}
  .filter-label {{
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--muted);
    font-family: 'Space Mono', monospace;
    margin-right: 4px;
  }}
  .filter-btn {{
    background: var(--bg);
    border: 1px solid var(--border);
    color: var(--muted);
    padding: 6px 16px;
    border-radius: 6px;
    font-size: 0.78rem;
    font-family: 'Space Mono', monospace;
    cursor: pointer;
    transition: all 0.15s;
  }}
  .filter-btn:hover, .filter-btn.active {{
    border-color: var(--accent);
    color: var(--accent);
    background: rgba(0,229,255,0.05);
  }}
  .search-box {{
    margin-left: auto;
    background: var(--bg);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 6px 14px;
    border-radius: 6px;
    font-size: 0.8rem;
    font-family: 'Space Mono', monospace;
    outline: none;
    transition: border 0.15s;
    width: 220px;
  }}
  .search-box:focus {{ border-color: var(--accent); }}
  .search-box::placeholder {{ color: var(--muted); }}

  /* Table */
  .table-wrap {{
    padding: 32px 48px;
    overflow-x: auto;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.82rem;
  }}
  thead th {{
    font-family: 'Space Mono', monospace;
    font-size: 0.65rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--muted);
    padding: 8px 10px;
    text-align: left;
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
  }}
  thead th.day-col {{ text-align: center; padding: 8px 4px; min-width: 36px; }}
  tbody tr {{
    border-bottom: 1px solid rgba(30,45,69,0.5);
    transition: background 0.1s;
  }}
  tbody tr:hover {{ background: rgba(255,255,255,0.02); }}
  tbody tr.hidden {{ display: none; }}
  td {{
    padding: 10px 10px;
    vertical-align: middle;
    white-space: nowrap;
  }}
  .monitor-name {{
    font-weight: 600;
    font-size: 0.85rem;
    color: var(--text);
    min-width: 180px;
  }}
  .uptime-pct {{
    font-family: 'Space Mono', monospace;
    font-size: 0.82rem;
    font-weight: 700;
    min-width: 70px;
    text-align: right;
  }}
  .uptime-bar-cell {{ min-width: 120px; padding: 10px 12px; }}
  .uptime-bar {{
    height: 6px;
    border-radius: 3px;
    background: var(--border);
    overflow: hidden;
  }}
  .uptime-bar-fill {{
    height: 100%;
    border-radius: 3px;
    transition: width 0.3s;
  }}
  .day-cell {{
    text-align: center;
    padding: 6px 4px;
  }}
  .day-dot {{
    width: 28px;
    height: 28px;
    border-radius: 6px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-family: 'Space Mono', monospace;
    font-size: 0.58rem;
    cursor: default;
    position: relative;
    transition: transform 0.1s;
  }}
  .day-dot:hover {{ transform: scale(1.2); z-index: 10; }}
  .day-dot.up {{ background: rgba(34,197,94,0.15); color: var(--up); border: 1px solid rgba(34,197,94,0.3); }}
  .day-dot.down {{ background: rgba(239,68,68,0.15); color: var(--down); border: 1px solid rgba(239,68,68,0.3); }}
  .day-dot.partial {{ background: rgba(245,158,11,0.15); color: var(--partial); border: 1px solid rgba(245,158,11,0.3); }}
  .day-dot.nodata {{ background: var(--nodata); color: var(--muted); border: 1px solid var(--border); }}

  /* Legend */
  .legend {{
    display: flex;
    gap: 20px;
    padding: 0 48px 24px;
    flex-wrap: wrap;
  }}
  .legend-item {{
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 0.72rem;
    font-family: 'Space Mono', monospace;
    color: var(--muted);
  }}
  .legend-dot {{
    width: 12px; height: 12px;
    border-radius: 3px;
  }}

  /* Tooltip */
  .tooltip {{
    position: fixed;
    background: #1a2235;
    border: 1px solid var(--border);
    padding: 8px 12px;
    border-radius: 8px;
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    color: var(--text);
    pointer-events: none;
    z-index: 1000;
    display: none;
    box-shadow: 0 4px 20px rgba(0,0,0,0.4);
  }}

  @media (max-width: 768px) {{
    .header, .summary, .filters, .table-wrap, .legend {{ padding-left: 16px; padding-right: 16px; }}
  }}
</style>
</head>
<body>

<div class="header">
  <div class="header-top">
    <div class="logo-area">
      <h1>UPTIME <span>REPORT</span></h1>
      <p>Generated {generated_at} &nbsp;·&nbsp; {date_from} → {date_to}</p>
    </div>
    <div class="meta">
      <div>{len(monitors)} monitors tracked</div>
      <div>{len(all_days)} days of data</div>
    </div>
  </div>
</div>

<div class="summary" id="summary-cards">
</div>

<div class="filters">
  <span class="filter-label">Filter:</span>
  <button class="filter-btn active" onclick="filterMonitors('all', this)">All</button>
  <button class="filter-btn" onclick="filterMonitors('issues', this)">Has Issues</button>
  <button class="filter-btn" onclick="filterMonitors('perfect', this)">100% Uptime</button>
  <input class="search-box" type="text" placeholder="Search monitors..." oninput="searchMonitors(this.value)" />
</div>

<div class="legend">
  <div class="legend-item"><div class="legend-dot" style="background:rgba(34,197,94,0.3);border:1px solid rgba(34,197,94,0.5)"></div> ≥99% up</div>
  <div class="legend-item"><div class="legend-dot" style="background:rgba(245,158,11,0.3);border:1px solid rgba(245,158,11,0.5)"></div> 90–99% up</div>
  <div class="legend-item"><div class="legend-dot" style="background:rgba(239,68,68,0.3);border:1px solid rgba(239,68,68,0.5)"></div> &lt;90% up</div>
  <div class="legend-item"><div class="legend-dot" style="background:#1e2d45;border:1px solid #1e2d45"></div> No data</div>
</div>

<div class="table-wrap">
  <table id="main-table">
    <thead>
      <tr>
        <th>Monitor</th>
        <th style="text-align:right">Overall</th>
        <th class="uptime-bar-cell"></th>
        {"".join(f'<th class="day-col">{d}</th>' for d in day_labels)}
      </tr>
    </thead>
    <tbody id="table-body">
    </tbody>
  </table>
</div>

<div class="tooltip" id="tooltip"></div>

<script>
const monitorData = {json.dumps(monitor_data)};
const dayLabels = {json.dumps(day_labels)};

function uptimeColor(pct) {{
  if (pct === null) return 'nodata';
  if (pct >= 99) return 'up';
  if (pct >= 90) return 'partial';
  return 'down';
}}

function pctColor(pct) {{
  if (pct === null) return '#64748b';
  if (pct >= 99) return '#22c55e';
  if (pct >= 90) return '#f59e0b';
  return '#ef4444';
}}

function barColor(pct) {{
  if (pct === null) return '#1e2d45';
  if (pct >= 99) return '#22c55e';
  if (pct >= 90) return '#f59e0b';
  return '#ef4444';
}}

function buildTable() {{
  const tbody = document.getElementById('table-body');
  tbody.innerHTML = '';
  monitorData.forEach((m, idx) => {{
    const pct = m.overall;
    const tr = document.createElement('tr');
    tr.dataset.name = m.name.toLowerCase();
    tr.dataset.pct = pct;

    let dayCells = m.daily.map((d, i) => {{
      const cls = uptimeColor(d);
      const label = d !== null ? d.toFixed(1) + '%' : '—';
      return `<td class="day-cell"><div class="day-dot ${{cls}}" 
        onmouseenter="showTip(event,'${{dayLabels[i]}}: ${{label}}')"
        onmouseleave="hideTip()">${{d !== null && d < 100 ? '!' : ''}}</div></td>`;
    }}).join('');

    tr.innerHTML = `
      <td class="monitor-name">${{m.name}}</td>
      <td class="uptime-pct" style="color:${{pctColor(pct)}}">${{pct !== null ? pct.toFixed(2) + '%' : 'N/A'}}</td>
      <td class="uptime-bar-cell">
        <div class="uptime-bar">
          <div class="uptime-bar-fill" style="width:${{pct ?? 0}}%;background:${{barColor(pct)}}"></div>
        </div>
      </td>
      ${{dayCells}}
    `;
    tbody.appendChild(tr);
  }});
}}

function buildSummary() {{
  const total = monitorData.length;
  const perfect = monitorData.filter(m => m.overall === 100).length;
  const issues = monitorData.filter(m => m.overall !== null && m.overall < 99).length;
  const avg = monitorData.filter(m => m.overall !== null).reduce((a, m) => a + m.overall, 0) / total;
  
  document.getElementById('summary-cards').innerHTML = `
    <div class="card blue"><div class="card-label">Total Monitors</div><div class="card-value">${{total}}</div></div>
    <div class="card green"><div class="card-label">100% Uptime</div><div class="card-value">${{perfect}}</div></div>
    <div class="card yellow"><div class="card-label">Has Issues</div><div class="card-value">${{issues}}</div></div>
    <div class="card ${{avg >= 99 ? 'green' : avg >= 90 ? 'yellow' : 'red'}}"><div class="card-label">Avg Uptime</div><div class="card-value">${{avg.toFixed(1)}}%</div></div>
  `;
}}

function filterMonitors(type, btn) {{
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('#table-body tr').forEach(tr => {{
    const pct = parseFloat(tr.dataset.pct);
    if (type === 'all') tr.classList.remove('hidden');
    else if (type === 'issues') tr.classList.toggle('hidden', pct >= 99 || isNaN(pct));
    else if (type === 'perfect') tr.classList.toggle('hidden', pct !== 100);
  }});
}}

function searchMonitors(val) {{
  const q = val.toLowerCase();
  document.querySelectorAll('#table-body tr').forEach(tr => {{
    tr.classList.toggle('hidden', !tr.dataset.name.includes(q));
  }});
}}

const tooltip = document.getElementById('tooltip');
function showTip(e, text) {{
  tooltip.textContent = text;
  tooltip.style.display = 'block';
  moveTip(e);
}}
function moveTip(e) {{
  tooltip.style.left = (e.clientX + 12) + 'px';
  tooltip.style.top = (e.clientY - 30) + 'px';
}}
function hideTip() {{ tooltip.style.display = 'none'; }}
document.addEventListener('mousemove', e => {{ if (tooltip.style.display !== 'none') moveTip(e); }});

buildSummary();
buildTable();
</script>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Report saved to: {output_path}")
    print(f"Monitors: {len(monitors)}, Days: {len(all_days)}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Uptime Kuma HTML report")
    parser.add_argument("--db", required=True, help="Path to kuma.db")
    parser.add_argument("--days", type=int, default=30, help="Number of days (default: 30)")
    parser.add_argument("--output", default="uptime_report.html", help="Output HTML file")
    args = parser.parse_args()
    generate_report(args.db, args.days, args.output)