from flask import Flask, request, jsonify, redirect, url_for
import json, math, random
from itertools import permutations

app = Flask(__name__)

# ============================================================
#  DATA STORE  (in-memory)
# ============================================================
incidents = [
    {"id": 1, "name": "Cyclone Biparjoy",   "type": "Cyclone",   "location": "Gujarat",       "severity": 9, "casualties": 240, "status": "Active"},
    {"id": 2, "name": "Kerala Floods",       "type": "Flood",     "location": "Kerala",        "severity": 7, "casualties": 85,  "status": "Active"},
    {"id": 3, "name": "Uttarakhand Landslide","type":"Landslide",  "location": "Uttarakhand",   "severity": 8, "casualties": 130, "status": "Contained"},
    {"id": 4, "name": "Assam Earthquake",    "type": "Earthquake","location": "Assam",         "severity": 6, "casualties": 60,  "status": "Active"},
    {"id": 5, "name": "Mumbai Heatwave",     "type": "Heatwave",  "location": "Maharashtra",   "severity": 5, "casualties": 20,  "status": "Resolved"},
    {"id": 6, "name": "Odisha Tsunami Alert","type": "Tsunami",   "location": "Odisha",        "severity": 10,"casualties": 310, "status": "Active"},
    {"id": 7, "name": "Rajasthan Drought",   "type": "Drought",   "location": "Rajasthan",     "severity": 4, "casualties": 12,  "status": "Contained"},
    {"id": 8, "name": "HP Forest Fire",      "type": "Fire",      "location": "Himachal Pradesh","severity":6,"casualties": 45,  "status": "Active"},
]

resources = [
    {"id": 1, "name": "Medical Kits",    "weight": 10, "value": 90,  "quantity": 50,  "unit": "boxes"},
    {"id": 2, "name": "Food Packages",   "weight": 25, "value": 80,  "quantity": 200, "unit": "kg"},
    {"id": 3, "name": "Water Tankers",   "weight": 80, "value": 95,  "quantity": 15,  "unit": "trucks"},
    {"id": 4, "name": "Rescue Boats",    "weight": 60, "value": 100, "quantity": 8,   "unit": "units"},
    {"id": 5, "name": "Tents/Shelters",  "weight": 30, "value": 75,  "quantity": 100, "unit": "units"},
    {"id": 6, "name": "Generators",      "weight": 45, "value": 85,  "quantity": 20,  "unit": "units"},
    {"id": 7, "name": "Medicines",       "weight": 8,  "value": 92,  "quantity": 300, "unit": "boxes"},
    {"id": 8, "name": "Blankets",        "weight": 5,  "value": 55,  "quantity": 500, "unit": "pieces"},
]

zones = ["Delhi", "Mumbai", "Kolkata", "Chennai", "Hyderabad", "Bangalore", "Ahmedabad", "Bhopal"]
zone_graph = {
    "Delhi":     {"Mumbai": 1400, "Kolkata": 1500, "Bhopal": 700,  "Ahmedabad": 900},
    "Mumbai":    {"Delhi": 1400,  "Hyderabad": 700,"Ahmedabad": 530,"Bangalore": 980,"Chennai": 1340},
    "Kolkata":   {"Delhi": 1500,  "Bhopal": 1400,  "Hyderabad": 1500,"Chennai": 1670},
    "Chennai":   {"Mumbai": 1340, "Kolkata": 1670, "Hyderabad": 630,"Bangalore": 350},
    "Hyderabad": {"Mumbai": 700,  "Chennai": 630,  "Bangalore": 570,"Kolkata": 1500},
    "Bangalore": {"Mumbai": 980,  "Chennai": 350,  "Hyderabad": 570},
    "Ahmedabad": {"Delhi": 900,   "Mumbai": 530,   "Bhopal": 650},
    "Bhopal":    {"Delhi": 700,   "Kolkata": 1400, "Ahmedabad": 650},
}

# ============================================================
#  ALGORITHMS
# ============================================================

