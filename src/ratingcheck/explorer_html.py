"""Self-contained interactive HTML/SVG/JS view rendered inside the local Streamlit app."""

import json
from pathlib import Path

import pandas as pd

from ratingcheck import analysis, explorer

TEMPLATE_DIR = Path(__file__).parent


def build_rating_records(
    summary: pd.DataFrame,
    lolo: pd.DataFrame,
    player_table: pd.DataFrame | None = None,
) -> list[dict]:
    """Serialize all 33 hypothesis cells (with live 10-bin summaries when available)."""
    leagues = ["England", "France", "Germany", "Italy", "Spain"]
    records = []
    for pid, attr, metric in analysis.HYPOTHESES:
        for grp in analysis.GROUP_ORDER:
            row = summary[(summary["id"] == pid) & (summary["group"] == grp)].iloc[0]
            lolo_sub = lolo[(lolo["id"] == pid) & (lolo["group"] == grp)].set_index("league")
            lg_rhos = [
                round(float(lolo_sub.loc[lg, "rho"]), 3) if lg in lolo_sub.index else None
                for lg in leagues
            ]
            bins = []
            if player_table is not None:
                b = explorer.decile_bins(player_table, attr, metric, grp, n_bins=10)
                bins = [
                    [
                        round(float(r.x_mean), 4),
                        round(float(r.y_med), 4),
                        round(float(r.y_q25), 4),
                        round(float(r.y_q75), 4),
                    ]
                    for r in b.itertuples()
                ]
            records.append(
                {
                    "id": pid,
                    "g": grp,
                    "attr": attr,
                    "metric": metric,
                    "n": int(row["n"]),
                    "rho": round(float(row["rho"]), 3),
                    "lo": round(float(row["ci_low"]), 3),
                    "hi": round(float(row["ci_high"]), 3),
                    "ceil": round(float(row["ceiling"]), 3) if pd.notna(row["ceiling"]) else None,
                    "corr": (
                        round(float(row["rho_corrected"]), 3)
                        if pd.notna(row["rho_corrected"])
                        else None
                    ),
                    "p": round(float(row["p_holm"]), 4) if pd.notna(row["p_holm"]) else None,
                    "label": str(row["label"]),
                    "opp": bool(row["opposite_sign"]),
                    "launchLabel": str(row["launch_label"]),
                    "sens": {
                        "primary": round(float(row["rho"]), 3),
                        "launch": round(float(row["launch_rho"]), 3),
                        "min600": round(float(row["min_600_rho"]), 3),
                        "min1500": round(float(row["min_1500_rho"]), 3),
                        "exact": round(float(row["exact_dob_only_rho"]), 3),
                        "team": round(float(row["team_centred_rho"]), 3),
                    },
                    "lg": lg_rhos,
                    "bins": bins,
                }
            )
    return records


def build_player_records(
    player_table: pd.DataFrame,
    percentiles: pd.DataFrame | None = None,
) -> list[dict]:
    """Serialize matched players with within-group attribute and metric percentiles."""
    if percentiles is None:
        percentiles = explorer.group_percentiles(player_table)
    ordered = player_table.sort_values(["overall", "minutes"], ascending=[False, False])
    players = []
    for pid, row in ordered.iterrows():
        pct_row = percentiles.loc[pid]
        items = []
        for _, attr, metric in analysis.HYPOTHESES:
            opp_col = f"{metric}_n"
            opp = int(row[opp_col]) if opp_col in ordered.columns and pd.notna(row[opp_col]) else 0
            m_val = row[metric]
            m_pct = pct_row[metric] if pd.notna(m_val) else None
            items.append(
                [
                    round(float(pct_row[attr]), 1),
                    round(float(m_pct), 1) if m_pct is not None and pd.notna(m_pct) else None,
                    int(round(float(row[attr]))),
                    round(float(m_val), 3) if pd.notna(m_val) else None,
                    opp,
                ]
            )
        players.append(
            {
                "id": int(pid),
                "name": str(row["display_name"]),
                "full": str(row["long_name"]) if pd.notna(row.get("long_name")) else str(row["display_name"]),
                "lg": str(row["league"]),
                "g": str(row["group"]),
                "ovr": int(row["overall"]) if pd.notna(row.get("overall")) else 0,
                "min": int(row["minutes"]),
                "items": items,
            }
        )
    return players


def render_explorer_html(
    rating_records: list[dict],
    player_records: list[dict] | None = None,
) -> str:
    """Return a complete, self-contained HTML/CSS/SVG/JS interactive explorer page."""
    data_json = json.dumps(rating_records, separators=(",", ":"))
    players_json = json.dumps(player_records or [], separators=(",", ":"))

    return _HTML_TEMPLATE.replace("__DATA_JSON__", data_json).replace(
        "__PLAYERS_JSON__", players_json
    )


