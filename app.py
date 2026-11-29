# -*- coding: utf-8 -*-
"""Questionnaire Repas de fin d'année — La Pétanque Haulchinoise
Hébergé en local sur le Mac. Réponses anonymes -> SQLite dédiée + dashboard.
"""
import os
import sqlite3
import secrets
from datetime import datetime

from flask import Flask, request, jsonify, g, render_template_string, redirect
from markupsafe import Markup

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "reponses.db"))
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "petanque2026")   # accès dashboard

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    d = os.path.dirname(DB_PATH)
    if d:
        os.makedirs(d, exist_ok=True)
    with sqlite3.connect(DB_PATH) as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS reponses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                horodatage TEXT NOT NULL,
                plat TEXT,
                qualite_gustative INTEGER,
                portions INTEGER,
                temperature INTEGER,
                presentation_assiettes INTEGER,
                trou_normand INTEGER,
                decoration_tables INTEGER,
                decoration_salle INTEGER,
                confort_tables INTEGER,
                chanteur INTEGER,
                dj INTEGER,
                ambiance INTEGER,
                -- tombola
                concept_tickets INTEGER,
                prix_tickets INTEGER,
                clarte_regles INTEGER,
                qualite_lots INTEGER,
                organisation_tirages INTEGER,
                action_caritative INTEGER,
                caritative_2027 TEXT,
                amelioration_tombola TEXT,
                -- repas / organisation
                accueil INTEGER,
                qualite_service INTEGER,
                attente_plats INTEGER,
                deroulement_journee INTEGER,
                boissons INTEGER,
                organisation_generale INTEGER,
                note_globale INTEGER,
                participer_2027 TEXT,
                apprecie TEXT,
                changer_2027 TEXT,
                observation_generale TEXT,
                nom_prenom TEXT
            )
        """)
        # Migration : ajoute les colonnes si elles manquent (base existante)
        for col, typ in [("observation_generale", "TEXT"), ("nom_prenom", "TEXT")]:
            cols_existantes = [r[1] for r in c.execute("PRAGMA table_info(reponses)").fetchall()]
            if col not in cols_existantes:
                c.execute(f"ALTER TABLE reponses ADD COLUMN {col} {typ}")

# ---------------------------------------------------------------- constantes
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

# ---------------------------------------------------------------- pages
INDEX_HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Questionnaire — Repas de fin d'année</title>
<style>
:root{--bleu:#1e3a8a;--or:#f59e0b;--bg:#f4f6fb;--card:#ffffff;--txt:#1f2937;--muted:#6b7280;}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;background:var(--bg);color:var(--txt);line-height:1.55;}
.wrap{max-width:680px;margin:0 auto;padding:16px 16px 60px;}
header{text-align:center;padding:28px 12px 18px;background:linear-gradient(135deg,#1e3a8a,#3b5bdb);color:#fff;border-radius:0 0 22px 22px;margin-bottom:22px;}
header h1{font-size:1.5rem;letter-spacing:.5px;}
header .sous{font-size:.95rem;opacity:.92;margin-top:6px;}
.intro{background:#fff;border-left:4px solid var(--or);padding:14px 16px;border-radius:10px;font-size:.95rem;margin-bottom:22px;color:var(--muted);}
section{background:var(--card);border-radius:14px;padding:18px;margin-bottom:18px;box-shadow:0 1px 4px rgba(0,0,0,.06);}
section h2{font-size:1.1rem;margin-bottom:14px;color:var(--bleu);display:flex;align-items:center;gap:8px;}
section h2 .num{background:var(--bleu);color:#fff;width:26px;height:26px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:.9rem;flex-shrink:0;}
.row{display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid #eef1f6;gap:12px;}
.row:last-child{border-bottom:none}
.row .label{flex:1;font-size:.95rem;}
.stars{display:flex;gap:5px;flex-direction:row-reverse;justify-content:flex-end;}
.stars input{display:none}
.stars label{font-size:1.5rem;color:#d1d5db;cursor:pointer;transition:color .12s;}
.stars input:checked~label,
.stars label:hover,
.stars label:hover~label{color:var(--or);}
.choice{display:flex;flex-wrap:wrap;gap:8px;}
.choice label{background:#f1f4fa;border:2px solid transparent;border-radius:10px;padding:9px 14px;cursor:pointer;font-size:.95rem;}
.choice input{display:none}
.choice input:checked+span{font-weight:600}
.choice label:has(input:checked){border-color:var(--bleu);background:#e7edfb;}
.note10{display:flex;gap:6px;flex-wrap:wrap;justify-content:center;padding:6px 0;}
.note10 button{width:38px;height:38px;border-radius:50%;border:2px solid #d1d5db;background:#fff;font-size:1rem;color:var(--txt);cursor:pointer;}
.note10 button.sel{background:var(--or);border-color:var(--or);color:#fff;font-weight:700;}
textarea{width:100%;border:2px solid #e5e7eb;border-radius:10px;padding:12px;font-size:.95rem;font-family:inherit;resize:vertical;min-height:80px;}
textarea:focus{outline:none;border-color:var(--bleu);}
.bouton{display:block;width:100%;background:var(--bleu);color:#fff;border:none;border-radius:12px;padding:16px;font-size:1.1rem;font-weight:700;cursor:pointer;letter-spacing:.5px;}
.bouton:hover{background:#172f6e}
#merci{display:none;text-align:center;background:#fff;border-radius:16px;padding:40px 20px;box-shadow:0 2px 10px rgba(0,0,0,.08);margin-top:20px;}
#merci .emoji{font-size:3rem;}
#merci h2{color:var(--bleu);margin:12px 0 6px;}
footer{text-align:center;color:var(--muted);font-size:.85rem;margin-top:26px;}
</style>
</head>
<body>
<header>
  <h1>🔵 La Pétanque Haulchinoise</h1>
  <div class="sous">Questionnaire de satisfaction — Repas de fin d'année 2026</div>
</header>
<div class="wrap">
  <div class="intro">ℹ️ Ce questionnaire est <b>facultatif</b>. Toutes les réponses restent <b>anonymes</b> — sauf si vous choisissez de laisser votre nom, ce qui est entièrement libre. Merci pour votre participation !</div>

<form id="form">
  <section>
    <h2><span class="num">1</span> Quel plat avez-vous choisi ?</h2>
    <div class="choice">
      <label><input type="radio" name="plat" value="Carbonnade flamande"><span>Carbonnade flamande</span></label>
      <label><input type="radio" name="plat" value="Choucroute"><span>Choucroute</span></label>
      <label><input type="radio" name="plat" value="Cordon bleu et gratin dauphinois"><span>Cordon bleu et gratin dauphinois</span></label>
    </div>
  </section>

  <section>
    <h2><span class="num">2</span> Le repas — votre avis</h2>
    <div class="scale">1 = Très insatisfait · 5 = Très satisfait</div>
    {{ rows_repas }}
  </section>

  <section>
    <h2><span class="num">3</span> La tombola — votre avis</h2>
    <div class="scale">1 = Très insatisfait · 5 = Très satisfait</div>
    {{ rows_tombola }}
    <div class="qtxt"><b>Souhaitez-vous que nous refassions une action caritative l'année prochaine ?</b></div>
    <div class="choice">
      <label><input type="radio" name="caritative_2027" value="Oui"><span>Oui</span></label>
      <label><input type="radio" name="caritative_2027" value="Non"><span>Non</span></label>
      <label><input type="radio" name="caritative_2027" value="Sans avis"><span>Sans avis</span></label>
    </div>
    <div class="qtxt"><b>Comment pourrions-nous améliorer la tombola ?</b></div>
    <textarea name="amelioration_tombola" placeholder="Votre idée..."></textarea>
  </section>

  <section>
    <h2><span class="num">4</span> Le repas et l'organisation — votre avis</h2>
    <div class="scale">1 = Très insatisfait · 5 = Très satisfait</div>
    {{ rows_orga }}
  </section>

  <section>
    <h2><span class="num">5</span> Bilan global</h2>
    <div class="qtxt"><b>Quelle note globale donneriez-vous à cette journée ?</b></div>
    <div class="note10" id="note10">
      {% for n in range(1,11) %}<button type="button" data-n="{{ n }}">{{ n }}</button>{% endfor %}
    </div>
    <input type="hidden" name="note_globale" id="note_globale">
    <div class="qtxt"><b>Souhaitez-vous participer au repas de fin d'année 2027 ?</b></div>
    <div class="choice">
      <label><input type="radio" name="participer_2027" value="Oui"><span>Oui</span></label>
      <label><input type="radio" name="participer_2027" value="Peut-être"><span>Peut-être</span></label>
      <label><input type="radio" name="participer_2027" value="Non"><span>Non</span></label>
    </div>
    <div class="qtxt"><b>Qu'avez-vous particulièrement apprécié ?</b></div>
    <textarea name="apprecie" placeholder="Votre ressenti..."></textarea>
    <div class="qtxt"><b>Que souhaiteriez-vous voir changer ou ajouter l'année prochaine ?</b></div>
    <textarea name="changer_2027" placeholder="Vos suggestions..."></textarea>
    <div class="qtxt"><b>Une remarque, une idée, un détail que nous n'aurions pas pensé à vous demander ? (facultatif)</b></div>
    <textarea name="observation_generale" placeholder="Écrivez librement ici..."></textarea>
  </section>

  <section>
    <h2><span class="num">6</span> Votre nom (facultatif)</h2>
    <div class="qtxt">Si vous le souhaitez, indiquez votre nom et prénom — sinon, laissez vide pour rester anonyme.</div>
    <input type="text" name="nom_prenom" id="nom_prenom" placeholder="Nom et prénom (facultatif)" style="width:100%;border:2px solid #e5e7eb;border-radius:10px;padding:12px;font-size:.95rem;font-family:inherit;">
  </section>

  <button type="submit" class="bouton">✅ Envoyer mon questionnaire</button>
</form>

<div id="merci">
  <div class="emoji">🙏</div>
  <h2>Merci pour votre participation !</h2>
  <p>Votre avis a bien été enregistré (de façon anonyme).</p>
</div>

<footer>Le comité de La Pétanque Haulchinoise</footer>
</div>

<script>
// note globale 1-10
const buttons = document.querySelectorAll('#note10 button');
buttons.forEach(b=>{
  b.addEventListener('click', ()=>{
    buttons.forEach(x=>x.classList.remove('sel'));
    b.classList.add('sel');
    document.getElementById('note_globale').value = b.dataset.n;
  });
});

document.getElementById('form').addEventListener('submit', async (e)=>{
  e.preventDefault();
  const fd = new FormData(e.target);
  const data = Object.fromEntries(fd.entries());
  const res = await fetch('/api/repondre', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify(data)
  });
  if(res.ok){
    document.getElementById('form').style.display='none';
    document.getElementById('merci').style.display='block';
    window.scrollTo({top:0,behavior:'smooth'});
  } else {
    alert("Une erreur est survenue, merci de réessayer.");
  }
});
</script>
</body>
</html>"""

