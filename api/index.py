import csv
import io
import re
import sqlite3
import sys
from pathlib import Path

from flask import Flask, jsonify, make_response, render_template_string, request

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from src.config import get_settings
from src.models import STORED_COLUMNS

settings = get_settings()
DATABASE_PATH = settings.database_path
TABLE_NAME = settings.table_name
RADIUS_THRESHOLD = settings.radius_threshold
MAX_LIMIT = 500
DEFAULT_LIMIT = 50

app = Flask(__name__)

PAGE = r'''<!DOCTYPE html>
<html lang="en">
 <head>
  <meta charset="utf-8"/>
  <meta content="width=device-width, initial-scale=1" name="viewport"/>
  <meta content="Confirmed exoplanet measurements and exploratory analysis from the NASA Exoplanet Archive." name="description"/>
  <title>P4AI Project 1 | Exoplanet Classification</title>
  <link href="https://fonts.googleapis.com" rel="preconnect"/>
  <link crossorigin="" href="https://fonts.gstatic.com" rel="preconnect"/>
  <link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&amp;family=DM+Sans:wght@400;500;600;700&amp;family=Playfair+Display:wght@500;600&amp;display=swap" rel="stylesheet"/>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js">
  </script>
  <style>
   :root {
    --paper: #f3f1eb;
    --white: #fffefa;
    --ink: #202b35;
    --muted: #68737b;
    --line: #d9d8d0;
    --navy: #29465a;
    --blue: #62869a;
    --rust: #b45c3d;
    --gold: #c59a50;
    --green: #718879;
    --soft-blue: #e8eef0;
    --soft-rust: #f3e9e3;
    --shadow: 0 3px 14px rgba(32, 43, 53, 0.045);
  }

* {
  box-sizing:border-box}

body {
  margin:0;
  background:var(--paper);
  color:var(--ink);
  font-family:'DM Sans',sans-serif}

.page {
  width:min(1440px,calc(100% - 64px));
  margin:auto}

.masthead {
  display:flex;
  justify-content:space-between;
  align-items:center;
  gap:20px;
  padding:22px 0 17px;
  border-bottom:1px solid var(--line)}

.wordmark {
  font-size:12px;
  font-weight:700;
  letter-spacing:.17em;
  color:var(--navy)}

.mast-meta {
  display:flex;
  gap:20px;
  flex-wrap:wrap;
  color:var(--muted);
  font:11px 'DM Mono',monospace;
  text-transform:uppercase}

.dot {
  display:inline-block;
  width:7px;
  height:7px;
  border-radius:50%;
  background:var(--green);
  margin-right:7px}

.intro {
  display:grid;
  grid-template-columns:minmax(0,1.45fr) minmax(230px,.55fr);
  gap:48px;
  align-items:end;
  padding:50px 0 35px}

.eyebrow,.kicker {
  color:var(--rust);
  font:500 11px 'DM Mono',monospace;
  letter-spacing:.14em;
  text-transform:uppercase}

.eyebrow {
  margin-bottom:14px}

h1 {
  margin:0;
  font:500 clamp(42px,5.6vw,72px)/.98 'Playfair Display',Georgia,serif;
  letter-spacing:-.045em}

.intro p {
  max-width:740px;
  margin:18px 0 0;
  color:var(--muted);
  font-size:15px;
  line-height:1.75}

.intro-note {
  border-left:2px solid var(--gold);
  padding:4px 0 4px 18px;
  color:var(--muted);
  font-size:13px;
  line-height:1.7}

.intro-note strong {
  display:block;
  color:var(--ink);
  font:600 16px 'Playfair Display',Georgia,serif;
  margin-bottom:5px}

.section-head {
  display:flex;
  justify-content:space-between;
  align-items:center;
  gap:15px;
  border-top:1px solid var(--line);
  padding:14px 0 12px;
  margin-top:4px}

.section-head h2 {
  margin:0;
  font:500 11px 'DM Mono',monospace;
  letter-spacing:.12em;
  text-transform:uppercase}

.section-head span {
  color:var(--muted);
  font:10px 'DM Mono',monospace}

.metrics {
  display:grid;
  grid-template-columns:repeat(4,1fr);
  gap:12px}

.metric,.panel {
  background:var(--white);
  border:1px solid var(--line);
  box-shadow:var(--shadow)}

.metric {
  padding:19px;
  min-height:118px}

.metric-label {
  color:var(--muted);
  font:11px 'DM Mono',monospace;
  text-transform:uppercase;
  letter-spacing:.08em}

.metric-value {
  margin-top:13px;
  font:500 36px/1 'Playfair Display',Georgia,serif}

.metric-foot {
  margin-top:9px;
  color:var(--muted);
  font-size:11px}

.analysis-grid {
  display:grid;
  grid-template-columns:1fr 1fr;
  gap:14px}

.panel-head {
  padding:18px 20px 12px;
  border-bottom:1px solid #e8e6df}

.panel h3 {
  margin:5px 0 0;
  font:600 18px 'Playfair Display',Georgia,serif}

.panel-sub {
  margin-top:5px;
  color:var(--muted);
  font-size:11px;
  line-height:1.55}

.chart-wrap {
  height:290px;
  padding:16px 18px}

.lower-grid {
  display:grid;
  grid-template-columns:.85fr 1.15fr;
  gap:14px;
  margin-top:14px}

.method-list {
  padding:12px 20px 17px}

.method-row {
  display:grid;
  grid-template-columns:minmax(90px,1fr) 2fr 48px;
  gap:12px;
  align-items:center;
  padding:10px 0;
  border-bottom:1px solid #eeece6;
  font-size:11px}

.method-row:last-child {
  border:0}

.track {
  height:7px;
  background:#eceae3}

.fill {
  height:100%;
  background:var(--blue)}

.count {
  text-align:right;
  color:var(--muted);
  font:11px 'DM Mono',monospace}

.table-panel {
  margin-top:14px}

.table-controls {
  display:flex;
  flex-wrap:wrap;
  gap:9px;
  align-items:center;
  padding:14px 19px;
  border-bottom:1px solid #e8e6df}

.table-controls input,.table-controls select {
  border:1px solid var(--line);
  background:var(--white);
  color:var(--ink);
  padding:9px 11px;
  font:12px 'DM Sans',sans-serif;
  border-radius:2px}

.table-controls input {
  min-width:230px}

.table-count {
  margin-left:auto;
  color:var(--muted);
  font:11px 'DM Mono',monospace}

.table-scroll {
  overflow:auto;
  max-height:460px}

table {
  width:100%;
  border-collapse:collapse;
  white-space:nowrap;
  font-size:11px}

th {
  position:sticky;
  top:0;
  background:#eeede7;
  color:#4c5962;
  text-align:left;
  font:500 10px 'DM Mono',monospace;
  text-transform:uppercase;
  letter-spacing:.05em;
  z-index:1}

th,td {
  padding:11px 13px;
  border-bottom:1px solid #eeece6}

td.num {
  text-align:right;
  font-variant-numeric:tabular-nums}

tbody tr:hover {
  background:#f7f5ef}

.pill {
  display:inline-block;
  padding:4px 7px;
  font-size:10px}

.small {
  background:var(--soft-blue);
  color:var(--navy)}

.large {
  background:var(--soft-rust);
  color:#91472f}

.notes {
  display:grid;
  grid-template-columns:1fr 1fr;
  gap:14px;
  margin-top:14px}

.note {
  padding:17px 19px;
  background:#eeece5;
  border-left:2px solid var(--gold);
  color:var(--muted);
  font-size:11px;
  line-height:1.7}

.note strong {
  display:block;
  color:var(--ink);
  font:600 15px 'Playfair Display',Georgia,serif;
  margin-bottom:5px}

footer {
  display:flex;
  justify-content:space-between;
  gap:20px;
  padding:24px 0 32px;
  margin-top:25px;
  border-top:1px solid var(--line);
  color:var(--muted);
  font-size:10px;
  line-height:1.6}

a {
  color:var(--navy)}

.table-actions {
  display:flex;
  gap:8px;
  margin-left:auto;
}

.action-button {
  border:1px solid var(--navy);
  background:var(--navy);
  color:#fffefa;
  padding:9px 12px;
  font:11px 'DM Mono',monospace;
  cursor:pointer;
}

.action-button.secondary {
  background:transparent;
  color:var(--navy);
}

.action-button:disabled {
  cursor:wait;
  opacity:.6;
}

.data-status {
  display:none;
  padding:10px 19px;
  border-bottom:1px solid var(--line);
  color:var(--muted);
  font-size:11px;
  line-height:1.5;
}

.data-status.visible {
  display:block;
}

.error {
  margin:25px 0;
  padding:19px;
  background:var(--soft-rust);
  border:1px solid #dfc4b8;
  color:#713d2d;
  font-size:13px;
  line-height:1.7}

@media(max-width:850px) {
  .page {
  width:calc(100% - 32px)}

.intro {
  grid-template-columns:1fr;
  gap:20px;
  padding-top:35px}

.metrics {
  grid-template-columns:repeat(2,1fr)}

.analysis-grid,.lower-grid {
  grid-template-columns:1fr}

}

@media(max-width:540px) {
  .masthead {
  align-items:flex-start;
  flex-direction:column}

.mast-meta {
  gap:10px}

.metrics {
  gap:8px}

.metric {
  padding:14px;
  min-height:105px}

.metric-value {
  font-size:30px}

.chart-wrap {
  height:250px;
  padding:12px}

.notes {
  grid-template-columns:1fr}

footer {
  flex-direction:column}

.table-controls input {
  min-width:100%;
  width:100%}

.table-actions {
  width:100%;
  margin-left:0;
}

.table-actions .action-button {
  flex:1;
}

.table-count {
  margin-left:0;
  width:100%}

}
  </style>
 </head>
 <body>
  <main class="page">
   <header class="masthead">
    <div class="wordmark">
     P4AI / Project 01
    </div>
    <div class="mast-meta">
     <span>
      <i class="dot">
      </i>
      NASA Exoplanet Archive
     </span>
     <span>
      PSCompPars
     </span>
     <span>
      Earth units
     </span>
    </div>
   </header>
   <section class="intro">
    <div>
     <div class="eyebrow">
      Automated exoplanet structural classification
     </div>
     <h1>
      Exoplanet
      <br/>
      structural classification.
     </h1>
     <p>
      Exploratory analysis of confirmed exoplanets using planetary radius, orbital period, equilibrium temperature and host-star measurements from the NASA Exoplanet Archive.
     </p>
    </div>
    <aside class="intro-note">
     <strong>
      Size classification
     </strong>
     Planets below 2.0 Earth radii are grouped as small-size; planets at or above 2.0 Earth radii are grouped as larger-size. This classification uses radius only.
    </aside>
   </section>
   
  {% if error %}
   <div class="error">
    <strong>
     Dashboard data is not available.
    </strong>
    <br/>
    {{ error }}
    <br/>
    <br/>
    Run
    <code>
     python run_pipeline.py
    </code>
    locally, then commit
    <code>
     outputs/exoplanets.db
    </code>
    to GitHub and redeploy Vercel.
   </div>
   
  {% else %}
   <div class="section-head">
    <h2>
     01 / Catalogue at a glance
    </h2>
    <span>
     SQLite snapshot · {{ total }} validated records
    </span>
   </div>
   <section class="metrics">
    <article class="metric">
     <div class="metric-label">
      Confirmed planets
     </div>
     <div class="metric-value">
      {{ total }}
     </div>
     <div class="metric-foot">
      Validated records in the local database
     </div>
    </article>
    <article class="metric">
     <div class="metric-label">
      Small-size group
     </div>
     <div class="metric-value">
      {{ small }}
     </div>
     <div class="metric-foot">
      Below 2.0 Earth radii · {{ small_pct }}%
     </div>
    </article>
    <article class="metric">
     <div class="metric-label">
      Larger-size group
     </div>
     <div class="metric-value">
      {{ larger }}
     </div>
     <div class="metric-foot">
      2.0 Earth radii or above · {{ larger_pct }}%
     </div>
    </article>
    <article class="metric">
     <div class="metric-label">
      Discovery methods
     </div>
     <div class="metric-value">
      {{ method_count }}
     </div>
     <div class="metric-foot">
      Distinct methods in this snapshot
     </div>
    </article>
   </section>
   <div class="section-head">
    <h2>
     02 / Measurement patterns
    </h2>
    <span>
     Exploratory analysis · not predictive modelling
    </span>
   </div>
   <section class="analysis-grid">
    <article class="panel">
     <div class="panel-head">
      <div class="kicker">
       Distribution / radius
      </div>
      <h3>
       Planetary radius distribution
      </h3>
      <div class="panel-sub">
       Confirmed planets grouped by radius. The dashed line marks the project's 2.0 Earth-radius threshold.
      </div>
     </div>
     <div class="chart-wrap">
      <canvas id="radiusChart">
      </canvas>
     </div>
    </article>
    <article class="panel">
     <div class="panel-head">
      <div class="kicker">
       Orbit / scale
      </div>
      <h3>
       Orbital period and planet size
      </h3>
      <div class="panel-sub">
       Logarithmic axes show the wide range of orbital periods and planetary radii.
      </div>
     </div>
     <div class="chart-wrap">
      <canvas id="orbitChart">
      </canvas>
     </div>
    </article>
   </section>
   <section class="lower-grid">
    <article class="panel">
     <div class="panel-head">
      <div class="kicker">
       Catalogue / discovery
      </div>
      <h3>
       Discovery methods
      </h3>
      <div class="panel-sub">
       Confirmed planets grouped by reported discovery method.
      </div>
     </div>
     <div class="method-list">
      
  {% for item in methods %}
      <div class="method-row">
       <span>
        {{ item.name }}
       </span>
       <div class="track">
        <div class="fill" style="width:{{ item.pct }}%">
        </div>
       </div>
       <span class="count">
        {{ item.count }}
       </span>
      </div>
      
  {% endfor %}
     </div>
    </article>
    <article class="panel">
     <div class="panel-head">
      <div class="kicker">
       Data quality / completeness
      </div>
      <h3>
       Missing measurements
      </h3>
      <div class="panel-sub">
       Share of records without a value in each physical or stellar measurement.
      </div>
     </div>
     <div class="chart-wrap">
      <canvas id="missingChart">
      </canvas>
     </div>
    </article>
   </section>
   <section class="panel table-panel">
    <div class="panel-head">
     <div class="kicker">
      Records / SQLite
     </div>
     <h3>
      Browse the validated catalogue
     </h3>
     <div class="panel-sub">
      Search planet or host-star names and filter by discovery method.
     </div>
    </div>
    <div class="table-controls">
     <input aria-label="Search planet or host star" id="searchInput" placeholder="Search planet or host star" type="search"/>
     <select aria-label="Filter by discovery method" id="methodFilter">
      <option value="">
       All methods
      </option>
      
  {% for method in method_names %}
      <option value="{{ method }}">
       {{ method }}
      </option>
      
  {% endfor %}
     </select>
     <select aria-label="Rows to display" id="limitSelect">
      <option>
       25
      </option>
      <option selected="">
       50
      </option>
      <option>
       100
      </option>
      <option>
       250
      </option>
      <option>
       500
      </option>
     </select>
     <div class="table-actions">
      <button class="action-button" id="exportButton" type="button">
       Export CSV
      </button>
     </div>
     <span class="table-count" id="tableCount">
      Loading records…
     </span>
    </div>
    <div class="table-scroll">
     <table>
      <thead>
       <tr>
        <th>
         Planet
        </th>
        <th>
         Host star
        </th>
        <th>
         Discovery
        </th>
        <th>
         Radius (R⊕)
        </th>
        <th>
         Mass (M⊕)
        </th>
        <th>
         Orbital period (days)
        </th>
        <th>
         Equilibrium temp. (K)
        </th>
        <th>
         Size group
        </th>
       </tr>
      </thead>
      <tbody id="planetRows">
       <tr>
        <td colspan="8">
         Loading catalogue…
        </td>
       </tr>
      </tbody>
     </table>
    </div>
   </section>
   <section class="notes">
    <div class="note">
     <strong>
      What this classification means
     </strong>
     Groups are derived from planetary radius only. “Small-size” is not a direct measurement of a rocky interior, and “larger-size” includes a range of possible planet types.
    </div>
    <div class="note">
     <strong>
      How to interpret the plots
     </strong>
     The archive is shaped by detection and follow-up biases. Missing measurements and correlations should be considered before selecting features for later machine-learning projects. Masses that NASA estimated from the radius were removed, because they would leak the answer into the features.
    </div>
   </section>
   
  {% endif %}
   <footer>
    <span>
     Data source:
     <a href="https://exoplanetarchive.ipac.caltech.edu/" rel="noreferrer" target="_blank">
      NASA Exoplanet Archive
     </a>
     · Table:
     <code>
      pscomppars
     </code>
    </span>
    <span>
     P4AI Project 1 · ETL + EDA · SQLite database
    </span>
   </footer>
  </main>
  
  {% if not error %}
  <script>
    const radiusData = {{ radius_data|tojson }};
    const orbitData = {{ orbit_data|tojson }};
    const missingData = {{ missing_data|tojson }};

    Chart.defaults.color = "#68737b";
    Chart.defaults.font.family = "'DM Mono', monospace";
    Chart.defaults.font.size = 10;

    new Chart(document.getElementById("radiusChart"), {
      type: "bar",
      data: {
        labels: radiusData.labels,
        datasets: [{
          data: radiusData.values,
          backgroundColor: radiusData.labels.map((_, index) =>
            index < radiusData.boundaryIndex ? "#62869a" : "#b45c3d"
          ),
          borderWidth: 0
        }]
      },
      options: {
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { grid: { display: false }, ticks: { maxTicksLimit: 9 } },
          y: {
            beginAtZero: true,
            grid: { color: "#eceae3" },
            title: { display: true, text: "Number of planets" }
          }
        }
      }
    });

    new Chart(document.getElementById("orbitChart"), {
      type: "scatter",
      data: {
        datasets: [
          {
            label: "Small-size",
            data: orbitData.small,
            backgroundColor: "rgba(98, 134, 154, 0.55)",
            pointRadius: 3
          },
          {
            label: "Larger-size",
            data: orbitData.large,
            backgroundColor: "rgba(180, 92, 61, 0.48)",
            pointRadius: 3
          }
        ]
      },
      options: {
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom", labels: { usePointStyle: true, boxWidth: 7 } }
        },
        scales: {
          x: {
            type: "logarithmic",
            title: { display: true, text: "Orbital period (days)" },
            grid: { color: "#eceae3" }
          },
          y: {
            type: "logarithmic",
            title: { display: true, text: "Planet radius (Earth radii)" },
            grid: { color: "#eceae3" }
          }
        }
      }
    });

    new Chart(document.getElementById("missingChart"), {
      type: "bar",
      data: {
        labels: missingData.labels,
        datasets: [{
          data: missingData.values,
          backgroundColor: "#718879",
          borderWidth: 0,
          barThickness: 17
        }]
      },
      options: {
        indexAxis: "y",
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: {
            min: 0,
            max: 100,
            title: { display: true, text: "Missing records (%)" },
            grid: { color: "#eceae3" }
          },
          y: { grid: { display: false } }
        }
      }
    });

    const tableBody = document.getElementById("planetRows");
    const searchInput = document.getElementById("searchInput");
    const methodFilter = document.getElementById("methodFilter");
    const limitSelect = document.getElementById("limitSelect");
    const tableCount = document.getElementById("tableCount");
    const exportButton = document.getElementById("exportButton");

    let searchTimer;

    function escapeHtml(value) {
      return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
      })[character]);
    }

    function formatCell(value, numeric = false) {
      const className = numeric ? ' class="num"' : "";
      if (value === null || value === undefined || value === "") {
        return `<td${className}>—</td>`;
      }
      return `<td${className}>${escapeHtml(value)}</td>`;
    }

    function renderRows(records) {
      if (!records.length) {
        tableBody.innerHTML = '<tr><td colspan="8">No matching records.</td></tr>';
        return;
      }

      tableBody.innerHTML = records.map(planet => {
        const isSmall = planet.size_class === "small_size";
        const sizeLabel = isSmall ? "Small-size" : "Larger-size";
        const sizeStyle = isSmall ? "small" : "large";

        return `
          <tr>
            ${formatCell(planet.pl_name)}
            ${formatCell(planet.hostname)}
            ${formatCell(planet.discoverymethod)}
            ${formatCell(planet.pl_rade, true)}
            ${formatCell(planet.pl_bmasse, true)}
            ${formatCell(planet.pl_orbper, true)}
            ${formatCell(planet.pl_eqt, true)}
            <td><span class="pill ${sizeStyle}">${sizeLabel}</span></td>
          </tr>
        `;
      }).join("");
    }

    async function loadSnapshotRows() {
      const parameters = new URLSearchParams({ limit: limitSelect.value });
      if (methodFilter.value) parameters.set("method", methodFilter.value);
      if (searchInput.value.trim()) parameters.set("search", searchInput.value.trim());

      tableBody.innerHTML = '<tr><td colspan="8">Loading catalogue…</td></tr>';

      try {
        const response = await fetch(`/api?${parameters}`);
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Could not load records.");

        tableCount.textContent =
          `${result.count.toLocaleString()} matching records · ${result.data.length} shown`;
        renderRows(result.data);
      } catch (error) {
        tableCount.textContent = "Unavailable";
        tableBody.innerHTML =
          `<tr><td colspan="8">${escapeHtml(error.message)}</td></tr>`;
      }
    }

    function loadRows() {
      loadSnapshotRows();
    }

    function exportCsv() {
      const parameters = new URLSearchParams();
      if (methodFilter.value) parameters.set("method", methodFilter.value);
      if (searchInput.value.trim()) parameters.set("search", searchInput.value.trim());
      window.location.href = `/api/export.csv?${parameters}`;
    }

    function scheduleSearch() {
      window.clearTimeout(searchTimer);
      searchTimer = window.setTimeout(loadRows, 250);
    }

    searchInput.addEventListener("input", scheduleSearch);
    methodFilter.addEventListener("change", loadRows);
    limitSelect.addEventListener("change", loadRows);
    exportButton.addEventListener("click", exportCsv);

    loadRows();
  </script>
  
  {% endif %}
 </body>
</html>'''