# --- 1. QUICK SORT ---
def quick_sort(arr, key=lambda x: x, reverse=False):
    if len(arr) <= 1:
        return arr
    pivot = arr[len(arr) // 2]
    left  = [x for x in arr if key(x) < key(pivot)]
    mid   = [x for x in arr if key(x) == key(pivot)]
    right = [x for x in arr if key(x) > key(pivot)]
    result = quick_sort(left, key) + mid + quick_sort(right, key)
    return result[::-1] if reverse else result

# --- 2. BINARY SEARCH ---
def binary_search(arr, target, key=lambda x: x):
    sorted_arr = quick_sort(arr, key=key)
    low, high = 0, len(sorted_arr) - 1
    steps = []
    while low <= high:
        mid = (low + high) // 2
        mid_val = key(sorted_arr[mid])
        steps.append({"mid": mid, "value": mid_val, "low": low, "high": high})
        if mid_val == target:
            return sorted_arr[mid], steps
        elif mid_val < target:
            low = mid + 1
        else:
            high = mid - 1
    return None, steps

# --- 3. DIJKSTRA ---
def dijkstra(graph, start, end):
    dist = {node: float('inf') for node in graph}
    prev = {node: None for node in graph}
    dist[start] = 0
    visited = set()
    steps = []

    while len(visited) < len(graph):
        # pick unvisited with min dist
        u = min((n for n in graph if n not in visited), key=lambda n: dist[n], default=None)
        if u is None or dist[u] == float('inf'):
            break
        visited.add(u)
        steps.append({"node": u, "dist": dist[u]})
        for neighbor, weight in graph[u].items():
            if neighbor not in visited:
                alt = dist[u] + weight
                if alt < dist[neighbor]:
                    dist[neighbor] = alt
                    prev[neighbor] = u

    # reconstruct path
    path, cur = [], end
    while cur:
        path.insert(0, cur)
        cur = prev[cur]
    return dist[end], path, steps, dist

# --- 4. FLOYD-WARSHALL ---
def floyd_warshall(graph):
    nodes = list(graph.keys())
    n = len(nodes)
    idx = {node: i for i, node in enumerate(nodes)}
    INF = float('inf')
    dist = [[INF]*n for _ in range(n)]
    nxt  = [[None]*n for _ in range(n)]

    for i in range(n):
        dist[i][i] = 0
    for u in graph:
        for v, w in graph[u].items():
            dist[idx[u]][idx[v]] = w
            dist[idx[v]][idx[u]] = w
            nxt[idx[u]][idx[v]] = v
            nxt[idx[v]][idx[u]] = u

    for k in range(n):
        for i in range(n):
            for j in range(n):
                if dist[i][k] + dist[k][j] < dist[i][j]:
                    dist[i][j] = dist[i][k] + dist[k][j]
                    nxt[i][j]  = nxt[i][k]

    return dist, nodes, idx

# --- 5. GREEDY RESOURCE ALLOCATION ---
def greedy_resource_allocation(resources_list, budget=1000):
    sorted_res = quick_sort(resources_list, key=lambda r: r["value"], reverse=True)
    allocated, total_cost, total_value = [], 0, 0
    for r in sorted_res:
        cost = r["weight"] * 2
        if total_cost + cost <= budget:
            total_cost  += cost
            total_value += r["value"]
            allocated.append({**r, "cost": cost, "reason": "High value-to-weight ratio"})
    return allocated, total_cost, total_value

# --- 6. 0/1 KNAPSACK (DP) ---
def knapsack_dp(items, capacity):
    n = len(items)
    dp = [[0]*(capacity+1) for _ in range(n+1)]
    for i in range(1, n+1):
        w, v = items[i-1]["weight"], items[i-1]["value"]
        for c in range(capacity+1):
            dp[i][c] = dp[i-1][c]
            if w <= c:
                dp[i][c] = max(dp[i][c], dp[i-1][c-w] + v)
    # backtrack
    selected, c = [], capacity
    for i in range(n, 0, -1):
        if dp[i][c] != dp[i-1][c]:
            selected.append(items[i-1])
            c -= items[i-1]["weight"]
    return dp[n][capacity], selected, dp

# --- 7. BRANCH & BOUND KNAPSACK ---
def branch_and_bound_knapsack(items, capacity):
    items_sorted = quick_sort(items, key=lambda x: x["value"]/x["weight"], reverse=True)
    best = {"value": 0, "items": []}
    calls = [0]

    def bound(idx, cur_weight, cur_value):
        if cur_weight >= capacity:
            return cur_value
        b = cur_value
        w = cur_weight
        for i in range(idx, len(items_sorted)):
            if w + items_sorted[i]["weight"] <= capacity:
                w += items_sorted[i]["weight"]
                b += items_sorted[i]["value"]
            else:
                frac = (capacity - w) / items_sorted[i]["weight"]
                b += frac * items_sorted[i]["value"]
                break
        return b

    def bb(idx, cur_weight, cur_value, chosen):
        calls[0] += 1
        if cur_weight <= capacity and cur_value > best["value"]:
            best["value"] = cur_value
            best["items"] = chosen[:]
        if idx >= len(items_sorted):
            return
        item = items_sorted[idx]
        # include
        if cur_weight + item["weight"] <= capacity:
            chosen.append(item)
            bb(idx+1, cur_weight+item["weight"], cur_value+item["value"], chosen)
            chosen.pop()
        # exclude – prune
        if bound(idx+1, cur_weight, cur_value) > best["value"]:
            bb(idx+1, cur_weight, cur_value, chosen)

    bb(0, 0, 0, [])
    return best["value"], best["items"], calls[0]

# --- 8. BACKTRACKING: SUM OF SUBSETS ---
def sum_of_subsets(weights, target):
    results, steps = [], []

    def backtrack(idx, current, subset):
        steps.append({"subset": subset[:], "sum": current})
        if current == target:
            results.append(subset[:])
            return
        if current > target or idx >= len(weights):
            return
        for i in range(idx, len(weights)):
            subset.append(weights[i])
            backtrack(i+1, current+weights[i], subset)
            subset.pop()

    backtrack(0, 0, [])
    return results, steps[:20]

# --- 9. GRAPH COLORING ---
def graph_coloring(graph):
    nodes = list(graph.keys())
    colors = {}
    color_names = ["Team-Alpha","Team-Beta","Team-Gamma","Team-Delta","Team-Epsilon","Team-Zeta"]

    def is_safe(node, color):
        for neighbor in graph.get(node, {}):
            if colors.get(neighbor) == color:
                return False
        return True

    def backtrack(idx):
        if idx == len(nodes):
            return True
        node = nodes[idx]
        for c in range(len(nodes)):
            if is_safe(node, c):
                colors[node] = c
                if backtrack(idx+1):
                    return True
                del colors[node]
        return False

    backtrack(0)
    num_colors = max(colors.values()) + 1 if colors else 0
    result = {node: color_names[c % len(color_names)] for node, c in colors.items()}
    return result, num_colors

# --- 10. TSP (Nearest Neighbor Heuristic) ---
def tsp_nearest_neighbor(graph, start):
    nodes = list(graph.keys())
    visited = [start]
    current = start
    total_dist = 0
    route_steps = []

    while len(visited) < len(nodes):
        neighbors = {}
        for n in nodes:
            if n not in visited:
                # BFS/Dijkstra cost
                d, _, _, all_d = dijkstra(graph, current, n)
                neighbors[n] = d
        if not neighbors:
            break
        nearest = min(neighbors, key=neighbors.get)
        route_steps.append({"from": current, "to": nearest, "dist": neighbors[nearest]})
        total_dist += neighbors[nearest]
        visited.append(nearest)
        current = nearest

    # return to start
    d_back, _, _, _ = dijkstra(graph, current, start)
    route_steps.append({"from": current, "to": start, "dist": d_back})
    total_dist += d_back
    visited.append(start)
    return visited, total_dist, route_steps

# ============================================================
#  CSS  (injected as Python string)
# ============================================================
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@400;500;600;700&family=Share+Tech+Mono&family=Barlow:wght@300;400;600&display=swap');

:root {
  --bg:      #0a0e1a;
  --panel:   #0f1626;
  --border:  #1e3a5f;
  --accent:  #00d4ff;
  --accent2: #ff4757;
  --accent3: #2ed573;
  --accent4: #ffa502;
  --text:    #c8d8e8;
  --text2:   #7a9bb5;
  --glow:    0 0 20px rgba(0,212,255,0.3);
}

* { margin:0; padding:0; box-sizing:border-box; }

body {
  font-family:'Barlow',sans-serif;
  background: var(--bg);
  color: var(--text);
  min-height:100vh;
  background-image:
    radial-gradient(ellipse at 20% 20%, rgba(0,100,200,0.08) 0%, transparent 50%),
    radial-gradient(ellipse at 80% 80%, rgba(255,71,87,0.06) 0%, transparent 50%),
    linear-gradient(180deg, #0a0e1a 0%, #080c16 100%);
}

/* SCANLINE EFFECT */
body::before {
  content:'';
  position:fixed; top:0; left:0; width:100%; height:100%;
  background: repeating-linear-gradient(0deg, transparent, transparent 2px, rgba(0,0,0,0.03) 2px, rgba(0,0,0,0.03) 4px);
  pointer-events:none; z-index:9999;
}

/* NAV */
nav {
  background: rgba(10,14,26,0.95);
  border-bottom: 1px solid var(--border);
  padding: 0 2rem;
  display:flex; align-items:center; gap:2rem;
  position:sticky; top:0; z-index:100;
  backdrop-filter: blur(10px);
  box-shadow: 0 2px 30px rgba(0,212,255,0.1);
}

.nav-brand {
  font-family:'Rajdhani',sans-serif;
  font-size:1.4rem; font-weight:700;
  color: var(--accent);
  text-shadow: var(--glow);
  letter-spacing:2px;
  padding: 1rem 0;
  text-decoration:none;
  display:flex; align-items:center; gap:.5rem;
  white-space:nowrap;
}

.nav-brand .dot { color: var(--accent2); animation: blink 1.2s infinite; }
@keyframes blink { 0%,100%{opacity:1} 50%{opacity:0} }

nav a {
  font-family:'Rajdhani',sans-serif;
  font-size:.85rem; font-weight:600;
  color: var(--text2); text-decoration:none;
  padding:.4rem .8rem;
  border: 1px solid transparent;
  border-radius:3px;
  letter-spacing:1px;
  transition: all .2s;
  text-transform:uppercase;
}
nav a:hover, nav a.active {
  color: var(--accent);
  border-color: var(--accent);
  background: rgba(0,212,255,0.05);
  text-shadow: var(--glow);
}

/* LAYOUT */
.container { max-width:1300px; margin:0 auto; padding:2rem; }

/* HERO HEADER */
.page-header {
  border-left: 3px solid var(--accent);
  padding-left:1.2rem;
  margin-bottom:2rem;
}
.page-header h1 {
  font-family:'Rajdhani',sans-serif;
  font-size:2rem; font-weight:700;
  color:#fff; letter-spacing:2px;
  text-transform:uppercase;
}
.page-header p { color: var(--text2); font-size:.9rem; margin-top:.3rem; }

/* CARDS */
.card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius:6px;
  padding:1.5rem;
  position:relative;
  overflow:hidden;
  transition: border-color .2s, box-shadow .2s;
}
.card::before {
  content:'';
  position:absolute; top:0; left:0; right:0; height:2px;
  background: linear-gradient(90deg, var(--accent), transparent);
}
.card:hover {
  border-color: rgba(0,212,255,0.4);
  box-shadow: 0 0 25px rgba(0,212,255,0.08);
}
.card h3 {
  font-family:'Rajdhani',sans-serif;
  font-size:1.1rem; font-weight:600;
  color: var(--accent); letter-spacing:1px;
  text-transform:uppercase;
  margin-bottom:1rem;
}

/* GRID */
.grid-2 { display:grid; grid-template-columns:1fr 1fr; gap:1.5rem; }
.grid-3 { display:grid; grid-template-columns:1fr 1fr 1fr; gap:1.5rem; }
.grid-4 { display:grid; grid-template-columns:1fr 1fr 1fr 1fr; gap:1rem; }
@media(max-width:900px) { .grid-2,.grid-3,.grid-4 { grid-template-columns:1fr; } }

/* STAT CARDS */
.stat-card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius:6px;
  padding:1.2rem 1.5rem;
  display:flex; align-items:center; gap:1rem;
  transition: transform .2s, box-shadow .2s;
}
.stat-card:hover { transform:translateY(-2px); box-shadow:0 8px 25px rgba(0,0,0,0.3); }
.stat-icon { font-size:2rem; }
.stat-val {
  font-family:'Share Tech Mono',monospace;
  font-size:2rem; font-weight:700; line-height:1;
}
.stat-label { font-size:.75rem; color:var(--text2); text-transform:uppercase; letter-spacing:1px; margin-top:.2rem; }

/* TABLE */
table { width:100%; border-collapse:collapse; font-size:.88rem; }
thead th {
  font-family:'Rajdhani',sans-serif;
  font-size:.8rem; letter-spacing:1.5px; text-transform:uppercase;
  color: var(--accent); font-weight:600;
  padding:.7rem 1rem;
  border-bottom: 1px solid var(--border);
  text-align:left;
}
tbody td { padding:.65rem 1rem; border-bottom:1px solid rgba(30,58,95,0.4); color:var(--text); }
tbody tr:hover { background: rgba(0,212,255,0.03); }
tbody tr:last-child td { border-bottom:none; }

/* BADGES */
.badge {
  display:inline-block; padding:.2rem .6rem;
  border-radius:3px; font-size:.72rem; font-weight:600;
  letter-spacing:.5px; text-transform:uppercase;
  font-family:'Share Tech Mono',monospace;
}
.badge-red    { background:rgba(255,71,87,0.15);  color:var(--accent2); border:1px solid rgba(255,71,87,0.3); }
.badge-green  { background:rgba(46,213,115,0.12); color:var(--accent3); border:1px solid rgba(46,213,115,0.3); }
.badge-yellow { background:rgba(255,165,2,0.12);  color:var(--accent4); border:1px solid rgba(255,165,2,0.3); }
.badge-blue   { background:rgba(0,212,255,0.1);   color:var(--accent);  border:1px solid rgba(0,212,255,0.3); }