def render_stars(name):
    out = ['<div class="row"><div class="label">']
    # label handled by caller
    return ""

@app.route("/")
def index():
    def rows(criteres):
        html = []
        for key, label in criteres:
            s = f'<div class="row"><div class="label">{label}</div><div class="stars">'
            for n in range(5, 0, -1):
                s += f'<input type="radio" name="{key}" id="{key}_{n}" value="{n}"><label for="{key}_{n}" title="{n}">★</label>'
            s += '</div></div>'
            html.append(s)
        return "\n".join(html)
    return render_template_string(
        INDEX_HTML,
        rows_repas=Markup(rows(CRITERES_REPAS)),
        rows_tombola=Markup(rows(CRITERES_TOMBOLA)),
        rows_orga=Markup(rows(CRITERES_ORGA)),
    )

@app.route("/api/repondre", methods=["POST"])
def repondre():
    data = request.get_json(silent=True) or {}
    cols = [
        "plat","qualite_gustative","portions","temperature","presentation_assiettes",
        "trou_normand","decoration_tables","decoration_salle","confort_tables",
        "chanteur","dj","ambiance","concept_tickets","prix_tickets","clarte_regles",
        "qualite_lots","organisation_tirages","action_caritative","caritative_2027",
        "amelioration_tombola","accueil","qualite_service","attente_plats",
        "deroulement_journee","boissons","organisation_generale","note_globale",
        "participer_2027","apprecie","changer_2027","observation_generale","nom_prenom",
    ]
    def num(v):
        try:
            return int(v)
        except (TypeError, ValueError):
            return None
    values = {"horodatage": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    for c in cols:
        values[c] = data.get(c)
    numeric = [
        "qualite_gustative","portions","temperature","presentation_assiettes",
        "trou_normand","decoration_tables","decoration_salle","confort_tables",
        "chanteur","dj","ambiance","concept_tickets","prix_tickets","clarte_regles",
        "qualite_lots","organisation_tirages","action_caritative","accueil",
        "qualite_service","attente_plats","deroulement_journee","boissons",
        "organisation_generale","note_globale",
    ]
    for c in numeric:
        values[c] = num(values[c])

    db = get_db()
    db.execute(
        "INSERT INTO reponses (" + ",".join(cols + ["horodatage"]) + ") VALUES (" + ",".join(["?"] * (len(cols)+1)) + ")",
        [values[c] for c in cols] + [values["horodatage"]],
    )
    db.commit()
    return jsonify({"ok": True})

# ---------------------------------------------------------------- dashboard
DASH_HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dashboard — Réponses questionnaire</title>
<style>
:root{--bleu:#1e3a8a;--or:#f59e0b;--bg:#f4f6fb;--txt:#1f2937;}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,Roboto,sans-serif;background:var(--bg);color:var(--txt);padding:20px;}
h1{color:var(--bleu);font-size:1.5rem;margin-bottom:4px;}
.stat{display:flex;gap:16px;flex-wrap:wrap;margin:18px 0;}
.card{background:#fff;border-radius:14px;padding:18px;box-shadow:0 1px 4px rgba(0,0,0,.06);flex:1;min-width:150px;}
.card .nb{font-size:2.2rem;font-weight:800;color:var(--bleu);}
.card .lab{color:#6b7280;font-size:.85rem;}
section{background:#fff;border-radius:14px;padding:18px;margin-bottom:18px;box-shadow:0 1px 4px rgba(0,0,0,.06);}
section h2{font-size:1.05rem;color:var(--bleu);margin-bottom:12px;}
.bar{display:flex;align-items:center;gap:10px;padding:5px 0;}
.bar .lbl{width:220px;font-size:.9rem;}
.bar .track{flex:1;background:#eef1f6;border-radius:8px;height:20px;overflow:hidden;}
.bar .fill{background:var(--or);height:100%;border-radius:8px;}
.bar .val{width:70px;text-align:right;font-size:.85rem;color:#6b7280;}
table{width:100%;border-collapse:collapse;font-size:.85rem;}
th,td{padding:8px 10px;border-bottom:1px solid #eef1f6;text-align:left;vertical-align:top;}
th{background:#f1f4fa;color:var(--bleu);position:sticky;top:0;}
.vert{color:#059669;font-weight:700}
.list-txt{margin:6px 0;padding:10px;background:#f9fafb;border-radius:8px;font-size:.9rem;}
.refresh{background:var(--bleu);color:#fff;border:none;padding:10px 18px;border-radius:10px;font-weight:600;cursor:pointer;}
</style>
</head>
<body>
<h1>📊 Réponses au questionnaire — Repas fin d'année 2026</h1>
<div class="stat">
  <div class="card"><div class="nb">{{ total }}</div><div class="lab">Réponses reçues</div></div>
  <div class="card"><div class="nb">{{ moy_note }}</div><div class="lab">Note globale moyenne /10</div></div>
  {{ stats_extra }}
</div>
<button class="refresh" onclick="location.reload()">🔄 Actualiser</button>

{{ sections }}

<h2 style="margin-bottom:10px">📋 Détail des réponses</h2>
<section style="overflow-x:auto">
<table>
<thead><tr><th>#</th><th>Date</th><th>Nom</th><th>Plat</th><th>Note</th><th>Caritatif 2027</th><th>Participer 2027</th><th>Apprécié</th><th>À changer</th></tr></thead>
<tbody>{{ table_rows }}</tbody>
</table>
</section>
</body>
</html>"""

@app.route("/dashboard")
def dashboard():
    pw = request.args.get("pw", "")
    if pw != ADMIN_PASSWORD:
        return """<html><body style="font-family:sans-serif;text-align:center;padding-top:60px">
        <h2>Accès protégé</h2>
        <form method="get"><input type="password" name="pw" placeholder="Mot de passe" style="padding:8px">
        <button type="submit" style="padding:8px 16px">Accéder</button></form></body></html>"""

    db = get_db()
    rows = db.execute("SELECT * FROM reponses ORDER BY id DESC").fetchall()
    total = len(rows)
    moy_note = "—"
    if total:
        notes = [r["note_globale"] for r in rows if r["note_globale"] is not None]
        if notes:
            moy_note = f"{sum(notes)/len(notes):.1f}"

    def stat_block(criteres):
        html = []
        for key, label in criteres:
            vals = [r[key] for r in rows if r[key] is not None]
            if not vals:
                html.append(f'<div class="bar"><div class="lbl">{label}</div><div class="track"></div><div class="val">—</div></div>')
                continue
            av = sum(vals)/len(vals)
            pct = (av/5)*100
            html.append(f'<div class="bar"><div class="lbl">{label}</div><div class="track"><div class="fill" style="width:{pct:.0f}%"></div></div><div class="val">{av:.1f} / 5</div></div>')
        return "\n".join(html)

    # note globale distribution
    note_dist = [0]*11
    for r in rows:
        if r["note_globale"] is not None and 1 <= r["note_globale"] <= 10:
            note_dist[r["note_globale"]] += 1

    # oui/non
    def count(field):
        d = {}
        for r in rows:
            v = r[field]
            if v:
                d[v] = d.get(v, 0) + 1
        return d

    plat_d = count("plat")
    carit_d = count("caritative_2027")
    part_d = count("participer_2027")

    stats_extra = ""
    sections = ""

    sections += "<section><h2>🍽️ Le repas</h2>" + stat_block(CRITERES_REPAS) + "</section>"
    sections += "<section><h2>🎟️ La tombola</h2>" + stat_block(CRITERES_TOMBOLA) + "</section>"
    sections += "<section><h2>🕐 Le repas & l'organisation</h2>" + stat_block(CRITERES_ORGA) + "</section>"

    # répartition plat
    if plat_d:
        items = "".join(f'<div class="list-txt">{k} : <b>{v}</b></div>' for k, v in plat_d.items())
        sections += f"<section><h2>🍛 Répartition des plats choisis</h2>{items}</section>"

    # caritatif
    if carit_d:
        items = "".join(f'<div class="list-txt">{k} : <b>{v}</b></div>' for k, v in carit_d.items())
        sections += f"<section><h2>❤️ Refaire une action caritative l'an prochain ?</h2>{items}</section>"

    # participer
    if part_d:
        items = "".join(f'<div class="list-txt">{k} : <b>{v}</b></div>' for k, v in part_d.items())
        sections += f"<section><h2>🗓️ Participer au repas 2027 ?</h2>{items}</section>"

    # textes libres
    def liste_texte(field, titre):
        vals = [r[field] for r in rows if r[field] and str(r[field]).strip()]
        if not vals:
            return ""
        items = "".join(f'<div class="list-txt">💬 {v}</div>' for v in vals)
        return f"<section><h2>{titre}</h2>{items}</section>"

    sections += liste_texte("amelioration_tombola", "💡 Améliorer la tombola")
    sections += liste_texte("apprecie", "👍 Particulièrement apprécié")
    sections += liste_texte("changer_2027", "🔄 À changer / ajouter l'an prochain")
    sections += liste_texte("observation_generale", "📝 Observations générales")

    # participants ayant laissé leur nom
    noms = [(r['nom_prenom'], r['note_globale']) for r in rows if r['nom_prenom'] and str(r['nom_prenom']).strip()]
    if noms:
        items = "".join(f'<div class="list-txt">👤 <b>{n}</b> — note {note or "—"}/10</div>' for n, note in noms)
        sections += f"<section><h2>✨ Participants s'étant identifiés</h2>{items}</section>"

    table_rows = ""
    for i, r in enumerate(rows, 1):
        table_rows += f"<tr><td>{i}</td><td>{r['horodatage']}</td><td>{r['nom_prenom'] or '—'}</td><td>{r['plat'] or '—'}</td><td>{r['note_globale'] or '—'}</td><td>{r['caritative_2027'] or '—'}</td><td>{r['participer_2027'] or '—'}</td><td>{r['apprecie'] or '—'}</td><td>{r['changer_2027'] or '—'}</td></tr>"

    return render_template_string(DASH_HTML, total=total, moy_note=moy_note,
        stats_extra=Markup(stats_extra), sections=Markup(sections), table_rows=Markup(table_rows))

@app.route("/api/export")
def export():
    pw = request.args.get("pw", "")
    if pw != ADMIN_PASSWORD:
        return jsonify({"error": "unauthorized"}), 401
    db = get_db()
    rows = db.execute("SELECT * FROM reponses ORDER BY id DESC").fetchall()
    return jsonify([dict(r) for r in rows])

# Initialisation de la base au démarrage (fonctionne aussi avec gunicorn)
init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5070)), debug=False)
