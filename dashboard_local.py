# -*- coding: utf-8 -*-
"""Dashboard LOCAL — consulte les réponses du questionnaire (hébergé sur Render)
depuis le Mac. Fait un fetch vers l'API Render à chaque actualisation.
"""
import json
import urllib.request

from flask import Flask, render_template_string

RENDER_EXPORT = "https://questionnaire-repas.onrender.com/api/export?pw=petanque2026"

app = Flask(__name__)

CRITERES_REPAS = [
    ("qualite_gustative", "Qualité gustative du plat"),
    ("portions", "Générosité des portions"),
    ("temperature", "Température des plats"),
    ("presentation_assiettes", "Présentation des assiettes"),
    ("trou_normand", "Trou normand"),
    ("decoration_tables", "Décoration des tables"),
    ("decoration_salle", "Décoration de la salle"),
    ("confort_tables", "Confort et disposition des tables"),
    ("chanteur", "Prestation du chanteur"),
    ("dj", "Animation du DJ"),
    ("ambiance", "Ambiance générale"),
]
CRITERES_TOMBOLA = [
    ("concept_tickets", "Concept des tickets à gratter"),
    ("prix_tickets", "Prix des tickets"),
    ("clarte_regles", "Clarté des règles"),
    ("qualite_lots", "Qualité et diversité des lots"),
    ("organisation_tirages", "Organisation des tirages"),
    ("action_caritative", "Action caritative pour l'ADCP"),
]
CRITERES_ORGA = [
    ("accueil", "Accueil des participants"),
    ("qualite_service", "Qualité de service"),
    ("attente_plats", "Temps d'attente entre les plats"),
    ("deroulement_journee", "Déroulement de la journée"),
    ("boissons", "Choix et tarifs des boissons"),
    ("organisation_generale", "Organisation générale"),
]

def fetch_reponses():
    req = urllib.request.Request(RENDER_EXPORT, headers={"User-Agent": "dashboard-local"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read())

HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dashboard local — Réponses questionnaire</title>
<style>
:root{--bleu:#1e3a8a;--or:#f59e0b;--bg:#f4f6fb;--txt:#1f2937;}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,Roboto,sans-serif;background:var(--bg);color:var(--txt);padding:20px;}
h1{color:var(--bleu);font-size:1.4rem;}
.eret{color:#b91c1c;background:#fee2e2;padding:14px;border-radius:10px;margin:14px 0;}
.stat{display:flex;gap:16px;flex-wrap:wrap;margin:16px 0;}
.card{background:#fff;border-radius:14px;padding:18px;box-shadow:0 1px 4px rgba(0,0,0,.06);flex:1;min-width:150px;}
.card .nb{font-size:2.2rem;font-weight:800;color:var(--bleu);}
.card .lab{color:#6b7280;font-size:.85rem;}
section{background:#fff;border-radius:14px;padding:18px;margin-bottom:16px;box-shadow:0 1px 4px rgba(0,0,0,.06);}
section h2{font-size:1.05rem;color:var(--bleu);margin-bottom:12px;}
.bar{display:flex;align-items:center;gap:10px;padding:5px 0;}
.bar .lbl{width:230px;font-size:.9rem;}
.bar .track{flex:1;background:#eef1f6;border-radius:8px;height:20px;overflow:hidden;}
.bar .fill{background:var(--or);height:100%;border-radius:8px;}
.bar .val{width:70px;text-align:right;font-size:.85rem;color:#6b7280;}
.list-txt{margin:6px 0;padding:10px;background:#f9fafb;border-radius:8px;font-size:.9rem;}
.refresh{background:var(--bleu);color:#fff;border:none;padding:10px 18px;border-radius:10px;font-weight:600;cursor:pointer;font-size:1rem;}
.sync{color:#6b7280;font-size:.85rem;margin-top:8px;}
</style>
</head>
<body>
<h1>📊 Réponses au questionnaire (depuis Render)</h1>
{{ error }}
<div class="stat">
  <div class="card"><div class="nb">{{ total }}</div><div class="lab">Réponses reçues</div></div>
  <div class="card"><div class="nb">{{ moy_note }}</div><div class="lab">Note globale moyenne /10</div></div>
</div>
<button class="refresh" onclick="location.reload()">🔄 Actualiser</button>
<div class="sync">Dernière synchro : {{ sync_time }}</div>
{{ sections }}
</body>
</html>"""

@app.route("/")
def index():
    try:
        rows = fetch_reponses()
        error = ""
    except Exception as e:
        rows = []
        error = f'<div class="eret">⚠️ Impossible de joindre Render : {e}<br>Vérifie ta connexion internet, ou que le service Render n\'est pas en train de se réveiller (attends ~30s et réessaie).</div>'

    total = len(rows)
    moy_note = "—"
    if total:
        notes = [r["note_globale"] for r in rows if r.get("note_globale") is not None]
        if notes:
            moy_note = f"{sum(notes)/len(notes):.1f}"

    def stat_block(criteres):
        html = []
        for key, label in criteres:
            vals = [r[key] for r in rows if r.get(key) is not None]
            if not vals:
                html.append(f'<div class="bar"><div class="lbl">{label}</div><div class="track"></div><div class="val">—</div></div>')
                continue
            av = sum(vals)/len(vals)
            pct = (av/5)*100
            html.append(f'<div class="bar"><div class="lbl">{label}</div><div class="track"><div class="fill" style="width:{pct:.0f}%"></div></div><div class="val">{av:.1f} / 5</div></div>')
        return "\n".join(html)

    def count(field):
        d = {}
        for r in rows:
            v = r.get(field)
            if v:
                d[v] = d.get(v, 0) + 1
        return d

    def liste_texte(field, titre):
        vals = [r[field] for r in rows if r.get(field) and str(r.get(field)).strip()]
        if not vals:
            return ""
        items = "".join(f'<div class="list-txt">💬 {v}</div>' for v in vals)
        return f"<section><h2>{titre}</h2>{items}</section>"

    sections = ""
    sections += "<section><h2>🍽️ Le repas</h2>" + stat_block(CRITERES_REPAS) + "</section>"
    sections += "<section><h2>🎟️ La tombola</h2>" + stat_block(CRITERES_TOMBOLA) + "</section>"
    sections += "<section><h2>🕐 Le repas & l'organisation</h2>" + stat_block(CRITERES_ORGA) + "</section>"

    for field, titre in [("plat", "🍛 Répartition des plats choisis"), ("caritative_2027", "❤️ Refaire une action caritative l'an prochain ?"), ("participer_2027", "🗓️ Participer au repas 2027 ?")]:
        d = count(field)
        if d:
            items = "".join(f'<div class="list-txt">{k} : <b>{v}</b></div>' for k, v in d.items())
            sections += f"<section><h2>{titre}</h2>{items}</section>"

    sections += liste_texte("amelioration_tombola", "💡 Améliorer la tombola")
    sections += liste_texte("apprecie", "👍 Particulièrement apprécié")
    sections += liste_texte("changer_2027", "🔄 À changer / ajouter l'an prochain")

    import datetime
    sync_time = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    return render_template_string(HTML, total=total, moy_note=moy_note,
        error=error, sections=sections, sync_time=sync_time)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5080, debug=False)