/* SEVERITY BAR */
.sev-bar { display:flex; align-items:center; gap:.6rem; }
.sev-track { flex:1; height:6px; background:rgba(255,255,255,0.06); border-radius:3px; overflow:hidden; }
.sev-fill  { height:100%; border-radius:3px; transition:width .4s; }

/* FORMS */
.form-row { display:flex; gap:1rem; flex-wrap:wrap; margin-bottom:1rem; }
label { display:block; font-size:.78rem; color:var(--text2); text-transform:uppercase; letter-spacing:1px; margin-bottom:.3rem; }
input, select, textarea {
  background: rgba(0,0,0,0.3);
  border: 1px solid var(--border);
  border-radius:4px;
  color: var(--text);
  padding:.55rem .9rem;
  font-family:'Barlow',sans-serif;
  font-size:.9rem;
  outline:none;
  transition: border-color .2s;
  width:100%;
}
input:focus, select:focus, textarea:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px rgba(0,212,255,0.1);
}
select option { background: var(--panel); }

/* BUTTONS */
.btn {
  display:inline-flex; align-items:center; gap:.4rem;
  padding:.55rem 1.4rem;
  border-radius:4px; border:none; cursor:pointer;
  font-family:'Rajdhani',sans-serif;
  font-size:.9rem; font-weight:600; letter-spacing:1px; text-transform:uppercase;
  transition: all .2s; text-decoration:none;
}
.btn-primary {
  background: linear-gradient(135deg, #0066cc, #0099ff);
  color:#fff; box-shadow: 0 2px 15px rgba(0,153,255,0.3);
}
.btn-primary:hover { box-shadow: 0 4px 20px rgba(0,153,255,0.5); transform:translateY(-1px); }
.btn-danger {
  background: linear-gradient(135deg, #cc0022, #ff4757);
  color:#fff; box-shadow: 0 2px 15px rgba(255,71,87,0.3);
}
.btn-success {
  background: linear-gradient(135deg, #00aa44, #2ed573);
  color:#fff; box-shadow: 0 2px 15px rgba(46,213,115,0.3);
}
.btn-warn {
  background: linear-gradient(135deg, #cc7700, #ffa502);
  color:#fff;
}
.btn-ghost {
  background:transparent; color:var(--accent);
  border:1px solid var(--accent);
}
.btn-ghost:hover { background:rgba(0,212,255,0.08); }

/* RESULT BOX */
.result-box {
  background: rgba(0,0,0,0.4);
  border: 1px solid var(--border);
  border-left: 3px solid var(--accent3);
  border-radius:4px;
  padding:1.2rem; margin-top:1rem;
  font-family:'Share Tech Mono',monospace;
  font-size:.82rem; line-height:1.8;
  color: var(--accent3);
  white-space:pre-wrap;
}
.result-box.warn  { border-left-color:var(--accent4); color:var(--accent4); }
.result-box.error { border-left-color:var(--accent2); color:var(--accent2); }
.result-box.info  { border-left-color:var(--accent);  color:var(--accent); }

/* PATH DISPLAY */
.path-node {
  display:inline-flex; align-items:center;
  background: rgba(0,212,255,0.08);
  border:1px solid rgba(0,212,255,0.2);
  padding:.3rem .8rem; border-radius:20px;
  font-family:'Share Tech Mono',monospace;
  font-size:.78rem; color:var(--accent);
  margin:.2rem;
}
.path-arrow { color:var(--text2); margin:0 .2rem; }

/* MATRIX TABLE */
.matrix-wrap { overflow-x:auto; }
.matrix-table { font-family:'Share Tech Mono',monospace; font-size:.72rem; }
.matrix-table td, .matrix-table th { padding:.3rem .6rem; text-align:center; }
.matrix-diag { color:var(--accent3); }
.matrix-val  { color:var(--text); }
.matrix-inf  { color:rgba(255,255,255,0.2); }

/* KNAPSACK VIZ */
.item-chip {
  display:inline-flex; align-items:center; gap:.4rem;
  background:rgba(0,212,255,0.07);
  border:1px solid rgba(0,212,255,0.2);
  padding:.35rem .8rem; border-radius:4px; margin:.25rem;
  font-size:.82rem;
}
.item-chip.selected { background:rgba(46,213,115,0.1); border-color:rgba(46,213,115,0.3); color:var(--accent3); }

/* ALERT TICKER */
.ticker {
  background: rgba(255,71,87,0.08);
  border: 1px solid rgba(255,71,87,0.3);
  border-radius:4px; padding:.6rem 1rem;
  font-family:'Share Tech Mono',monospace;
  font-size:.8rem; color:var(--accent2);
  overflow:hidden; white-space:nowrap;
  position:relative;
}
.ticker-inner {
  display:inline-block;
  animation: scroll-left 30s linear infinite;
}
@keyframes scroll-left { from{transform:translateX(100%)} to{transform:translateX(-100%)} }

/* ALGO BADGE */
.algo-tag {
  display:inline-block;
  background: rgba(0,212,255,0.07);
  border:1px solid rgba(0,212,255,0.2);
  color:var(--accent);
  font-family:'Share Tech Mono',monospace;
  font-size:.7rem; padding:.15rem .5rem;
  border-radius:2px; margin-left:.4rem;
}

/* PROGRESS */
.progress { height:8px; background:rgba(255,255,255,0.05); border-radius:4px; overflow:hidden; margin:.4rem 0; }
.progress-fill { height:100%; border-radius:4px; transition:width .5s ease; }

/* COLORING VIZ */
.color-node {
  display:inline-flex; flex-direction:column; align-items:center;
  padding:.6rem 1rem; margin:.3rem; border-radius:6px;
  font-family:'Rajdhani',sans-serif; font-weight:600;
  font-size:.85rem; min-width:80px; text-align:center;
}

/* SECTION DIVIDER */
.divider { border:none; border-top:1px solid var(--border); margin:1.5rem 0; }

/* STEP LIST */
.step-list { list-style:none; }
.step-list li {
  display:flex; align-items:center; gap:.8rem;
  padding:.4rem 0; border-bottom:1px solid rgba(30,58,95,0.3);
  font-family:'Share Tech Mono',monospace; font-size:.8rem;
}
.step-num {
  min-width:24px; height:24px; border-radius:50%;
  background:rgba(0,212,255,0.1); border:1px solid rgba(0,212,255,0.3);
  display:flex; align-items:center; justify-content:center;
  font-size:.7rem; color:var(--accent); flex-shrink:0;
}

/* FOOTER */
footer {
  border-top:1px solid var(--border);
  padding:1.5rem 2rem;
  text-align:center;
  color:var(--text2);
  font-size:.78rem;
  letter-spacing:1px;
  margin-top:3rem;
}

/* FLASH */
.flash { padding:.8rem 1.2rem; border-radius:4px; margin-bottom:1rem; font-size:.88rem; }
.flash-success { background:rgba(46,213,115,0.1); border:1px solid rgba(46,213,115,0.3); color:var(--accent3); }
.flash-error   { background:rgba(255,71,87,0.1);  border:1px solid rgba(255,71,87,0.3);  color:var(--accent2); }

/* TABS */
.tabs { display:flex; gap:.5rem; margin-bottom:1.5rem; flex-wrap:wrap; }
.tab-btn {
  padding:.45rem 1.2rem;
  background:transparent;
  border:1px solid var(--border);
  border-radius:4px; cursor:pointer;
  font-family:'Rajdhani',sans-serif;
  font-size:.85rem; font-weight:600; letter-spacing:1px;
  text-transform:uppercase; color:var(--text2);
  transition:all .2s;
}
.tab-btn:hover, .tab-btn.active {
  background:rgba(0,212,255,0.08);
  border-color:var(--accent); color:var(--accent);
}
.tab-panel { display:none; }
.tab-panel.active { display:block; }
"""

# ============================================================
#  HTML HELPERS
# ============================================================

def html_page(title, body, active_nav="dashboard"):
    nav_links = [
        ("dashboard",   "/",               "⬡ Dashboard"),
        ("incidents",   "/incidents",      "⚠ Incidents"),
        ("routes",      "/routes",         "◈ Route Planner"),
        ("resources",   "/resources",      "◻ Resources"),
        ("algorithms",  "/algorithms",     "⬟ Algorithms"),
        ("reports",     "/reports",        "◈ Reports"),
    ]
    nav_html = ""
    for key, href, label in nav_links:
        cls = ' class="active"' if key == active_nav else ""
        nav_html += f'<a href="{href}"{cls}>{label}</a>'

    alerts = quick_sort(incidents, key=lambda x: x["severity"], reverse=True)
    active_alerts = [i for i in alerts if i["status"] == "Active"]
    ticker_text = "  ⬥  ".join([f'🔴 {a["name"]} | {a["location"]} | SEV:{a["severity"]}' for a in active_alerts])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{title} — AEGIS Disaster Command</title>
<style>{CSS}</style>
</head>
<body>
<nav>
  <a href="/" class="nav-brand">
    <span>AEGIS</span><span class="dot">●</span><span style="color:#fff;font-size:.9rem;font-weight:400">COMMAND</span>
  </a>
  {nav_html}
  <span style="margin-left:auto;font-family:'Share Tech Mono',monospace;font-size:.75rem;color:var(--accent3)">● LIVE</span>
</nav>
<div class="ticker">
  <span class="ticker-inner">
    🚨 ACTIVE ALERTS: {ticker_text} &nbsp;&nbsp;&nbsp; — AEGIS DISASTER MANAGEMENT SYSTEM — STAY ALERT —
  </span>
</div>
<div class="container">
  {body}
</div>
<footer>
  AEGIS DISASTER COMMAND SYSTEM &nbsp;|&nbsp; All Algorithms Active &nbsp;|&nbsp;
  QuickSort · BinarySearch · Dijkstra · Floyd-Warshall · Greedy · DP-Knapsack · B&amp;B · Backtracking · GraphColoring · TSP
</footer>
<script>
function switchTab(group, id) {{
  document.querySelectorAll('[data-tab-group="'+group+'"]').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('[data-tab-btn="'+group+'"]').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  event.target.classList.add('active');
}}
</script>
</body>
</html>"""

def severity_bar(s):
    colors = {range(1,4):"#2ed573", range(4,7):"#ffa502", range(7,9):"#ff6b35", range(10,11):"#ff4757"}
    color = "#ff4757"
    for r, c in colors.items():
        if s in r: color = c; break
    return f'<div class="sev-bar"><div class="sev-track"><div class="sev-fill" style="width:{s*10}%;background:{color}"></div></div><span style="font-family:\'Share Tech Mono\',monospace;font-size:.8rem;color:{color}">{s}/10</span></div>'

def status_badge(s):
    m = {"Active":"badge-red","Contained":"badge-yellow","Resolved":"badge-green"}
    return f'<span class="badge {m.get(s,"badge-blue")}">{s}</span>'

def disaster_type_icon(t):
    icons = {"Flood":"🌊","Cyclone":"🌀","Earthquake":"🏚","Landslide":"⛰","Fire":"🔥","Heatwave":"☀","Tsunami":"🌊","Drought":"🏜"}
    return icons.get(t, "⚠")

# ============================================================
#  ROUTES
# ============================================================

@app.route("/")
def dashboard():
    total_inc    = len(incidents)
    active_inc   = len([i for i in incidents if i["status"] == "Active"])
    total_cas    = sum(i["casualties"] for i in incidents)
    sorted_sev   = quick_sort(incidents, key=lambda x: x["severity"], reverse=True)
    top3         = sorted_sev[:3]
    type_counts  = {}
    for i in incidents:
        type_counts[i["type"]] = type_counts.get(i["type"], 0) + 1

    top3_html = ""
    for i in top3:
        top3_html += f"""
        <tr>
          <td>{disaster_type_icon(i["type"])} {i["name"]}</td>
          <td>{i["location"]}</td>
          <td>{severity_bar(i["severity"])}</td>
          <td>{status_badge(i["status"])}</td>
        </tr>"""

    type_html = ""
    for t, cnt in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
        pct = int(cnt/total_inc*100)
        type_html += f"""
        <div style="margin:.5rem 0">
          <div style="display:flex;justify-content:space-between;margin-bottom:.2rem">
            <span style="font-size:.85rem">{disaster_type_icon(t)} {t}</span>
            <span style="font-family:'Share Tech Mono',monospace;font-size:.78rem;color:var(--text2)">{cnt}</span>
          </div>
          <div class="progress"><div class="progress-fill" style="width:{pct}%;background:var(--accent)"></div></div>
        </div>"""

    # greedy allocation preview
    allocated, cost, val = greedy_resource_allocation(resources, 800)
    greedy_html = "".join([f'<span class="item-chip selected">✓ {r["name"]}</span>' for r in allocated[:4]])

    body = f"""
    <div class="page-header">
      <h1>Mission Control Dashboard</h1>
      <p>Real-time overview · Quick Sort applied to incident ranking · All systems nominal</p>
    </div>

    <div class="grid-4" style="margin-bottom:1.5rem">
      <div class="stat-card">
        <div class="stat-icon">🗺</div>
        <div><div class="stat-val" style="color:var(--accent)">{total_inc}</div><div class="stat-label">Total Incidents</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">🔴</div>
        <div><div class="stat-val" style="color:var(--accent2)">{active_inc}</div><div class="stat-label">Active Disasters</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">🏥</div>
        <div><div class="stat-val" style="color:var(--accent4)">{total_cas:,}</div><div class="stat-label">Total Casualties</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">📦</div>
        <div><div class="stat-val" style="color:var(--accent3)">{len(resources)}</div><div class="stat-label">Resource Types</div></div>
      </div>
    </div>

    <div class="grid-2" style="margin-bottom:1.5rem">
      <div class="card">
        <h3>🚨 Top Priority Incidents <span class="algo-tag">QUICK SORT</span></h3>
        <table><thead><tr><th>Incident</th><th>Location</th><th>Severity</th><th>Status</th></tr></thead>
        <tbody>{top3_html}</tbody></table>
        <div style="margin-top:1rem"><a href="/incidents" class="btn btn-ghost" style="font-size:.8rem">View All Incidents →</a></div>
      </div>
      <div class="card">
        <h3>📊 Disaster Type Distribution</h3>
        {type_html}
      </div>
    </div>

    <div class="grid-3">
      <div class="card">
        <h3>⚡ Quick Actions</h3>
        <div style="display:flex;flex-direction:column;gap:.6rem;margin-top:.5rem">
          <a href="/incidents" class="btn btn-danger">🚨 Report New Incident</a>
          <a href="/routes" class="btn btn-primary">🗺 Plan Rescue Route</a>
          <a href="/resources" class="btn btn-success">📦 Allocate Resources</a>
          <a href="/algorithms" class="btn btn-warn">⬟ Run Algorithms</a>
        </div>
      </div>
      <div class="card">
        <h3>📦 Greedy Allocation Preview <span class="algo-tag">GREEDY</span></h3>
        <p style="font-size:.82rem;color:var(--text2);margin-bottom:.8rem">Highest-value resources auto-selected:</p>
        {greedy_html}
        <div style="margin-top:.8rem;font-family:'Share Tech Mono',monospace;font-size:.78rem;color:var(--accent4)">
          Budget Used: {cost} / 800 units &nbsp;|&nbsp; Total Value: {val}
        </div>
        <div style="margin-top:.6rem"><a href="/resources" class="btn btn-ghost" style="font-size:.8rem">Full Allocation →</a></div>
      </div>
      <div class="card">
        <h3>🌐 Zone Network Status</h3>
        <p style="font-size:.82rem;color:var(--text2);margin-bottom:.8rem">{len(zones)} zones · {sum(len(v) for v in zone_graph.values())//2} connections</p>
        {"".join([f'<div style="display:flex;justify-content:space-between;padding:.3rem 0;border-bottom:1px solid rgba(30,58,95,0.3);font-size:.84rem"><span>📍 {z}</span><span style="font-family:\'Share Tech Mono\',monospace;font-size:.75rem;color:var(--text2)">{len(zone_graph.get(z,{}))} links</span></div>' for z in zones])}
      </div>
    </div>
    """
    return html_page("Dashboard", body, "dashboard")


@app.route("/incidents", methods=["GET","POST"])
def incidents_page():
    global incidents
    msg = ""
    if request.method == "POST":
        action = request.form.get("action","")
        if action == "add":
            new_id = max(i["id"] for i in incidents) + 1
            incidents.append({
                "id": new_id,
                "name": request.form.get("name","Unknown"),
                "type": request.form.get("type","Other"),
                "location": request.form.get("location","Unknown"),
                "severity": int(request.form.get("severity",5)),
                "casualties": int(request.form.get("casualties",0)),
                "status": request.form.get("status","Active"),
            })
            msg = f'<div class="flash flash-success">✓ Incident #{new_id} added successfully.</div>'
        elif action == "delete":
            del_id = int(request.form.get("del_id",0))
            incidents = [i for i in incidents if i["id"] != del_id]
            msg = f'<div class="flash flash-success">✓ Incident #{del_id} removed.</div>'

    sort_by   = request.args.get("sort","severity")
    sort_dir  = request.args.get("dir","desc")
    search_id = request.args.get("search_id","").strip()

    key_map = {"severity": lambda x:x["severity"], "id":lambda x:x["id"],
               "casualties":lambda x:x["casualties"], "name":lambda x:x["name"]}
    key_fn = key_map.get(sort_by, key_map["severity"])
    sorted_inc = quick_sort(incidents, key=key_fn, reverse=(sort_dir=="desc"))

    # binary search result
    bs_result_html = ""
    if search_id:
        try:
            target = int(search_id)
            found, steps = binary_search(incidents, target, key=lambda x:x["id"])
            if found:
                bs_result_html = f"""
                <div class="result-box info">
BINARY SEARCH — ID: {target}
Steps taken: {len(steps)}
{''.join([f'Step {k+1}: mid={s["mid"]} val={s["value"]} range=[{s["low"]},{s["high"]}]' + chr(10) for k,s in enumerate(steps)])}
✓ FOUND: {found["name"]} | {found["location"]} | Severity: {found["severity"]}
                </div>"""
            else:
                bs_result_html = f'<div class="result-box error">✗ Incident ID {target} not found. Steps: {len(steps)}</div>'
        except:
            bs_result_html = '<div class="result-box error">✗ Enter a valid numeric ID.</div>'

    rows = ""
    for i in sorted_inc:
        rows += f"""<tr>
          <td><span style="font-family:'Share Tech Mono',monospace;color:var(--text2)">#{i["id"]}</span></td>
          <td>{disaster_type_icon(i["type"])} <strong>{i["name"]}</strong></td>
          <td><span class="badge badge-blue">{i["type"]}</span></td>
          <td>{i["location"]}</td>
          <td>{severity_bar(i["severity"])}</td>
          <td><span style="font-family:'Share Tech Mono',monospace;color:var(--accent2)">{i["casualties"]:,}</span></td>
          <td>{status_badge(i["status"])}</td>
          <td>
            <form method="POST" style="display:inline">
              <input type="hidden" name="action" value="delete">
              <input type="hidden" name="del_id" value="{i["id"]}">
              <button type="submit" class="btn btn-danger" style="padding:.25rem .6rem;font-size:.72rem"
                onclick="return confirm('Delete this incident?')">✕</button>
            </form>
          </td>
        </tr>"""

    sort_links = ""
    for col, label in [("severity","Severity"),("id","ID"),("casualties","Casualties"),("name","Name")]:
        active = "color:var(--accent)" if sort_by==col else ""
        nd = "asc" if (sort_by==col and sort_dir=="desc") else "desc"
        sort_links += f'<a href="/incidents?sort={col}&dir={nd}" style="text-decoration:none;margin-right:1rem;font-size:.82rem;{active}">{label} {"↑" if sort_dir=="asc" and sort_by==col else "↓"}</a>'

    dis_types = ["Flood","Cyclone","Earthquake","Landslide","Fire","Heatwave","Tsunami","Drought","Other"]
    type_opts = "".join([f'<option value="{t}">{t}</option>' for t in dis_types])

    body = f"""
    <div class="page-header">
      <h1>⚠ Disaster Incidents</h1>
      <p>Sorted using <strong>Quick Sort</strong> · Searched using <strong>Binary Search</strong></p>
    </div>
    {msg}
    <div class="grid-2" style="margin-bottom:1.5rem">
      <div class="card">
        <h3>🔍 Binary Search by Incident ID <span class="algo-tag">BINARY SEARCH</span></h3>
        <form method="GET" action="/incidents">
          <div class="form-row">
            <div style="flex:1">
              <label>Incident ID</label>
              <input type="number" name="search_id" value="{search_id}" placeholder="Enter ID e.g. 3">
            </div>
            <div style="align-self:flex-end">
              <button type="submit" class="btn btn-primary">Search</button>
            </div>
          </div>
          <input type="hidden" name="sort" value="{sort_by}">
          <input type="hidden" name="dir" value="{sort_dir}">
        </form>
        {bs_result_html}
      </div>
      <div class="card">
        <h3>➕ Report New Incident</h3>
        <form method="POST">
          <input type="hidden" name="action" value="add">
          <div class="form-row">
            <div style="flex:2"><label>Incident Name</label><input name="name" placeholder="e.g. Chennai Floods" required></div>
            <div style="flex:1">
              <label>Type</label>
              <select name="type">{type_opts}</select>
            </div>
          </div>
          <div class="form-row">
            <div style="flex:1"><label>Location</label><input name="location" placeholder="State/City" required></div>
            <div style="flex:1"><label>Severity (1–10)</label><input type="number" name="severity" min="1" max="10" value="5"></div>
            <div style="flex:1"><label>Casualties</label><input type="number" name="casualties" value="0"></div>
          </div>
          <div class="form-row">
            <div style="flex:1">
              <label>Status</label>
              <select name="status">
                <option>Active</option><option>Contained</option><option>Resolved</option>
              </select>
            </div>
            <div style="align-self:flex-end;flex:2">
              <button type="submit" class="btn btn-danger" style="width:100%">🚨 Submit Incident</button>
            </div>
          </div>
        </form>
      </div>
    </div>

    <div class="card">
      <h3>📋 All Incidents <span class="algo-tag">QUICK SORT</span></h3>
      <div style="margin-bottom:1rem;display:flex;align-items:center;gap:.5rem;flex-wrap:wrap">
        <span style="font-size:.78rem;color:var(--text2);text-transform:uppercase;letter-spacing:1px">Sort by:</span>
        {sort_links}
        <span style="margin-left:auto;font-size:.78rem;color:var(--text2)">{len(incidents)} incidents</span>
      </div>
      <table>
        <thead><tr><th>ID</th><th>Name</th><th>Type</th><th>Location</th><th>Severity</th><th>Casualties</th><th>Status</th><th>Action</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
    """
    return html_page("Incidents", body, "incidents")


@app.route("/routes", methods=["GET","POST"])
def routes_page():
    result_html = ""
    fw_html = ""
    src = request.form.get("src", "Delhi")
    dst = request.form.get("dst", "Chennai")
    show_dijkstra = False
    show_fw = request.form.get("show_fw","0") == "1"

    if request.method == "POST" and request.form.get("action") == "dijkstra":
        show_dijkstra = True
        dist, path, steps, all_dists = dijkstra(zone_graph, src, dst)
        path_html = " → ".join([f'<span class="path-node">📍 {p}</span>' for p in path])
        steps_html = "".join([f'<li><span class="step-num">{k+1}</span> Visit <strong style="color:var(--accent)">{s["node"]}</strong> — cumulative dist: <span style="color:var(--accent4)">{s["dist"]} km</span></li>' for k, s in enumerate(steps)])
        other_dists = "".join([f'<div style="display:flex;justify-content:space-between;padding:.25rem 0;border-bottom:1px solid rgba(30,58,95,0.3);font-size:.82rem"><span>📍 {n}</span><span style="font-family:\'Share Tech Mono\',monospace;color:var(--accent4)">{d:.0f} km</span></div>' for n,d in sorted(all_dists.items(), key=lambda x:x[1]) if d < float("inf")])
        result_html = f"""
        <div class="card" style="margin-top:1.5rem">
          <h3>📍 Dijkstra Result: {src} → {dst} <span class="algo-tag">DIJKSTRA</span></h3>
          <div style="margin:1rem 0">{path_html}</div>
          <div class="result-box info">Shortest Distance: {dist} km &nbsp;|&nbsp; Hops: {len(path)-1} &nbsp;|&nbsp; Nodes Visited: {len(steps)}</div>
          <div class="grid-2" style="margin-top:1.2rem">
            <div>
              <p style="font-size:.8rem;color:var(--text2);text-transform:uppercase;letter-spacing:1px;margin-bottom:.5rem">Algorithm Steps:</p>
              <ul class="step-list">{steps_html}</ul>
            </div>
            <div>
              <p style="font-size:.8rem;color:var(--text2);text-transform:uppercase;letter-spacing:1px;margin-bottom:.5rem">All Distances from {src}:</p>
              {other_dists}
            </div>
          </div>
        </div>"""

    if show_fw or (request.method == "POST" and request.form.get("action") == "floyd"):
        fw_dist, fw_nodes, fw_idx = floyd_warshall(zone_graph)
        header = "<th></th>" + "".join([f'<th style="font-size:.7rem;color:var(--accent)">{n[:3]}</th>' for n in fw_nodes])
        rows_fw = ""
        for i, u in enumerate(fw_nodes):
            row = f'<tr><td style="font-family:\'Share Tech Mono\',monospace;font-size:.72rem;color:var(--accent2);white-space:nowrap">{u[:8]}</td>'
            for j, v in enumerate(fw_nodes):
                val = fw_dist[i][j]
                if i == j:
                    row += f'<td class="matrix-diag">0</td>'
                elif val == float("inf"):
                    row += f'<td class="matrix-inf">∞</td>'
                else:
                    row += f'<td class="matrix-val">{int(val)}</td>'
            row += "</tr>"
            rows_fw += row
        fw_html = f"""
        <div class="card" style="margin-top:1.5rem">
          <h3>🌐 Floyd-Warshall — All-Pairs Distance Matrix <span class="algo-tag">FLOYD-WARSHALL</span></h3>
          <p style="font-size:.82rem;color:var(--text2);margin-bottom:1rem">Distances (km) between all zone pairs. Computed in O(V³). Values in cells represent shortest paths.</p>
          <div class="matrix-wrap">
            <table class="matrix-table">
              <thead><tr>{header}</tr></thead>
              <tbody>{rows_fw}</tbody>
            </table>
          </div>
          <div class="result-box info" style="margin-top:1rem">
Matrix Size: {len(fw_nodes)}×{len(fw_nodes)} &nbsp;|&nbsp; Algorithm: Floyd-Warshall O(V³) &nbsp;|&nbsp; All-pairs shortest paths computed
          </div>
        </div>"""

    zone_opts = "".join([f'<option value="{z}" {"selected" if z==src else ""}>{z}</option>' for z in zones])
    zone_opts2 = "".join([f'<option value="{z}" {"selected" if z==dst else ""}>{z}</option>' for z in zones])

    # graph visualization text
    graph_viz = ""
    for node, neighbors in zone_graph.items():
        links = " · ".join([f'<span style="color:var(--accent4)">{n}</span> <span style="font-size:.72rem;color:var(--text2)">({d}km)</span>' for n,d in neighbors.items()])
        graph_viz += f'<div style="padding:.4rem 0;border-bottom:1px solid rgba(30,58,95,0.3);font-size:.83rem"><span style="color:var(--accent);font-family:\'Share Tech Mono\',monospace;min-width:120px;display:inline-block">{node}</span> → {links}</div>'

    body = f"""
    <div class="page-header">
      <h1>◈ Route Planner</h1>
      <p>Rescue route optimization using <strong>Dijkstra's Algorithm</strong> &amp; <strong>Floyd-Warshall</strong></p>
    </div>
    <div class="grid-2">
      <div class="card">
        <h3>🗺 Dijkstra Shortest Path <span class="algo-tag">DIJKSTRA</span></h3>
        <p style="font-size:.82rem;color:var(--text2);margin-bottom:1rem">Find the fastest rescue route between two zones. O(V²) greedy approach.</p>
        <form method="POST">
          <input type="hidden" name="action" value="dijkstra">
          <div class="form-row">
            <div style="flex:1"><label>Source Zone</label><select name="src">{zone_opts}</select></div>
            <div style="flex:1"><label>Destination Zone</label><select name="dst">{zone_opts2}</select></div>
          </div>
          <button type="submit" class="btn btn-primary" style="width:100%">🚀 Find Shortest Path</button>
        </form>
      </div>
      <div class="card">
        <h3>🌐 Floyd-Warshall Matrix <span class="algo-tag">FLOYD-WARSHALL</span></h3>
        <p style="font-size:.82rem;color:var(--text2);margin-bottom:1rem">Compute all-pairs shortest paths between every zone pair simultaneously.</p>
        <form method="POST">
          <input type="hidden" name="action" value="floyd">
          <input type="hidden" name="show_fw" value="1">
          <button type="submit" class="btn btn-warn" style="width:100%">⬟ Compute Full Matrix</button>
        </form>
        <div style="margin-top:1rem;font-family:'Share Tech Mono',monospace;font-size:.78rem;color:var(--text2)">
          Complexity: O(V³) &nbsp;|&nbsp; Nodes: {len(zones)} &nbsp;|&nbsp; Edges: {sum(len(v) for v in zone_graph.values())//2}
        </div>
      </div>
    </div>
    <div class="card" style="margin-top:1.5rem">
      <h3>🕸 Zone Connection Graph</h3>
      {graph_viz}
    </div>
    {result_html}
    {fw_html}
    """
    return html_page("Route Planner", body, "routes")


@app.route("/resources", methods=["GET","POST"])
def resources_page():
    capacity = int(request.args.get("capacity", 150))
    result_html = ""
    action = request.form.get("action","")

    if action == "greedy":
        budget = int(request.form.get("budget", 1000))
        allocated, cost, val = greedy_resource_allocation(resources, budget)
        items_html = "".join([f'<div style="display:flex;justify-content:space-between;align-items:center;padding:.5rem 0;border-bottom:1px solid rgba(30,58,95,0.3)"><span>📦 {r["name"]}</span><span style="font-family:\'Share Tech Mono\',monospace;font-size:.78rem"><span style="color:var(--accent4)">wt:{r["weight"]}</span> <span style="color:var(--accent3)">val:{r["value"]}</span> <span style="color:var(--accent2)">cost:{r["cost"]}</span></span></div>' for r in allocated])
        result_html = f"""
        <div class="card">
          <h3>✓ Greedy Allocation Result <span class="algo-tag">GREEDY</span></h3>
          <div class="result-box info">Budget: {budget} &nbsp;|&nbsp; Used: {cost} &nbsp;|&nbsp; Remaining: {budget-cost} &nbsp;|&nbsp; Total Value: {val} &nbsp;|&nbsp; Items: {len(allocated)}</div>
          <div style="margin-top:1rem">{items_html}</div>
          <div style="margin-top:.8rem;font-size:.8rem;color:var(--text2)">Strategy: Sort by value descending → greedily pick until budget exhausted</div>
        </div>"""

    elif action == "knapsack_dp":
        cap = int(request.form.get("capacity", 150))
        items = [{"name":r["name"],"weight":r["weight"],"value":r["value"]} for r in resources]
        best_val, selected, dp_table = knapsack_dp(items, cap)
        sel_names = {s["name"] for s in selected}
        chips = "".join([f'<span class="item-chip {"selected" if r["name"] in sel_names else ""}">{"✓ " if r["name"] in sel_names else "✗ "}{r["name"]} (w:{r["weight"]},v:{r["value"]})</span>' for r in resources])
        result_html = f"""
        <div class="card">
          <h3>✓ DP Knapsack Result <span class="algo-tag">0/1 KNAPSACK DP</span></h3>
          <div class="result-box info">Capacity: {cap} &nbsp;|&nbsp; Max Value: {best_val} &nbsp;|&nbsp; Items Selected: {len(selected)} / {len(items)} &nbsp;|&nbsp; Table Size: {len(items)+1}×{cap+1}</div>
          <div style="margin-top:1rem">{chips}</div>
          <div style="margin-top:.8rem;font-size:.8rem;color:var(--text2)">Green = selected in optimal solution &nbsp;|&nbsp; DP recurrence: dp[i][w] = max(dp[i-1][w], dp[i-1][w-wi]+vi)</div>
        </div>"""

    elif action == "bb":
        cap = int(request.form.get("capacity", 150))
        items = [{"name":r["name"],"weight":r["weight"],"value":r["value"]} for r in resources]
        best_val, selected, calls = branch_and_bound_knapsack(items, cap)
        sel_names = {s["name"] for s in selected}
        chips = "".join([f'<span class="item-chip {"selected" if r["name"] in sel_names else ""}">{"✓ " if r["name"] in sel_names else "✗ "}{r["name"]}</span>' for r in resources])
        result_html = f"""
        <div class="card">
          <h3>✓ Branch &amp; Bound Result <span class="algo-tag">BRANCH & BOUND</span></h3>
          <div class="result-box warn">Capacity: {cap} &nbsp;|&nbsp; Optimal Value: {best_val} &nbsp;|&nbsp; Items: {len(selected)} &nbsp;|&nbsp; B&B Calls: {calls} (pruned many)</div>
          <div style="margin-top:1rem">{chips}</div>
          <div style="margin-top:.8rem;font-size:.8rem;color:var(--text2)">B&B uses upper-bound function to prune suboptimal branches · Sorts by value/weight ratio first</div>
        </div>"""

    rows = ""
    for r in resources:
        rows += f"""<tr>
          <td><span style="font-family:'Share Tech Mono',monospace;color:var(--text2)">#{r["id"]}</span></td>
          <td>📦 <strong>{r["name"]}</strong></td>
          <td><span style="font-family:'Share Tech Mono',monospace">{r["weight"]} kg</span></td>
          <td><span style="font-family:'Share Tech Mono',monospace;color:var(--accent4)">{r["value"]}</span></td>
          <td><span style="font-family:'Share Tech Mono',monospace;color:var(--accent3)">{r["quantity"]} {r["unit"]}</span></td>
          <td><div class="progress"><div class="progress-fill" style="width:{r["value"]}%;background:var(--accent)"></div></div></td>
        </tr>"""

    body = f"""
    <div class="page-header">
      <h1>◻ Resource Management</h1>
      <p>Greedy Allocation · 0/1 Knapsack DP · Branch &amp; Bound</p>
    </div>
    <div class="card" style="margin-bottom:1.5rem">
      <h3>📋 Available Resources</h3>
      <table>
        <thead><tr><th>ID</th><th>Resource</th><th>Weight</th><th>Value</th><th>Quantity</th><th>Priority</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
    <div class="grid-3" style="margin-bottom:1.5rem">
      <div class="card">
        <h3>⚡ Greedy Allocation <span class="algo-tag">GREEDY</span></h3>
        <p style="font-size:.82rem;color:var(--text2);margin-bottom:1rem">Select items greedily by highest value until budget exhausted.</p>
        <form method="POST">
          <input type="hidden" name="action" value="greedy">
          <label>Budget (cost units)</label>
          <input type="number" name="budget" value="1000" min="100" max="5000" style="margin-bottom:.8rem">
          <button type="submit" class="btn btn-warn" style="width:100%">Run Greedy</button>
        </form>
      </div>
      <div class="card">
        <h3>🎒 DP Knapsack <span class="algo-tag">0/1 DP</span></h3>
        <p style="font-size:.82rem;color:var(--text2);margin-bottom:1rem">Maximize total value within weight capacity. Guaranteed optimal.</p>
        <form method="POST">
          <input type="hidden" name="action" value="knapsack_dp">
          <label>Cargo Capacity (kg)</label>
          <input type="number" name="capacity" value="{capacity}" min="20" max="500" style="margin-bottom:.8rem">
          <button type="submit" class="btn btn-primary" style="width:100%">Run DP Knapsack</button>
        </form>
      </div>
      <div class="card">
        <h3>🌿 Branch &amp; Bound <span class="algo-tag">B&B</span></h3>
        <p style="font-size:.82rem;color:var(--text2);margin-bottom:1rem">Optimal knapsack with pruning via upper bound function.</p>
        <form method="POST">
          <input type="hidden" name="action" value="bb">
          <label>Cargo Capacity (kg)</label>
          <input type="number" name="capacity" value="{capacity}" min="20" max="500" style="margin-bottom:.8rem">
          <button type="submit" class="btn btn-success" style="width:100%">Run B&amp;B</button>
        </form>
      </div>
    </div>
    {result_html}
    """
    return html_page("Resources", body, "resources")


@app.route("/algorithms", methods=["GET","POST"])
def algorithms_page():
    sos_html = ""
    gc_html = ""
    tsp_html = ""
    action = request.form.get("action","")

    if action == "sos":
        raw = request.form.get("weights","10,20,30,40,50")
        target = int(request.form.get("target", 60))
        try:
            wts = [int(x.strip()) for x in raw.split(",") if x.strip()]
            results, steps = sum_of_subsets(wts, target)
            if results:
                res_html = "".join([f'<div style="margin:.3rem 0"><span class="badge badge-green">✓ Solution</span> ' + " + ".join([f'<span class="item-chip selected">{w}</span>' for w in r]) + f' = {sum(r)}</div>' for r in results])
            else:
                res_html = '<div class="badge badge-red">✗ No subset found</div>'
            steps_preview = "".join([f'<li><span class="step-num">{k+1}</span> Subset: [{", ".join(map(str,s["subset"]))}] → Sum: <span style="color:var(--accent4)">{s["sum"]}</span> {"✓" if s["sum"]==target else ""}</li>' for k,s in enumerate(steps[:10])])
            sos_html = f"""
            <div class="card" style="margin-top:1rem">
              <h3>Sum of Subsets Result <span class="algo-tag">BACKTRACKING</span></h3>
              <div class="result-box info">Input: [{raw}] &nbsp;|&nbsp; Target: {target} &nbsp;|&nbsp; Solutions Found: {len(results)} &nbsp;|&nbsp; Steps (sample): {len(steps)}</div>
              <div style="margin-top:1rem">{res_html}</div>
              <div style="margin-top:1rem">
                <p style="font-size:.78rem;color:var(--text2);text-transform:uppercase;letter-spacing:1px;margin-bottom:.5rem">Backtracking Steps (first 10):</p>
                <ul class="step-list">{steps_preview}</ul>
              </div>
            </div>"""
        except Exception as e:
            sos_html = f'<div class="result-box error">Error: {e}</div>'

    elif action == "gc":
        coloring, num_colors = graph_coloring(zone_graph)
        team_colors = ["#0066cc","#cc3300","#00aa44","#cc7700","#6600cc","#008899"]
        team_set = sorted(set(coloring.values()))
        team_color_map = {t: team_colors[i % len(team_colors)] for i, t in enumerate(team_set)}
        nodes_html = "".join([f'<div class="color-node" style="background:{team_color_map.get(team,"#333")};color:#fff"><span style="font-size:.7rem">{zone}</span><span style="font-size:.65rem;opacity:.8">{team}</span></div>' for zone, team in coloring.items()])
        conflict_check = all(coloring.get(u) != coloring.get(v) for u in zone_graph for v in zone_graph[u])
        gc_html = f"""
        <div class="card" style="margin-top:1rem">
          <h3>Graph Coloring Result <span class="algo-tag">GRAPH COLORING</span></h3>
          <div class="result-box {"info" if conflict_check else "error"}">
Colors used: {num_colors} &nbsp;|&nbsp; Zones: {len(coloring)} &nbsp;|&nbsp; Conflicts: {"NONE ✓" if conflict_check else "DETECTED ✗"}
Strategy: Assign minimum teams so no adjacent zones share a team (prevents coordination conflicts)
          </div>
          <div style="margin-top:1rem;display:flex;flex-wrap:wrap">{nodes_html}</div>
          <div style="margin-top:1rem">
            {"".join([f'<div style="padding:.3rem 0;border-bottom:1px solid rgba(30,58,95,0.3);font-size:.82rem"><span style="color:var(--accent);min-width:120px;display:inline-block">{z}</span> → <span style="color:{team_color_map.get(coloring.get(z,""),"#fff")}">{coloring.get(z,"?")}</span></div>' for z in zones])}
          </div>
        </div>"""

    elif action == "tsp":
        start_zone = request.form.get("tsp_start", "Delhi")
        route, total, steps_tsp = tsp_nearest_neighbor(zone_graph, start_zone)
        route_html = " → ".join([f'<span class="path-node">📍 {r}</span>' for r in route])
        steps_html = "".join([f'<li><span class="step-num">{k+1}</span> <span style="color:var(--accent)">{s["from"]}</span> → <span style="color:var(--accent3)">{s["to"]}</span> <span style="color:var(--accent4);margin-left:.5rem">{s["dist"]:.0f} km</span></li>' for k, s in enumerate(steps_tsp)])
        tsp_html = f"""
        <div class="card" style="margin-top:1rem">
          <h3>TSP Result (Nearest Neighbour) <span class="algo-tag">TSP</span></h3>
          <div class="result-box warn">Start: {start_zone} &nbsp;|&nbsp; Total Tour Distance: {total:.0f} km &nbsp;|&nbsp; Zones Visited: {len(route)-1} &nbsp;|&nbsp; Heuristic: Nearest Neighbor</div>
          <div style="margin-top:1rem;margin-bottom:1rem">{route_html}</div>
          <ul class="step-list">{steps_html}</ul>
          <div style="margin-top:.8rem;font-size:.8rem;color:var(--text2)">TSP finds a near-optimal tour visiting every disaster zone exactly once. NP-Hard; solved here with O(n²) nearest neighbor heuristic.</div>
        </div>"""

    zone_opts_tsp = "".join([f'<option value="{z}">{z}</option>' for z in zones])

    body = f"""
    <div class="page-header">
      <h1>⬟ Advanced Algorithms Lab</h1>
      <p>Backtracking · Graph Coloring · Travelling Salesman Problem</p>
    </div>
    <div class="grid-3">
      <div class="card">
        <h3>🔢 Sum of Subsets <span class="algo-tag">BACKTRACKING</span></h3>
        <p style="font-size:.82rem;color:var(--text2);margin-bottom:1rem">Find all subsets of resource weights that exactly meet a target demand. Uses recursive backtracking with pruning.</p>
        <form method="POST">
          <input type="hidden" name="action" value="sos">
          <label>Resource Weights (comma-separated)</label>
          <input name="weights" value="10,20,30,40,50,60" style="margin-bottom:.6rem">
          <label>Target Sum</label>
          <input type="number" name="target" value="60" style="margin-bottom:.8rem">
          <button type="submit" class="btn btn-primary" style="width:100%">▶ Run Backtracking</button>
        </form>
        <div class="result-box info" style="margin-top:.8rem;font-size:.75rem">
O(2ⁿ) worst case · Prunes when sum &gt; target
Finds ALL valid subsets · Essential for resource matching
        </div>
        {sos_html}
      </div>

      <div class="card">
        <h3>🎨 Graph Coloring <span class="algo-tag">BACKTRACKING</span></h3>
        <p style="font-size:.82rem;color:var(--text2);margin-bottom:1rem">Assign rescue teams to zones so no two adjacent zones (with shared borders/roads) have the same team — prevents coordination conflicts.</p>
        <form method="POST">
          <input type="hidden" name="action" value="gc">
          <p style="font-size:.8rem;color:var(--text2);margin-bottom:.8rem">Graph: {len(zones)} zones · {sum(len(v) for v in zone_graph.values())//2} connections</p>
          <button type="submit" class="btn btn-warn" style="width:100%">🎨 Color Zone Graph</button>
        </form>
        <div class="result-box warn" style="margin-top:.8rem;font-size:.75rem">
O(mⁿ) backtracking · m=colors, n=nodes
Finds chromatic-number coloring via constraint checking
        </div>
        {gc_html}
      </div>

      <div class="card">
        <h3>🗺 Travelling Salesman <span class="algo-tag">TSP</span></h3>
        <p style="font-size:.82rem;color:var(--text2);margin-bottom:1rem">Find near-optimal patrol/supply route visiting ALL disaster zones exactly once and returning to base. NP-Hard — solved with nearest neighbor heuristic.</p>
        <form method="POST">
          <input type="hidden" name="action" value="tsp">
          <label>Starting Zone (HQ)</label>
          <select name="tsp_start" style="margin-bottom:.8rem">{zone_opts_tsp}</select>
          <button type="submit" class="btn btn-danger" style="width:100%">🚁 Compute TSP Tour</button>
        </form>
        <div class="result-box error" style="margin-top:.8rem;font-size:.75rem">
NP-Hard (exact: O(n!)) · Heuristic: O(n²)
Nearest Neighbor: always pick closest unvisited zone
        </div>
        {tsp_html}
      </div>
    </div>
    """
    return html_page("Algorithms", body, "algorithms")


@app.route("/reports")
def reports_page():
    sorted_sev = quick_sort(incidents, key=lambda x: x["severity"], reverse=True)
    sorted_cas = quick_sort(incidents, key=lambda x: x["casualties"], reverse=True)
    _, path_d, _, _ = dijkstra(zone_graph, "Delhi", "Chennai")
    fw_dist, fw_nodes, fw_idx = floyd_warshall(zone_graph)
    greedy_alloc, g_cost, g_val = greedy_resource_allocation(resources, 1000)
    items = [{"name":r["name"],"weight":r["weight"],"value":r["value"]} for r in resources]
    dp_val, dp_sel, _ = knapsack_dp(items, 150)
    bb_val, bb_sel, bb_calls = branch_and_bound_knapsack(items, 150)
    coloring, num_c = graph_coloring(zone_graph)
    tsp_route, tsp_dist, _ = tsp_nearest_neighbor(zone_graph, "Delhi")
    sos_res, _ = sum_of_subsets([10,20,30,40,50], 60)

    algo_summary = [
        ("Quick Sort",       f"{len(incidents)} incidents sorted by severity in O(n log n)",   "badge-blue"),
        ("Binary Search",    f"O(log n) search on sorted incident list · {len(incidents)} items", "badge-blue"),
        ("Dijkstra",         f"Delhi→Chennai: {' → '.join(path_d)} · Shortest path computed",  "badge-green"),
        ("Floyd-Warshall",   f"{len(fw_nodes)}×{len(fw_nodes)} distance matrix · O(V³) computed","badge-green"),
        ("Greedy Allocation",f"{len(greedy_alloc)} items selected · Value={g_val} · Cost={g_cost}","badge-yellow"),
        ("DP Knapsack",      f"Optimal value={dp_val} · {len(dp_sel)}/{len(items)} items in capacity=150","badge-yellow"),
        ("Branch & Bound",   f"Optimal value={bb_val} · {len(bb_sel)} items · {bb_calls} B&B calls","badge-yellow"),
        ("Sum of Subsets",   f"{len(sos_res)} subsets found summing to 60 from [10,20,30,40,50]","badge-red"),
        ("Graph Coloring",   f"{num_c} teams for {len(zones)} zones · Zero conflicts · Backtracking","badge-red"),
        ("TSP",              f"Tour: {tsp_dist:.0f} km · {len(tsp_route)-1} zones · Nearest Neighbor","badge-red"),
    ]

    algo_rows = "".join([f'<tr><td><strong style="font-family:\'Rajdhani\',sans-serif;color:#fff">{a}</strong></td><td><span class="badge {b}">{b.replace("badge-","").upper()}</span></td><td style="font-size:.83rem">{desc}</td></tr>' for a, desc, b in algo_summary])

    sev_rows = "".join([f'<tr><td>{disaster_type_icon(i["type"])} {i["name"]}</td><td>{severity_bar(i["severity"])}</td><td>{i["casualties"]:,}</td><td>{status_badge(i["status"])}</td></tr>' for i in sorted_sev])

    # complexity table
    complexity = [
        ("Quick Sort",       "O(n log n)", "O(n²)",    "O(log n)", "Incident ranking"),
        ("Binary Search",    "O(log n)",   "O(log n)", "O(1)",     "Incident lookup"),
        ("Dijkstra",         "O(V²)",      "O(V²)",    "O(V)",     "Rescue routing"),
        ("Floyd-Warshall",   "O(V³)",      "O(V³)",    "O(V²)",    "All-pairs paths"),
        ("Greedy",           "O(n log n)", "O(n log n)","O(n)",    "Resource dispatch"),
        ("DP Knapsack",      "O(nW)",      "O(nW)",    "O(nW)",    "Cargo optimization"),
        ("Branch & Bound",   "O(2ⁿ) worst","O(2ⁿ)",   "O(nW)",    "Exact knapsack"),
        ("Sum of Subsets",   "O(2ⁿ)",      "O(2ⁿ)",   "O(n)",     "Resource matching"),
        ("Graph Coloring",   "O(mⁿ)",      "O(mⁿ)",   "O(n)",     "Team assignment"),
        ("TSP (NN)",         "O(n²)",      "O(n²)",   "O(n)",     "Zone patrol route"),
    ]
    comp_rows = "".join([f'<tr><td><strong style="color:var(--accent);font-family:\'Share Tech Mono\',monospace;font-size:.78rem">{a}</strong></td><td style="color:var(--accent3);font-family:\'Share Tech Mono\',monospace;font-size:.78rem">{b}</td><td style="color:var(--accent4);font-family:\'Share Tech Mono\',monospace;font-size:.78rem">{c}</td><td style="color:var(--text2);font-family:\'Share Tech Mono\',monospace;font-size:.78rem">{d}</td><td style="font-size:.8rem">{e}</td></tr>' for a,b,c,d,e in complexity])

    body = f"""
    <div class="page-header">
      <h1>◈ System Reports</h1>
      <p>Complete algorithm execution summary & complexity analysis</p>
    </div>
    <div class="card" style="margin-bottom:1.5rem">
      <h3>⬟ Algorithm Execution Summary</h3>
      <table><thead><tr><th>Algorithm</th><th>Category</th><th>Result</th></tr></thead>
      <tbody>{algo_rows}</tbody></table>
    </div>
    <div class="grid-2" style="margin-bottom:1.5rem">
      <div class="card">
        <h3>🚨 Incidents by Severity <span class="algo-tag">QUICK SORT</span></h3>
        <table><thead><tr><th>Incident</th><th>Severity</th><th>Casualties</th><th>Status</th></tr></thead>
        <tbody>{sev_rows}</tbody></table>
      </div>
      <div class="card">
        <h3>📊 Complexity Analysis</h3>
        <table><thead><tr><th>Algorithm</th><th>Best</th><th>Worst</th><th>Space</th><th>Use Case</th></tr></thead>
        <tbody>{comp_rows}</tbody></table>
      </div>
    </div>
    <div class="grid-3">
      <div class="card">
        <h3>🎒 Knapsack Comparison</h3>
        <div style="margin:.5rem 0;padding:.6rem;background:rgba(0,212,255,0.05);border-radius:4px">
          <div style="font-size:.78rem;color:var(--text2);text-transform:uppercase;letter-spacing:1px">DP Knapsack (Optimal)</div>
          <div style="font-family:'Share Tech Mono',monospace;font-size:1.3rem;color:var(--accent3)">{dp_val}</div>
          <div style="font-size:.78rem;color:var(--text2)">{len(dp_sel)} items · O(nW)</div>
        </div>
        <div style="margin:.5rem 0;padding:.6rem;background:rgba(255,165,2,0.05);border-radius:4px">
          <div style="font-size:.78rem;color:var(--text2);text-transform:uppercase;letter-spacing:1px">Branch & Bound</div>
          <div style="font-family:'Share Tech Mono',monospace;font-size:1.3rem;color:var(--accent4)">{bb_val}</div>
          <div style="font-size:.78rem;color:var(--text2)">{len(bb_sel)} items · {bb_calls} calls</div>
        </div>
        <div style="margin:.5rem 0;padding:.6rem;background:rgba(255,71,87,0.05);border-radius:4px">
          <div style="font-size:.78rem;color:var(--text2);text-transform:uppercase;letter-spacing:1px">Greedy</div>
          <div style="font-family:'Share Tech Mono',monospace;font-size:1.3rem;color:var(--accent2)">{g_val}</div>
          <div style="font-size:.78rem;color:var(--text2)">{len(greedy_alloc)} items · Budget approach</div>
        </div>
      </div>
      <div class="card">
        <h3>🗺 Route Stats</h3>
        <div style="font-size:.82rem;color:var(--text2);margin-bottom:.6rem">Dijkstra: Delhi → Chennai</div>
        <div style="display:flex;flex-wrap:wrap;margin-bottom:.8rem">
          {"".join([f'<span class="path-node" style="font-size:.7rem">{p}</span>' for p in path_d])}
        </div>
        <div style="font-family:'Share Tech Mono',monospace;font-size:.82rem;color:var(--accent4);margin-bottom:1rem">{len(path_d)-1} hops</div>
        <div style="font-size:.82rem;color:var(--text2);margin-bottom:.6rem">TSP Tour from Delhi:</div>
        <div style="font-family:'Share Tech Mono',monospace;font-size:.88rem;color:var(--accent3)">{tsp_dist:.0f} km total</div>
        <div style="font-size:.78rem;color:var(--text2);margin-top:.3rem">{len(tsp_route)-1} zones covered</div>
      </div>
      <div class="card">
        <h3>👥 Team Assignment</h3>
        <div style="font-size:.82rem;color:var(--text2);margin-bottom:.8rem">Graph Coloring Result:</div>
        {"".join([f'<div style="display:flex;justify-content:space-between;padding:.3rem 0;border-bottom:1px solid rgba(30,58,95,0.3);font-size:.82rem"><span style="color:var(--text)">{z}</span><span class="badge badge-blue">{coloring.get(z,"?")}</span></div>' for z in zones])}
        <div style="margin-top:.8rem;font-family:\'Share Tech Mono\',monospace;font-size:.78rem;color:var(--accent3)">{num_c} teams · 0 conflicts</div>
      </div>
    </div>
    """
    return html_page("Reports", body, "reports")


if __name__ == "__main__":
    print("=" * 55)
    print("  AEGIS DISASTER COMMAND — Pure Python Web App")
    print("  Algorithms: QuickSort, BinarySearch, Dijkstra,")
    print("  Floyd-Warshall, Greedy, DP-Knapsack, B&B,")
    print("  Backtracking, Graph Coloring, TSP")
    print("=" * 55)
    print("  Open: http://127.0.0.1:5000")
    print("=" * 55)
    app.run(debug=True, port=5000)