def connect_database():
    """Open the committed SQLite snapshot in read-only mode."""
    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(
            "The SQLite snapshot is missing. Run the local ETL pipeline "
            "and commit outputs/exoplanets.db."
        )

    database_uri = f"file:{DATABASE_PATH}?mode=ro"
    return sqlite3.connect(database_uri, uri=True)


def get_dashboard_data():
    """Prepare the summary values used by the dashboard."""
    with connect_database() as connection:
        cursor = connection.execute(
            f"SELECT * FROM {TABLE_NAME} ORDER BY pl_name"
        )
        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()

    if not rows:
        raise ValueError("The SQLite database contains no planet records.")

    required_columns = {
        "pl_name",
        "hostname",
        "discoverymethod",
        "pl_rade",
        "pl_orbper",
        "size_class",
    }
    missing_columns = required_columns.difference(columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"The database is missing required columns: {missing}.")

    planets = [dict(zip(columns, row)) for row in rows]
    total = len(planets)
    small_count = sum(
        planet["size_class"] == "small_size" for planet in planets
    )
    larger_count = total - small_count

    method_counts = {}
    for planet in planets:
        method = planet["discoverymethod"] or "Unknown"
        method_counts[method] = method_counts.get(method, 0) + 1

    top_methods = sorted(
        method_counts.items(),
        key=lambda item: item[1],
        reverse=True,
    )[:8]
    largest_method_count = max(
        (count for _, count in top_methods),
        default=1,
    )
    methods = [
        {
            "name": name,
            "count": count,
            "pct": round(count / largest_method_count * 100),
        }
        for name, count in top_methods
    ]

    radius_bins = [
        (0, 0.5),
        (0.5, 1),
        (1, 1.5),
        (1.5, 2),
        (2, 2.5),
        (2.5, 3),
        (3, 4),
        (4, 5),
        (5, 7.5),
        (7.5, 10),
        (10, 15),
        (15, 20),
        (20, 30),
        (30, 50),
        (50, 100),
    ]
    radii = [
        float(planet["pl_rade"])
        for planet in planets
        if planet["pl_rade"] is not None
    ]
    radius_data = {
        "labels": [f"{lower:g}–{upper:g}" for lower, upper in radius_bins],
        "values": [
            sum(lower <= radius < upper for radius in radii)
            for lower, upper in radius_bins
        ],
        "boundaryIndex": 4,
    }

    small_points = []
    larger_points = []
    for planet in planets:
        period = planet.get("pl_orbper")
        radius = planet.get("pl_rade")
        if period is None or radius is None or period <= 0 or radius <= 0:
            continue

        point = {"x": float(period), "y": float(radius)}
        if planet["size_class"] == "small_size":
            small_points.append(point)
        else:
            larger_points.append(point)

    orbit_data = {
        "small": small_points,
        "large": larger_points,
    }

    measurements = [
        ("pl_rade", "Planet radius"),
        ("pl_bmasse", "Planet mass"),
        ("pl_orbper", "Orbital period"),
        ("pl_eqt", "Equilibrium temp."),
        ("st_teff", "Host-star temp."),
        ("st_rad", "Host-star radius"),
        ("st_mass", "Host-star mass"),
    ]
    missing_data = {"labels": [], "values": []}
    for column, label in measurements:
        if column not in columns:
            continue

        missing_count = sum(
            planet[column] is None for planet in planets
        )
        missing_data["labels"].append(label)
        missing_data["values"].append(
            round(missing_count / total * 100, 1)
        )

    return {
        "total": f"{total:,}",
        "small": f"{small_count:,}",
        "larger": f"{larger_count:,}",
        "small_pct": round(small_count / total * 100, 1),
        "larger_pct": round(larger_count / total * 100, 1),
        "method_count": len(method_counts),
        "methods": methods,
        "method_names": sorted(method_counts),
        "radius_data": radius_data,
        "orbit_data": orbit_data,
        "missing_data": missing_data,
    }


