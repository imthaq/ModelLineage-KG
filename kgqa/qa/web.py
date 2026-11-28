"""Small Flask web UI.   python -m kgqa.qa.web   ->  http://127.0.0.1:5000

Shows the answer (generated text) next to the evidence: every retrieved fact with its provenance badge, the reasoning paths,
the SPARQL that was executed and the grounding check.
"""
import argparse
import html

from flask import Flask, jsonify, request

from kgqa.qa.engine import QAEngine
from kgqa.qa.llm import get_client, load_config

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>ModelLineage-KG advisor</title>
<style>
body{font-family:system-ui,Segoe UI,Arial,sans-serif;max-width:980px;margin:24px auto;padding:0 14px;color:#1b1b1b}
textarea{width:100%;font-size:16px;padding:8px}button{font-size:16px;padding:8px 18px;margin-top:8px;cursor:pointer}
.badge{display:inline-block;font-size:12px;padding:1px 7px;border-radius:9px;color:#fff;margin-right:6px}
.explicit{background:#2e7d32}.inferred{background:#1565c0}.computed{background:#6d4c41}.predicted{background:#e65100}
.box{border:1px solid #ccc;border-radius:8px;padding:10px 14px;margin:12px 0}.gen{background:#f3f0ff}
pre{white-space:pre-wrap;background:#f6f6f6;padding:8px;border-radius:6px;font-size:12px}small{color:#555}
li{margin:3px 0}
</style></head><body>
<h2>ModelLineage-KG advisor</h2>
<p><small>Knowledge-graph grounded answers. Green = stored fact, blue = inferred by rules, brown = computed, orange = prediction (not a fact), purple box = text written by the LLM.</small></p>
<textarea id="q" rows="3" placeholder="e.g. Can I use Salesforce/SFR-Embedding-Mistral commercially?"></textarea><br>
<button onclick="ask()">Ask</button> <span id="busy"></span>
<div id="out"></div>
<script>
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function ask(){
  document.getElementById('busy').textContent='working...';
  const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:document.getElementById('q').value})});
  const a=await r.json(); document.getElementById('busy').textContent='';
  if(a.error){document.getElementById('out').innerHTML='<div class="box">Error: '+esc(a.error)+'</div>';return;}
  let h='<div class="box gen"><b>Generated answer</b> <small>(status: '+esc(a.status)+', written by: '+esc(a.generated_by)+')</small><p>'+esc(a.text)+'</p></div>';
  (a.warnings||[]).forEach(w=>{h+='<div class="box" style="background:#fff3e0"><b>Warning:</b> '+esc(w)+'</div>';});
  if(a.guard&&a.guard.grounded!==undefined){h+='<div class="box"><b>Grounding check</b>: '+(a.guard.grounded?'passed':'<span style="color:#b71c1c">FAILED</span>')+'<br><small>cited: '+esc((a.guard.cited||[]).join(', '))+'; ids not in context: '+esc((a.guard.ids_not_in_context||[]).join(', ')||'none')+'; invalid citations: '+esc((a.guard.invalid_citations||[]).join(', ')||'none')+'</small></div>';}
  h+='<div class="box"><b>Retrieved graph facts</b><ul>'+a.facts.map(f=>'<li><span class="badge '+f.kind+'">'+f.kind+'</span>['+f.fid+'] '+esc(f.text)+(f.evidence?' <small>(evidence: '+esc(f.evidence)+')</small>':'')+'</li>').join('')+'</ul></div>';
  if(a.paths.length){h+='<div class="box"><b>Reasoning paths</b> (explicit derivedFrom hops)<ul>'+a.paths.map(p=>'<li>'+esc(p)+'</li>').join('')+'</ul></div>';}
  h+='<div class="box"><b>Plan</b><ul>'+a.plan.map(p=>'<li>'+esc(p)+'</li>').join('')+'</ul></div>';
  h+='<details class="box"><summary><b>SPARQL executed</b></summary>'+a.queries.map(q=>'<p>'+esc(q.module)+'</p><pre>'+esc(q.sparql)+'</pre>').join('')+'</details>';
  if(a.sources.length){h+='<div class="box"><b>Hub pages</b><ul>'+a.sources.map(s=>'<li><a href="'+esc(s)+'" target="_blank">'+esc(s)+'</a></li>').join('')+'</ul></div>';}
  document.getElementById('out').innerHTML=h;
}
</script></body></html>"""


def create_app(engine: QAEngine) -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index():
        return PAGE

    @app.post("/api/ask")
    def api_ask():
        q = (request.get_json(silent=True) or {}).get("question", "").strip()
        if not q:
            return jsonify({"error": "empty question"}), 400
        try:
            return jsonify(engine.ask(q).to_dict())
        except Exception as e:  # LLM / config problems are shown to the user instead of a stack trace
            return jsonify({"error": f"{type(e).__name__}: {e}"}), 500

    return app


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config"); ap.add_argument("--port", type=int, default=5000); ap.add_argument("--no-llm", action="store_true")
    a = ap.parse_args()
    llm = None if a.no_llm else get_client(load_config(a.config))
    create_app(QAEngine(llm=llm)).run(host="127.0.0.1", port=a.port)


if __name__ == "__main__":
    main()