_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rating Check Explorer</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#ffffff;--ink:#13201a;--mute:#56665d;--line:#dbe3de;
  --pitch:#0f5132;--yes:#11804f;--some:#b9e3c9;--no:#e6ebe8;
  --opp:#9b1b3c;--panel:#f4f8f5;
}
*{box-sizing:border-box;min-width:0}
html,body{margin:0;padding:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,-apple-system,sans-serif;overflow-x:clip}
h1,h2,h3,.big{font-family:"Barlow Condensed",Inter,system-ui,sans-serif;letter-spacing:-0.01em;line-height:1.05}
.band{padding:clamp(22px,3.5vw,44px) max(4vw,16px)}
.wrap{max-width:1160px;margin:0 auto}
button{font:inherit;color:inherit;cursor:pointer}
button:focus-visible,input:focus-visible{outline:3px solid #f2c200;outline-offset:2px}
.top{background:var(--pitch);color:#f4fbf6;position:relative;overflow:hidden;border-radius:14px;margin:10px auto 0;max-width:1192px}
.top::before{content:"";position:absolute;left:50%;top:0;bottom:0;width:2px;background:rgba(255,255,255,.12)}
.top::after{content:"";position:absolute;left:calc(50% - 140px);top:calc(50% - 140px);width:280px;height:280px;border:2px solid rgba(255,255,255,.12);border-radius:50%}
.cover{position:relative;z-index:1;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(18px,3.5vw,48px);align-items:center}
@media(max-width:840px){.cover{grid-template-columns:minmax(0,1fr)}}
.top h1{font-size:clamp(34px,5vw,52px);margin:0 0 10px;text-wrap:balance}
.top p{margin:0 0 10px;color:#d4eadc;max-width:52ch}
.top .ans{font-size:17px;color:#ffffff}
.quiz{background:#fff;color:#13201a;border-radius:14px;padding:clamp(16px,2.4vw,26px);box-shadow:0 10px 0 rgba(0,0,0,.18)}
.quiz .step{font-size:14px;color:#56665d;display:flex;justify-content:space-between}
.quiz h2{font-size:clamp(24px,2.8vw,30px);margin:6px 0 12px}
.opts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.opts button{min-height:48px;border:2px solid #13201a;background:#fff;border-radius:10px;font-weight:600;padding:8px;transition:background .15s}
.opts button:hover:not([disabled]){background:#eef5f0}
.opts button.right{background:#11804f;border-color:#11804f;color:#fff}
.opts button.wrong{background:#f6dde3;border-color:#9b1b3c}
.reveal{margin-top:10px;min-height:3em;font-size:15px}
.qnav{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:8px}
.qnav button{border:0;background:#0f5132;color:#fff;border-radius:99px;padding:9px 18px;font-weight:600;min-height:42px}
.qnav button[disabled]{opacity:.35;cursor:default}
.tallies{display:grid;grid-template-columns:repeat(auto-fit,minmax(8.5em,1fr));gap:10px;margin-top:22px;position:relative;z-index:1}
.tallies div{border-top:3px solid rgba(255,255,255,.35);padding-top:6px;font-size:14px;color:#d4eadc}
.tallies b{display:block;font:700 32px/1 "Barlow Condensed",sans-serif;color:#fff}
h2.sec{font-size:clamp(28px,3.8vw,40px);margin:0 0 6px}
.lead{color:var(--mute);margin:0 0 16px;max-width:72ch}
.pick{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px}
.pick button{border:1.5px solid var(--line);background:var(--bg);border-radius:99px;padding:7px 14px;min-height:40px;font-size:14.5px;transition:all .12s}
.pick button:hover{border-color:var(--ink)}
.pick button[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.pos button{font-weight:600}
.card{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:clamp(18px,3vw,34px);background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:clamp(18px,2.5vw,28px);margin-top:8px}
@media(max-width:840px){.card{grid-template-columns:minmax(0,1fr)}}
.verdict{display:inline-block;font:700 14.5px/1 Inter,sans-serif;padding:7px 12px;border-radius:99px;margin-bottom:10px}
.v-yes{background:var(--yes);color:#fff}.v-some{background:var(--some);color:#13201a}.v-no{background:var(--no);color:#13201a}.v-opp{background:var(--opp);color:#fff}
.v-cant{background:repeating-linear-gradient(135deg,var(--no) 0 6px,var(--bg) 6px 12px);outline:1px solid var(--line);color:#13201a}
.card h3{font-size:clamp(26px,3.2vw,36px);margin:0 0 8px;text-wrap:balance}
.card p{margin:0 0 10px}
.fig{position:relative;height:245px;margin-top:6px}.fig>svg{position:absolute;inset:0;width:100%;height:100%;touch-action:none}
svg text{font:12.5px Inter,system-ui,sans-serif;fill:var(--mute)}
.tip{position:absolute;pointer-events:none;background:var(--ink);color:#fff;font-size:13px;padding:6px 10px;border-radius:6px;white-space:nowrap;transform:translate(-50%,-122%);opacity:0;transition:opacity .12s;z-index:10;box-shadow:0 4px 12px rgba(0,0,0,.15)}
.figcap{font-size:13px;color:var(--mute);margin-top:4px}
.meter{margin:14px 0 6px}
.meter .bar{position:relative;height:16px;border-radius:8px;background:var(--no);overflow:visible}
.meter .fill{position:absolute;top:0;bottom:0;border-radius:8px;background:var(--yes);transition:width .45s ease,left .45s ease}
.meter .fill.neg{background:var(--opp)}
.meter .max{position:absolute;top:-5px;bottom:-5px;width:3px;background:var(--ink)}
.meter .zero{position:absolute;top:-3px;bottom:-3px;width:1px;background:var(--mute)}
.meter .lbl{display:flex;justify-content:space-between;font-size:13px;color:var(--mute);margin-top:4px}
.checks{list-style:none;padding:0;margin:10px 0 0;display:grid;gap:8px}
.checks li{display:grid;grid-template-columns:5.2em minmax(0,1fr);gap:10px;align-items:start;font-size:14.5px}
.badge{font:600 12.5px/1 Inter,sans-serif;padding:5px 0;border-radius:6px;text-align:center}
.b-ok{background:var(--yes);color:#fff}.b-mid{background:var(--some);color:#13201a}.b-bad{background:var(--opp);color:#fff}.b-na{background:var(--no);color:#13201a}
.checks small{display:block;color:var(--mute);font-size:13px}
details{margin-top:14px;border-top:1px solid var(--line);padding-top:10px}
summary{cursor:pointer;font-weight:600;min-height:30px}
.scroll{overflow-x:auto}
table.nums{border-collapse:collapse;font-size:14px;width:100%;margin-top:8px}
table.nums td,table.nums th{padding:5px 8px;border-bottom:1px solid var(--line);text-align:left}
table.nums td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.board{width:100%;border-collapse:separate;border-spacing:4px}
.board th{font-size:14px;color:var(--mute);font-weight:600;text-align:left;padding:4px}
.board td.a{font-size:15px;padding-right:8px}
.board button{width:100%;min-height:42px;border:1px solid var(--line);border-radius:8px;font-weight:600;font-size:13.5px;padding:6px}
.board button.cur{outline:3px solid var(--ink);outline-offset:-2px}
.legend{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.legend span{font-size:13.5px;padding:5px 10px;border-radius:99px}
.take{display:grid;grid-template-columns:repeat(auto-fit,minmax(14em,1fr));gap:16px 26px}
.take div{border-top:3px solid var(--yes);padding-top:8px}
.take div.o{border-color:var(--opp)}.take div.g{border-color:var(--mute)}
.take h3{font-size:23px;margin:0 0 4px}
.take p{margin:0;font-size:14.5px}
.gloss dt{font-weight:600;margin-top:10px}.gloss dd{margin:2px 0 0;color:var(--mute);max-width:72ch}
.pcontrols{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:12px;align-items:end;margin-bottom:12px}
@media(max-width:840px){.pcontrols{grid-template-columns:minmax(0,1fr)}}
.psearch{width:100%;padding:10px 14px;border:1.5px solid var(--line);border-radius:10px;font:inherit;font-size:15px;background:#fff}
.pchips{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px}
.pchips button{border:1px solid var(--line);background:#fff;border-radius:99px;padding:6px 12px;font-size:13.5px}
.pchips button[aria-pressed=true]{background:var(--pitch);color:#fff;border-color:var(--pitch)}
.pcard{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:clamp(16px,2.4vw,26px)}
.pmeta{display:flex;flex-wrap:wrap;gap:14px 26px;margin-bottom:14px;padding-bottom:12px;border-bottom:1px solid var(--line)}
.pmeta div small{display:block;font-size:12.5px;color:var(--mute)}
.pmeta div b{font-size:18px}
.pfig{position:relative;height:360px;margin-top:6px}.pfig>svg{position:absolute;inset:0;width:100%;height:100%}
footer p{font-size:13.5px;color:var(--mute);max-width:84ch;margin:0 0 6px}
@media(prefers-reduced-motion:reduce){.meter .fill,.tip{transition:none}}
</style>
</head>
<body>
<header class="band top">
  <div class="wrap cover">
    <div>
      <h1>Do FIFA ratings match what players actually do?</h1>
      <p>FIFA 18 gives every player numbers like Heading, Short Passing or Standing Tackle. We checked 11 of them against what 1,506 players really did across the 2017/18 season in England, Spain, Italy, Germany and France.</p>
      <p class="ans"><b>Short answer:</b> often yes, especially for heading, tackling and forward dribbling. Not for crossing, and some ratings work in one position and not another.</p>
    </div>
    <div class="quiz" id="quiz" aria-live="polite"></div>
  </div>
  <div class="wrap tallies">
    <div><b>15</b>clear yes</div>
    <div><b>6</b>slight link</div>
    <div><b>6</b>no link</div>
    <div><b>6</b>too random to tell</div>
    <div><b>21 of 21</b>replicated across leagues</div>
  </div>
</header>

<section class="band">
  <div class="wrap">
    <h2 class="sec">Pick a rating and a position</h2>
    <p class="lead">Every answer compares players in the same position only, so a striker is never judged against a centre-back.</p>
    <div class="pick" id="attrs" role="group" aria-label="Rating"></div>
    <div class="pick pos" id="pos" role="group" aria-label="Position"></div>
    <div class="card" id="card"></div>
  </div>
</section>

<section class="band" style="background:var(--panel)" id="player-sec">
  <div class="wrap">
    <h2 class="sec">Look up a player: FIFA 18 vs real pitch</h2>
    <p class="lead">Search any of the 1,506 matched players to compare their FIFA 18 attribute percentile against their real 2017/18 match percentile within their position group.</p>
    <div class="pcontrols">
      <div>
        <input type="search" id="psearch" class="psearch" placeholder="Search player (e.g. Messi, Kante, Van Dijk, Kane)..." aria-label="Search player">
      </div>
      <div class="pick pos" id="ppos" style="margin:0"></div>
    </div>
    <div class="pick" id="plg" style="margin-bottom:8px"></div>
    <div class="pchips" id="pchips"></div>
    <div class="pcard" id="pcard"></div>
  </div>
</section>

<section class="band">
  <div class="wrap">
    <h2 class="sec">What we learned</h2>
    <div class="take">
      <div><h3>Heading is the clearest</h3><p>In every position, players with a higher Heading rating win more headers. It holds in all five leagues and under every check.</p></div>
      <div><h3>Tackling and dribbling work where they matter</h3><p>Defenders and midfielders with better tackling win more tackles; forwards with better dribbling win more take-ons.</p></div>
      <div class="g"><h3>Passing is partly the team</h3><p>Good passers complete more than expected, but compared only with their own team-mates the link drops sharply. Strong teams make passing look easy.</p></div>
      <div class="o"><h3>Crossing, and a twist for defenders</h3><p>Crossing shows no link at all. Defenders with higher dribbling ratings win fewer take-ons, likely because full-backs try harder ones than centre-backs.</p></div>
    </div>
  </div>
</section>

<section class="band" style="background:var(--panel)">
  <div class="wrap">
    <h2 class="sec">All 33 checks at a glance</h2>
    <p class="lead">Tap any square to open it above.</p>
    <div class="scroll"><table class="board" id="board"><thead><tr><th>Rating</th><th>Defenders</th><th>Midfielders</th><th>Forwards</th></tr></thead><tbody></tbody></table></div>
    <div class="legend" id="legend"></div>
    <details class="gloss"><summary>How to read the numbers</summary><dl>
      <dt>Link strength</dt><dd>A Spearman rank correlation from -1 to 1. Zero means the rating tells you nothing; 1 means the highest-rated player always performs best. In sport, 0.3 is a real link and 0.5 is strong.</dd>
      <dt>Best possible (noise ceiling)</dt><dd>Real matches are noisy. We split each season into odd and even games and measured how closely a player's numbers agree with themselves. That sets the highest correlation any rating could reach.</dd>
      <dt>Too random to tell</dt><dd>When the noise ceiling is below 0.50, one season has too few chances (such as shots or crosses) to rank players fairly, so the check was not tested.</dd>
      <dt>Clear yes vs Slightly</dt><dd>Both pass Holm multiple-testing correction across all 27 testable checks. Clear yes also reaches at least 30% of the noise ceiling.</dd>
      <dt>Rules first</dt><dd>Every definition, hypothesis and threshold was written and committed in docs/PROTOCOL.md before any rating was joined to any match metric.</dd>
    </dl></details>
  </div>
</section>

<footer class="band" style="border-top:1px solid var(--line)"><div class="wrap">
  <p>Match events: Pappalardo et al. (2019), A public data set of spatio-temporal match events in soccer competitions, Scientific Data 6:236, CC BY 4.0. Ratings: FIFA 18 rows of the Leone player dataset (28 May 2018 snapshot).</p>
  <p>Runs locally on localhost; raw and processed rating files are never committed or redistributed.</p>
</div></footer>

<script>
{
const D=__DATA_JSON__;
const P=__PLAYERS_JSON__;
const G=["defender","midfielder","forward"],GN={defender:"Defenders",midfielder:"Midfielders",forward:"Forwards"};
const LG=["England","France","Germany","Italy","Spain"];
const NM={attacking_finishing:"Finishing",attacking_short_passing:"Short passing",skill_long_passing:"Long passing",attacking_crossing:"Crossing",skill_dribbling:"Dribbling",skill_ball_control:"Ball control",defending_standing_tackle:"Standing tackle",defending_sliding_tackle:"Sliding tackle",attacking_heading_accuracy:"Heading",power_jumping:"Jumping",mentality_aggression:"Aggression"};
const M={
  finishing:{more:"score more than their chances are worth",less:"score less than their chances are worth",y:"goals above expected per shot",chance:"shots",no:"finish no better",what:"non-penalty goals minus expected goals, per shot (min 10 shots)"},
  short_passing:{more:"complete more short passes than expected",less:"complete fewer short passes than expected",y:"short passes completed above expected",chance:"passes",no:"are no better at completing short passes",what:"completed short passes (< 30 m) minus expected completion (min 100 passes)"},
  long_passing:{more:"complete more long passes than expected",less:"complete fewer long passes than expected",y:"long passes completed above expected",chance:"long passes",no:"are no better at completing long passes",what:"completed long passes (>= 30 m) minus expected completion (min 30 passes)"},
  crossing:{more:"complete more crosses than expected",less:"complete fewer crosses than expected",y:"crosses completed above expected",chance:"crosses",no:"are no better at completing crosses",what:"completed crosses minus expected completion (min 20 crosses)"},
  gatt_win:{more:"win more of their take-ons",less:"win fewer of their take-ons",y:"take-ons won",chance:"take-ons",no:"win no more of their take-ons",what:"share of ground attacking duels won (min 20 duels)"},
  gdef_win:{more:"win more of their tackles",less:"win fewer of their tackles",y:"tackles won",chance:"tackles",no:"win no more of their tackles",what:"share of ground defending duels won (min 20 duels)"},
  air_win:{more:"win more headers",less:"win fewer headers",y:"aerial duels won",chance:"headers",no:"win no more headers",what:"share of aerial duels won (min 20 duels)"},
  fouls_p90:{more:"commit more fouls",less:"commit fewer fouls",y:"fouls per 90 minutes",chance:"matches",no:"commit no more fouls",what:"fouls committed per 90 minutes"}
};
const V={supported:["v-yes","Clear yes"],weak:["v-some","Slightly"],"no evidence":["v-no","No link"],"noise-limited":["v-cant","Too random to tell"],opp:["v-opp","The opposite"]};
const vk=c=>c.opp?"opp":c.label;
const ids=[...new Set(D.map(c=>c.id))];
const get=(id,g)=>D.find(c=>c.id===id&&c.g===g);
const f=(v,d=2)=>v==null?"-":(v<0?"-":"")+Math.abs(v).toFixed(d);
const cap=s=>s[0].toUpperCase()+s.slice(1);
let cur={id:"H9",g:"defender"};

function sentence(c){
  const m=M[c.metric],who=`${GN[c.g].toLowerCase()} with a higher ${NM[c.attr]} rating`;
  const k=vk(c);
  if(k==="supported")return `Yes. Among ${GN[c.g].toLowerCase()}, those with a higher ${NM[c.attr]} rating clearly ${m.more}.`;
  if(k==="weak")return `Slightly. ${cap(who)} ${m.more}, but only by a little.`;
  if(k==="opp")return `The opposite. ${cap(who)} actually ${m.less}.`;
  if(k==="no evidence")return `No. ${cap(who)} ${m.no} than lower-rated ones.`;
  return `Can't tell. One season gives too few ${m.chance} to rank ${GN[c.g].toLowerCase()} fairly on this, so it wasn't tested.`;
}

const Q=[["H9","defender"],["H4","defender"],["H5","forward"],["H5","defender"],["H11","defender"]];
const OPT=[["yes","Yes"],["no","No"],["opp","Opposite"]];
const truth=c=>c.opp?"opp":(c.label==="supported"||c.label==="weak")?"yes":"no";
let qi=0,score=0,answered=false;
function quiz(){
  const el=document.getElementById("quiz");
  if(qi>=Q.length){
    el.innerHTML=`<div class="step"><span>Quick quiz</span><span>Done</span></div><h2>You got ${score} of ${Q.length}</h2><p class="reveal">${score>=4?"Sharp eye. ":score>=2?"Not bad. ":"Ratings fool most people. "}Now look up any rating below.</p><div class="qnav"><button id="again">Play again</button><span></span></div>`;
    el.querySelector("#again").onclick=()=>{qi=0;score=0;quiz()};
    return;
  }
  const [id,g]=Q[qi],c=get(id,g);answered=false;
  el.innerHTML=`<div class="step"><span>Guess first</span><span>${qi+1} of ${Q.length}</span></div><h2>Do ${GN[g].toLowerCase()} with a higher ${NM[c.attr]} rating ${M[c.metric].more}?</h2><div class="opts">${OPT.map(o=>`<button data-o="${o[0]}">${o[1]}</button>`).join("")}</div><p class="reveal" id="rev"></p><div class="qnav"><span style="font-size:14px;color:#56665d">Score ${score}</span><button id="next" disabled>${qi===Q.length-1?"See score":"Next"}</button></div>`;
  el.querySelectorAll(".opts button").forEach(b=>b.onclick=()=>{
    if(answered)return;answered=true;const t=truth(c);
    if(b.dataset.o===t)score++;else b.classList.add("wrong");
    el.querySelector(`[data-o="${t}"]`).classList.add("right");
    el.querySelector("#rev").innerHTML=`${sentence(c)} <a href="#card" id="see-why">See why</a>`;
    el.querySelector("#see-why").onclick=e=>{e.preventDefault();go(id,g);document.getElementById("attrs").scrollIntoView({behavior:"smooth",block:"start"})};
    el.querySelector("#next").disabled=false;
    el.querySelector(".qnav span").textContent="Score "+score;
  });
  el.querySelector("#next").onclick=()=>{qi++;quiz()};
}

document.getElementById("attrs").innerHTML=ids.map(id=>`<button data-id="${id}">${NM[get(id,"defender").attr]}</button>`).join("");
document.getElementById("pos").innerHTML=G.map(g=>`<button data-g="${g}">${GN[g]}</button>`).join("");
document.getElementById("attrs").onclick=e=>{const b=e.target.closest("button");if(b)go(b.dataset.id,cur.g)};
document.getElementById("pos").onclick=e=>{const b=e.target.closest("button");if(b)go(cur.id,b.dataset.g)};
function go(id,g){cur={id,g};render()}

function check(name,why,v,p){
  let cls="b-na",t="n/a";
  if(v!=null&&p!=null){
    const s=Math.sign(p);
    if(Math.sign(v)===s&&Math.abs(v)>=0.5*Math.abs(p)){cls="b-ok";t="Holds"}
    else if(Math.sign(v)===s){cls="b-mid";t="Weaker"}
    else{cls="b-bad";t="Gone"}
  }
  return `<li><span class="badge ${cls}">${t}</span><span>${name}<small>${why}</small></span></li>`;
}

function render(){
  const c=get(cur.id,cur.g),m=M[c.metric],k=vk(c),[vc,vt]=V[k],s=c.sens;
  document.querySelectorAll("#attrs button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.id===c.id));
  document.querySelectorAll("#pos button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.g===c.g));
  document.querySelectorAll("#board button").forEach(b=>b.classList.toggle("cur",b.dataset.k===`${c.id}-${c.g}`));
  const tested=k!=="noise-limited"&&k!=="no evidence";
  const pos=c.lg.filter(v=>v!=null&&v>0).length,neg=c.lg.filter(v=>v!=null&&v<0).length;
  const lgv=c.opp?neg:pos;
  const teamNote=["short_passing","long_passing"].includes(c.metric)&&s.team<0.5*s.primary&&c.rho>0
    ?`<p><b>Caveat:</b> much of this comes from the team. Compared only with team-mates, the link drops from ${f(s.primary)} to ${f(s.team)}.</p>`:"";
  const lo=-0.5,hi=1,X=v=>((Math.max(lo,Math.min(hi,v))-lo)/(hi-lo)*100);
  const fillL=c.rho>=0?X(0):X(c.rho),fillW=Math.abs(X(c.rho)-X(0));
  document.getElementById("card").innerHTML=`
  <div>
    <span class="verdict ${vc}">${vt}</span>
    <h3>${sentence(c)}</h3>
    <div class="meter"><div class="bar"><span class="zero" style="left:${X(0)}%"></span><span class="fill${c.rho<0?" neg":""}" style="left:${fillL}%;width:${fillW}%"></span>${c.ceil!=null?`<span class="max" style="left:${X(c.ceil)}%" title="best possible"></span>`:""}</div>
    <div class="lbl"><span>Link strength ${f(c.rho)}</span><span>best possible ${f(c.ceil)}</span></div></div>
    <div class="fig" id="fig"><svg role="img" aria-label="Median ${m.y} for ten rating groups"></svg><div class="tip" id="tip"></div></div>
    <p class="figcap">${c.n} ${GN[c.g].toLowerCase()} split into ten equal groups by ${NM[c.attr]} rating, lowest to highest. Each dot is the group median; the shaded bar covers the middle half of players. Hover or tap a dot.</p>
  </div>
  <div>
    <p><b>Measured as:</b> ${m.what}, over a full season of at least 900 minutes.</p>
    ${teamNote}
    ${tested?`<p style="margin-top:14px"><b>Does it hold up?</b></p><ul class="checks">
      ${check("Every league on its own",`${lgv} of 5 leagues point the same way`,lgv>=4?c.rho:-c.rho,c.rho)}
      ${check("Ratings from the start of the season",`September ratings: ${f(s.launch)}`,s.launch,s.primary)}
      ${check("Compared with team-mates only",`within the same team: ${f(s.team)}`,s.team,s.primary)}
      ${check("Stricter playing-time cut",`1,500+ minutes: ${f(s.min1500)}`,s.min1500,s.primary)}
      ${check("Looser playing-time cut",`600+ minutes: ${f(s.min600)}`,s.min600,s.primary)}
    </ul>`:`<p style="margin-top:14px">${k==="noise-limited"?`Even a perfect rating could only reach ${f(c.ceil)} here, below the 0.50 cutoff set in advance, so this check is reported but not judged.`:`The link of ${f(c.rho)} is too small to rule out chance once all 27 checks are accounted for.`}</p>`}
    <details><summary>Show all the numbers</summary><div class="scroll"><table class="nums"><tbody>
      <tr><td>Players</td><td class="n">${c.n}</td></tr>
      <tr><td>Link strength (Spearman rho)</td><td class="n">${f(c.rho)}</td></tr>
      <tr><td>95% interval</td><td class="n">${f(c.lo)} to ${f(c.hi)}</td></tr>
      <tr><td>Best possible (noise ceiling)</td><td class="n">${f(c.ceil)}</td></tr>
      <tr><td>Strength / best possible</td><td class="n">${f(c.corr)}</td></tr>
      <tr><td>Holm-adjusted p</td><td class="n">${c.p==null?"not tested":f(c.p,4)}</td></tr>
      <tr><td>Start-of-season label</td><td class="n">${c.launchLabel}</td></tr>
      ${LG.map((l,i)=>`<tr><td>${l} alone</td><td class="n">${f(c.lg[i])}</td></tr>`).join("")}
      <tr><td>Exact birth-date matches only</td><td class="n">${f(s.exact)}</td></tr>
    </tbody></table></div></details>
  </div>`;
  const svg=document.querySelector("#fig svg");
  if(c.bins&&c.bins.length){
    if(window.__ro)window.__ro.disconnect();
    window.__ro=new ResizeObserver(()=>draw(c,svg));
    window.__ro.observe(svg);
    draw(c,svg);
  }else{
    svg.innerHTML=`<text x="50%" y="50%" text-anchor="middle">Processed data needed for bin chart</text>`;
  }
}

function draw(c,s){
  const W=s.clientWidth,H=s.clientHeight;if(!W)return;
  const mg={l:56,r:14,t:14,b:34},b=c.bins;
  const ys=b.flatMap(r=>[r[2],r[3]]),y0=Math.min(...ys),y1=Math.max(...ys),pad=(y1-y0)*.08||.01;
  const sx=i=>mg.l+(i+.5)/b.length*(W-mg.l-mg.r),sy=v=>H-mg.b-(v-(y0-pad))/(y1-y0+2*pad)*(H-mg.t-mg.b);
  const pm=["gatt_win","gdef_win","air_win"].includes(c.metric);
  const fm=v=>pm?Math.round(v*100)+"%":c.metric==="fouls_p90"?v.toFixed(1):(v>=0?"+":"-")+Math.abs(v*100).toFixed(1)+"%";
  const col=c.opp?"var(--opp)":"var(--yes)";
  let o=[y0,(y0+y1)/2,y1].map(t=>`<line x1="${mg.l}" x2="${W-mg.r}" y1="${sy(t)}" y2="${sy(t)}" stroke="var(--line)"/><text x="${mg.l-6}" y="${sy(t)+4}" text-anchor="end">${fm(t)}</text>`).join("");
  o+=b.map((r,i)=>`<rect x="${sx(i)-7}" y="${sy(r[3])}" width="14" height="${Math.max(2,sy(r[2])-sy(r[3]))}" rx="4" fill="${col}" opacity=".22"/>`).join("");
  o+=`<polyline fill="none" stroke="${col}" stroke-width="2.5" points="${b.map((r,i)=>sx(i)+","+sy(r[1])).join(" ")}"/>`;
  o+=b.map((r,i)=>`<circle data-i="${i}" cx="${sx(i)}" cy="${sy(r[1])}" r="6" fill="${col}" stroke="var(--panel)" stroke-width="2"/>`).join("");
  o+=`<text x="${mg.l}" y="${H-10}">lowest rated</text><text x="${W-mg.r}" y="${H-10}" text-anchor="end">highest rated</text>`;
  s.innerHTML=o;
  const tip=document.getElementById("tip");
  const near=e=>{const r=s.getBoundingClientRect(),x=e.clientX-r.left;let i=Math.round((x-mg.l)/((W-mg.l-mg.r)/b.length)-.5);return Math.max(0,Math.min(b.length-1,i))};
  s.onpointermove=e=>{const i=near(e),r=b[i];tip.style.left=Math.min(W-135,Math.max(135,sx(i)))+"px";tip.style.top=sy(r[1])+"px";tip.textContent=`Group ${i+1}: avg rating ${Math.round(r[0])}, ${fm(r[1])} ${M[c.metric].y}`;tip.style.opacity=1};
  s.onpointerleave=()=>tip.style.opacity=0;
}

document.querySelector("#board tbody").innerHTML=ids.map(id=>`<tr><td class="a">${NM[get(id,"defender").attr]}</td>`+G.map(g=>{const c=get(id,g),[vc,vt]=V[vk(c)];return `<td><button class="${vc}" data-k="${id}-${g}" title="${vt}: ${f(c.rho)}">${vt}</button></td>`}).join("")+"</tr>").join("");
document.getElementById("board").onclick=e=>{
  const b=e.target.closest("button");if(!b)return;
  const[id,g]=b.dataset.k.split("-");go(id,g);
  document.getElementById("attrs").scrollIntoView({behavior:"smooth",block:"start"});
};
document.getElementById("legend").innerHTML=Object.values(V).map(([c,t])=>`<span class="${c}">${t}</span>`).join("");

// Player lookup section
let pState={q:"",g:"all",lg:"all",id:P.length?P[0].id:null};
function initPlayers(){
  if(!P.length){
    document.getElementById("player-sec").style.display="none";
    return;
  }
  const ppos=document.getElementById("ppos");
  ppos.innerHTML=[["all","All positions"],...G.map(g=>[g,GN[g]])].map(([k,l])=>`<button data-pg="${k}">${l}</button>`).join("");
  ppos.onclick=e=>{const b=e.target.closest("button");if(!b)return;pState.g=b.dataset.pg;renderPlayers()};

  const plg=document.getElementById("plg");
  plg.innerHTML=[["all","All leagues"],...LG.map(l=>[l,l])].map(([k,l])=>`<button data-pl="${k}">${l}</button>`).join("");
  plg.onclick=e=>{const b=e.target.closest("button");if(!b)return;pState.lg=b.dataset.pl;renderPlayers()};

  const search=document.getElementById("psearch");
  search.oninput=()=>{pState.q=search.value.trim().toLowerCase();renderPlayers()};
  renderPlayers();
}

function renderPlayers(){
  document.querySelectorAll("#ppos button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.pg===pState.g));
  document.querySelectorAll("#plg button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.pl===pState.lg));
  const matches=P.filter(p=>{
    if(pState.g!=="all"&&p.g!==pState.g)return false;
    if(pState.lg!=="all"&&p.lg!==pState.lg)return false;
    if(pState.q&&!(p.name.toLowerCase().includes(pState.q)||p.full.toLowerCase().includes(pState.q)))return false;
    return true;
  });
  const top=matches.slice(0,12);
  if(!matches.some(p=>p.id===pState.id))pState.id=top.length?top[0].id:null;

  const chips=document.getElementById("pchips");
  chips.innerHTML=top.map(p=>`<button data-pid="${p.id}" aria-pressed="${p.id===pState.id}">${p.name} (${p.lg}, OVR ${p.ovr})</button>`).join("")
    +(matches.length>12?`<span style="font-size:13px;color:var(--mute);align-self:center">+${matches.length-12} more - type to narrow</span>`:"");
  chips.onclick=e=>{const b=e.target.closest("button");if(!b)return;pState.id=Number(b.dataset.pid);renderPlayerCard()};
  renderPlayerCard();
}

function renderPlayerCard(){
  const card=document.getElementById("pcard");
  const p=P.find(x=>x.id===pState.id);
  if(!p){card.innerHTML=`<p>No players match those filters.</p>`;return}
  card.innerHTML=`
    <div class="pmeta">
      <div><small>Player</small><b>${p.full}</b></div>
      <div><small>Position group</small><b>${GN[p.g]}</b></div>
      <div><small>Main league</small><b>${p.lg}</b></div>
      <div><small>FIFA 18 overall</small><b>${p.ovr}</b></div>
      <div><small>League minutes</small><b>${p.min.toLocaleString()}</b></div>
    </div>
    <div class="pfig" id="pfig"><svg role="img" aria-label="Player FIFA 18 vs real pitch percentiles"></svg><div class="tip" id="ptip"></div></div>
    <p class="figcap">Green dot = FIFA 18 attribute percentile within ${GN[p.g].toLowerCase()}. Claret dot = 2017/18 real match metric percentile. Missing claret dots mean fewer attempts than the minimum threshold. Hover or tap a row.</p>
  `;
  const svg=document.querySelector("#pfig svg");
  if(window.__pro)window.__pro.disconnect();
  window.__pro=new ResizeObserver(()=>drawPlayer(p,svg));
  window.__pro.observe(svg);
  drawPlayer(p,svg);
}

function drawPlayer(p,s){
  const W=s.clientWidth,H=s.clientHeight;if(!W)return;
  const mg={l:140,r:108,t:20,b:36};
  const sx=v=>mg.l+(v/100)*(W-mg.l-mg.r);
  const sy=i=>mg.t+(i+0.5)/ids.length*(H-mg.t-mg.b);
  let o=[0,25,50,75,100].map(t=>`<line x1="${sx(t)}" x2="${sx(t)}" y1="${mg.t}" y2="${H-mg.b}" stroke="var(--line)"/><text x="${sx(t)}" y="${H-12}" text-anchor="middle">${t}th</text>`).join("");
  p.items.forEach((it,i)=>{
    const id=ids[i],c=get(id,p.g),y=sy(i),aPct=it[0],mPct=it[1];
    const [,vt]=V[vk(c)];
    o+=`<text x="${mg.l-10}" y="${y+4}" text-anchor="end" style="fill:var(--ink);font-weight:500">${NM[c.attr]}</text>`;
    o+=`<text x="${W-mg.r+4}" y="${y+4}" text-anchor="start" style="font-size:11px;fill:var(--mute)">${vt}</text>`;
    if(mPct!=null){
      o+=`<line x1="${sx(aPct)}" x2="${sx(mPct)}" y1="${y}" y2="${y}" stroke="#b8c4bd" stroke-width="2.5"/>`;
      o+=`<circle cx="${sx(mPct)}" cy="${y}" r="6" fill="var(--opp)" stroke="#fff" stroke-width="1.8"/>`;
    }
    o+=`<circle cx="${sx(aPct)}" cy="${y}" r="6" fill="var(--yes)" stroke="#fff" stroke-width="1.8"/>`;
    o+=`<rect data-i="${i}" x="${mg.l}" y="${y-13}" width="${W-mg.l-mg.r}" height="26" fill="transparent" style="cursor:pointer"/>`;
  });
  o+=`<circle cx="${mg.l+8}" cy="8" r="5" fill="var(--yes)"/><text x="${mg.l+18}" y="12">FIFA 18 rating %ile</text>`;
  o+=`<circle cx="${mg.l+158}" cy="8" r="5" fill="var(--opp)"/><text x="${mg.l+168}" y="12">2017/18 match metric %ile</text>`;
  s.innerHTML=o;
  const tip=document.getElementById("ptip");
  s.onpointermove=e=>{
    const hit=e.target.closest("rect[data-i]");
    if(!hit){tip.style.opacity=0;return}
    const i=Number(hit.dataset.i),it=p.items[i],c=get(ids[i],p.g);
    const y=sy(i);
    const mTxt=it[1]!=null?`Pitch ${Math.round(it[1])}th %ile (${it[4]} attempts)`:`Too few attempts (${it[4]})`;
    tip.style.left=Math.min(W-130,Math.max(130,sx(it[0])))+"px";
    tip.style.top=y+"px";
    tip.textContent=`${NM[c.attr]}: FIFA ${it[2]} (${Math.round(it[0])}th %ile) | ${mTxt}`;
    tip.style.opacity=1;
  };
  s.onpointerleave=()=>tip.style.opacity=0;
}

quiz();
render();
initPlayers();
}
</script>
</body>
</html>
"""