def build_filters():
    """Turn the method and search query parameters into a safe SQL WHERE clause."""
    method = request.args.get("method", "").strip()
    search = request.args.get("search", "").strip()
    conditions, parameters = [], []

    if method:
        conditions.append("discoverymethod = ?")
        parameters.append(method)
    if search:
        conditions.append("(pl_name LIKE ? OR hostname LIKE ?)")
        parameters.extend([f"%{search}%", f"%{search}%"])

    where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    return where_clause, parameters, method


@app.get("/")
def home():
    try:
        dashboard_data = get_dashboard_data()
        return render_template_string(
            PAGE,
            error=None,
            **dashboard_data,
        )
    except (FileNotFoundError, ValueError, sqlite3.Error) as error:
        app.logger.warning("Dashboard data could not be loaded: %s", error)
        return render_template_string(PAGE, error=str(error)), 503


@app.get("/api")
def api_planets():
    try:
        limit = int(request.args.get("limit", str(DEFAULT_LIMIT)))
    except (TypeError, ValueError):
        return jsonify(
            {"error": "The limit parameter must be an integer."}
        ), 400

    if not 1 <= limit <= MAX_LIMIT:
        return jsonify(
            {"error": f"The limit must be between 1 and {MAX_LIMIT}."}
        ), 400

    where_clause, parameters, _ = build_filters()

    try:
        with connect_database() as connection:
            total = connection.execute(
                f"SELECT COUNT(*) FROM {TABLE_NAME}{where_clause}",
                parameters,
            ).fetchone()[0]

            cursor = connection.execute(
                f"""
                SELECT
                    pl_name,
                    hostname,
                    discoverymethod,
                    pl_rade,
                    pl_bmasse,
                    pl_orbper,
                    pl_eqt,
                    size_class
                FROM {TABLE_NAME}
                {where_clause}
                ORDER BY pl_name
                LIMIT ?
                """,
                [*parameters, limit],
            )
            column_names = [
                description[0] for description in cursor.description
            ]
            records = [
                dict(zip(column_names, row))
                for row in cursor.fetchall()
            ]

        return jsonify(
            {
                "source": "NASA Exoplanet Archive",
                "table": "pscomppars",
                "count": total,
                "limit": limit,
                "data": records,
            }
        )
    except (FileNotFoundError, ValueError, sqlite3.Error) as error:
        app.logger.warning("Planet records could not be loaded: %s", error)
        return jsonify({"error": str(error)}), 503


@app.get("/api/export.csv")
def api_export_csv():
    """Download the validated records (optionally filtered) as a CSV file."""
    where_clause, parameters, method = build_filters()
    columns = ", ".join(STORED_COLUMNS)

    try:
        with connect_database() as connection:
            rows = connection.execute(
                f"SELECT {columns} FROM {TABLE_NAME}{where_clause} ORDER BY pl_name",
                parameters,
            ).fetchall()
    except (FileNotFoundError, ValueError, sqlite3.Error) as error:
        app.logger.warning("CSV export failed: %s", error)
        return jsonify({"error": str(error)}), 503

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(STORED_COLUMNS)
    writer.writerows(rows)

    label = re.sub(r"[^A-Za-z0-9]+", "_", method).strip("_").lower() or "all"
    response = make_response(output.getvalue())
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = f'attachment; filename="exoplanets_{label}.csv"'
    return response


@app.get("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "database_available": DATABASE_PATH.is_file(),
        }
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
