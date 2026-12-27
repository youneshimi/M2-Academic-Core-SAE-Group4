"""Génère docs/contrat-api-uml.pdf : contrat d'API (auth + projet A) et diagrammes UML.

Les tableaux du projet A sont lus directement dans docs/openapi-projet-A.yaml :
le PDF reste donc synchronisé avec le contrat. Les diagrammes sont en Mermaid,
rendus par Edge/Chrome en mode headless (aucune installation nécessaire).

Usage : python docs/build_contrat_pdf.py
"""
import collections
import collections.abc
import datetime
import html
import shutil
import subprocess
import sys
from pathlib import Path

# Compatibilité d'anciennes versions de PyYAML avec Python 3.10+
for _n in ("Hashable", "Mapping", "Sequence", "MutableMapping"):
    if not hasattr(collections, _n):
        setattr(collections, _n, getattr(collections.abc, _n))
import yaml  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "docs" / "openapi-projet-A.yaml"
OUT_HTML = ROOT / "docs" / "contrat-api-uml.html"
OUT_PDF = ROOT / "docs" / "contrat-api-uml.pdf"
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "msedge", "google-chrome", "chromium", "chromium-browser",
]

e = html.escape

# ---------------------------------------------------------------------------
# Contrat d'authentification du socle (H-003) — résumé
# ---------------------------------------------------------------------------
AUTH_ROUTES = [
    ("POST", "/auth/login", "Public", "Vérifie email + mot de passe, renvoie access_token (15 min) et refresh_token (7 jours)",
     "200, 401, 422"),
    ("POST", "/auth/refresh", "Public (refresh_token)", "Renouvelle le jeton d'accès", "200, 401"),
    ("POST", "/auth/logout", "Authentifié", "Révoque le refresh_token", "204, 401"),
    ("GET", "/users/me", "Authentifié", "Infos et rôles de l'utilisateur connecté", "200, 401"),
    ("GET", "/users", "ADMIN", "Liste des utilisateurs", "200, 401, 403"),
    ("POST", "/users", "ADMIN", "Créer un utilisateur", "201, 401, 403, 409, 422"),
    ("GET", "/users/{user_id}", "ADMIN", "Détail d'un utilisateur", "200, 401, 403, 404"),
    ("PUT", "/users/{user_id}", "ADMIN", "Modifier un utilisateur", "200, 401, 403, 404, 422"),
    ("DELETE", "/users/{user_id}", "ADMIN", "Supprimer (ou désactiver) un utilisateur", "204, 401, 403, 404"),
    ("PUT", "/users/{user_id}/roles", "ADMIN", "Remplacer les rôles d'un utilisateur", "200, 401, 403, 404, 422"),
    ("GET", "/roles", "ADMIN, MANAGER", "Liste des rôles (ADMIN, MANAGER, TEACHER, STUDENT)", "200, 401, 403"),
]

# ---------------------------------------------------------------------------
# Diagrammes UML (Mermaid)
# ---------------------------------------------------------------------------
DIAGRAMS = [
    ("Diagramme de cas d'utilisation",
     "Acteurs humains et système externe (projet B) ; chaque cas correspond à une ou plusieurs routes.",
     """
flowchart LR
    ADMIN["Administrateur"]
    MANAGER["Gestionnaire de scolarité"]
    TEACHER["Enseignant"]
    B["Projet B (emplois du temps)"]

    subgraph SYS["Application - Répartition des services"]
        UC1(["Gérer les utilisateurs et rôles"])
        UC2(["Gérer les départements"])
        UC3(["Gérer les profils et quotas enseignants"])
        UC4(["Saisir ses vœux"])
        UC5(["Accepter ou refuser les vœux"])
        UC6(["Affecter manuellement"])
        UC7(["Lancer l'algorithme de répartition"])
        UC8(["Consulter la couverture des UE"])
        UC9(["Valider la répartition"])
        UC10(["Annuler une validation"])
        UC11(["Consulter son bilan de service"])
        UC12(["Lire les affectations validées"])
    end

    ADMIN --- UC1
    ADMIN --- UC2
    ADMIN --- UC10
    MANAGER --- UC3
    MANAGER --- UC5
    MANAGER --- UC6
    MANAGER --- UC7
    MANAGER --- UC8
    MANAGER --- UC9
    TEACHER --- UC4
    TEACHER --- UC11
    B --- UC12
"""),
    ("Diagramme de classes (modèle de données du projet A)",
     "Tables du projet A (db/projet_a.sql) et tables du socle auxquelles elles se rattachent.",
     """
erDiagram
    departments ||--o{ programs : regroupe
    departments ||--o{ teacher_profiles : rattache
    users ||--o| teacher_profiles : "a un profil"
    programs ||--o{ subjects : contient
    semesters ||--o{ subjects : planifie
    academic_years ||--o{ semesters : decoupe
    academic_years ||--o{ groups : "groupes de l'année"
    subjects ||--o{ subject_volumes : "volumes CM/TD/TP"
    session_types ||--o{ subject_volumes : type
    users ||--o{ teacher_wishes : formule
    subject_volumes ||--o{ teacher_wishes : concerne
    users ||--o{ service_assignments : "est affecté"
    subject_volumes ||--o{ service_assignments : couvre
    groups |o--o{ service_assignments : "pour le groupe"
    assignment_runs |o--o{ service_assignments : produit
    academic_years ||--o{ assignment_runs : "exécutions"

    departments {
        int id PK
        varchar code UK
        varchar name
    }
    teacher_profiles {
        int user_id PK,FK
        int department_id FK
        varchar status "PR MCF PRAG PRCE ATER DOCTORANT VACATAIRE"
        numeric reference_hours "HETD, défaut 192"
        numeric max_extra_hours
        timestamptz updated_at
    }
    session_types {
        int id PK
        varchar code "CM TD TP EXAM"
        numeric hetd_coefficient "CM 1.5, TD 1, TP 1"
    }
    subject_volumes {
        int id PK
        int subject_id FK
        int session_type_id FK
        numeric planned_hours "par groupe"
    }
    teacher_wishes {
        int id PK
        int teacher_id FK
        int subject_volume_id FK
        numeric requested_hours
        smallint priority "1 fort, 3 faible"
        varchar status "PENDING ACCEPTED REJECTED"
    }
    service_assignments {
        int id PK
        int teacher_id FK
        int subject_volume_id FK
        int group_id FK "NULL pour un CM"
        numeric assigned_hours
        varchar status "DRAFT VALIDATED"
        varchar source "MANUAL ALGORITHM"
        int run_id FK
        int validated_by FK
        timestamptz validated_at
    }
    assignment_runs {
        int id PK
        int academic_year_id FK
        varchar algorithm "GREEDY MIN_COST_FLOW SIMULATED_ANNEALING"
        varchar algorithm_version
        jsonb params
        numeric score
        int duration_ms
        numeric uncovered_hours
        boolean dry_run
    }
"""),
    ("Diagramme d'états : affectation",
     "Seules les affectations DRAFT sont modifiables. La validation porte sur une année (et un département).",
     """
stateDiagram-v2
    [*] --> DRAFT : POST /assignments (MANUAL)
    [*] --> DRAFT : POST /assignments/generate (ALGORITHM)
    DRAFT --> DRAFT : PUT /assignments/id
    DRAFT --> [*] : DELETE /assignments/id
    DRAFT --> VALIDATED : POST /assignments/validate (toutes les heures couvertes)
    VALIDATED --> DRAFT : POST /assignments/unvalidate (ADMIN)
    VALIDATED --> VALIDATED : lu par le projet B
"""),
    ("Diagramme d'états : vœu",
     "Un vœu n'est modifiable ou supprimable par son auteur que tant qu'il est PENDING.",
     """
stateDiagram-v2
    [*] --> PENDING : POST /wishes (TEACHER)
    PENDING --> PENDING : PUT /wishes/id (auteur)
    PENDING --> [*] : DELETE /wishes/id (auteur)
    PENDING --> ACCEPTED : PUT /wishes/id/status (MANAGER)
    PENDING --> REJECTED : PUT /wishes/id/status (MANAGER)
"""),
    ("Diagramme de séquence : authentification",
     "Jeton d'accès court (15 min) et jeton de renouvellement révocable (7 jours).",
     """
sequenceDiagram
    actor U as Utilisateur
    participant F as Front
    participant A as API FastAPI
    participant D as PostgreSQL
    U->>F: email + mot de passe
    F->>A: POST /auth/login
    A->>D: SELECT users + user_roles
    alt identifiants invalides ou compte inactif
        A-->>F: 401
    else
        A-->>F: 200 access_token (15 min) + refresh_token (7 j)
    end
    F->>A: GET /assignments (Authorization Bearer)
    A-->>F: 200
    Note over F,A: le jeton d'accès expire
    F->>A: POST /auth/refresh
    A-->>F: 200 nouveau access_token
    U->>F: Déconnexion
    F->>A: POST /auth/logout
    A->>D: révoque le refresh_token
    A-->>F: 204
"""),
    ("Diagramme de séquence : affectation manuelle",
     "Dépassement du volume de l'UE : bloquant (409). Sur-service de l'enseignant : alerte non bloquante.",
     """
sequenceDiagram
    actor M as Gestionnaire
    participant F as Front
    participant A as API FastAPI
    participant D as PostgreSQL
    M->>F: choisit enseignant, volume, groupe, heures
    F->>A: POST /assignments (JWT)
    A->>A: vérifie le jeton et le rôle MANAGER
    alt rôle insuffisant
        A-->>F: 403
    end
    A->>D: BEGIN, verrouille le volume (SELECT FOR UPDATE)
    A->>D: heures restantes via v_subject_coverage
    alt heures demandées supérieures au restant
        A->>D: ROLLBACK
        A-->>F: 409 VOLUME_EXCEEDED
    else année déjà validée
        A-->>F: 409 YEAR_VALIDATED
    else
        A->>D: INSERT service_assignments (DRAFT, MANUAL)
        A->>D: INSERT audit_logs
        A->>D: COMMIT
        A->>D: bilan via v_teacher_service
        A-->>F: 201 + warnings (TEACHER_OVER_SERVICE si sur-service)
    end
"""),
    ("Diagramme de séquence : génération automatique",
     "Algorithme conçu par les humains, sans appel à un LLM. Chaque exécution est tracée (historique et métriques).",
     """
sequenceDiagram
    actor M as Gestionnaire
    participant A as API FastAPI
    participant G as Algorithme de répartition
    participant D as PostgreSQL
    M->>A: POST /assignments/generate (année, algorithme, params, dry_run)
    A->>D: lit volumes, groupes, vœux, profils, affectations MANUAL
    A->>G: problème (offre = enseignants, demande = volumes x groupes)
    G-->>A: proposition, score, heures non couvertes
    A->>D: INSERT assignment_runs (durée, score, version)
    alt dry_run = true
        A-->>M: 200 proposition (rien n'est écrit)
    else dry_run = false
        A->>D: DELETE affectations DRAFT ALGORITHM du périmètre
        A->>D: INSERT affectations DRAFT ALGORITHM (run_id)
        A-->>M: 200 proposition enregistrée
    end
"""),
    ("Diagramme de séquence : validation et lecture par le projet B",
     "La validation fige la répartition ; le projet B ne lit que les affectations VALIDATED.",
     """
sequenceDiagram
    actor M as Gestionnaire
    participant A as API projet A
    participant D as PostgreSQL
    participant B as Projet B
    M->>A: POST /assignments/validate (academic_year_id)
    A->>D: heures restantes via v_subject_coverage
    alt heures non couvertes
        A-->>M: 409 UNCOVERED_HOURS
    else
        A->>D: UPDATE DRAFT vers VALIDATED (validated_by, validated_at)
        A-->>M: 200 validated_count
    end
    B->>A: GET /assignments?status=VALIDATED
    A-->>B: 200 affectations (enseignant, volume, groupe, heures)
"""),
    ("Diagramme de déploiement",
     "L'application n'appelle jamais de LLM. L'orchestrateur agentique est un outil de développement, hors application.",
     """
flowchart LR
    subgraph POSTE["Poste utilisateur"]
        NAV["Navigateur"]
    end
    subgraph DOCKER["Docker Compose"]
        FRONT["frontend : React 19, Vite, TS, Tailwind 4 (5173)"]
        API["backend : FastAPI + psycopg3 (8000)"]
        DB[("db : PostgreSQL 16 (5432)")]
    end
    BPROJ["Projet B (emplois du temps)"]
    NAV --> FRONT
    FRONT -->|"HTTP JSON + JWT"| API
    API -->|"SQL"| DB
    BPROJ -->|"GET /assignments?status=VALIDATED"| API

    subgraph DEV["Outillage de développement (groupe agentique, hors application)"]
        CC["Claude Code : orchestrateur et sous-agents (poste du développeur)"]
        LLM["Modèle Claude (service en ligne)"]
        CC -->|"HTTPS"| LLM
    end
    CC -.->|"modifie le code"| API
"""),
]

# ---------------------------------------------------------------------------
# Lecture de la spec OpenAPI
# ---------------------------------------------------------------------------
def load_spec():
    return yaml.safe_load(SPEC.read_text(encoding="utf-8"))


def ref_name(ref: str) -> str:
    return ref.rsplit("/", 1)[-1]


def resolve(obj, spec):
    if isinstance(obj, dict) and "$ref" in obj:
        parts = obj["$ref"].lstrip("#/").split("/")
        node = spec
        for p in parts:
            node = node[p]
        return node
    return obj


def type_label(schema) -> str:
    if not schema:
        return ""
    if "$ref" in schema:
        return ref_name(schema["$ref"])
    if "oneOf" in schema:
        return " | ".join(type_label(s) for s in schema["oneOf"])
    if "allOf" in schema:
        return " + ".join(type_label(s) for s in schema["allOf"])
    t = schema.get("type", "object")
    if isinstance(t, list):
        t = " | ".join(x for x in t)
    if t == "array":
        return f"array&lt;{type_label(schema.get('items', {}))}&gt;"
    if "enum" in schema:
        return f"{t} : " + ", ".join(str(v) for v in schema["enum"])
    return t


def body_label(op) -> str:
    rb = op.get("requestBody")
    if not rb:
        return "—"
    schema = rb.get("content", {}).get("application/json", {}).get("schema", {})
    return type_label(schema)


def params_label(op, path_item, spec) -> str:
    params = [resolve(p, spec) for p in path_item.get("parameters", []) + op.get("parameters", [])]
    out = []
    for p in params:
        req = "*" if p.get("required") else ""
        out.append(f"<code>{e(p['name'])}{req}</code> <span class=dim>({p['in']})</span>")
    return "<br>".join(out) or "—"


def responses_label(op, spec) -> str:
    out = []
    for code, r in op.get("responses", {}).items():
        r = resolve(r, spec)
        cls = "ok" if str(code).startswith("2") else "ko"
        out.append(f"<span class='{cls}'>{code}</span>")
    return " ".join(out)


def merged_properties(schema, spec):
    """Propriétés et champs requis d'un schéma, en dépliant allOf."""
    props, required = {}, set()
    if "$ref" in schema:
        return merged_properties(resolve(schema, spec), spec)
    for sub in schema.get("allOf", []):
        p, r = merged_properties(sub, spec)
        props.update(p)
        required |= r
    props.update(schema.get("properties", {}))
    required |= set(schema.get("required", []))
    return props, required


# ---------------------------------------------------------------------------
# Rendu HTML
# ---------------------------------------------------------------------------
METHOD_ORDER = ["get", "post", "put", "delete"]


def render_api_tables(spec) -> str:
    by_tag = {}
    for path, item in spec["paths"].items():
        for m in METHOD_ORDER:
            if m in item:
                op = item[m]
                by_tag.setdefault(op.get("tags", ["Autres"])[0], []).append((m, path, op, item))
    out = []
    for tag in [t["name"] for t in spec.get("tags", [])]:
        ops = by_tag.get(tag, [])
        if not ops:
            continue
        out.append(f"<h3>{e(tag)}</h3>")
        out.append("<table class=api><thead><tr><th>Méthode</th><th>Route</th><th>Rôles</th>"
                   "<th>Paramètres</th><th>Corps</th><th>Réponses</th></tr></thead><tbody>")
        for m, path, op, item in ops:
            roles = ", ".join(op.get("x-required-roles", []))
            desc = op.get("description", "").strip()
            desc_html = f"<div class=desc>{e(desc).replace(chr(10), '<br>')}</div>" if desc else ""
            out.append(
                f"<tr><td><span class='m m-{m}'>{m.upper()}</span></td>"
                f"<td><code>{e(path)}</code><div class=sum>{e(op.get('summary', ''))}</div>{desc_html}</td>"
                f"<td>{e(roles)}</td><td>{params_label(op, item, spec)}</td>"
                f"<td><code>{body_label(op)}</code></td><td>{responses_label(op, spec)}</td></tr>"
            )
        out.append("</tbody></table>")
    return "\n".join(out)


def render_schemas(spec) -> str:
    out = []
    for name, schema in spec["components"]["schemas"].items():
        props, required = merged_properties(schema, spec)
        if not props:
            out.append(f"<div class=schema><h4>{e(name)}</h4><p><code>{type_label(schema)}</code></p></div>")
            continue
        rows = "".join(
            f"<tr><td><code>{e(p)}</code>{'*' if p in required else ''}</td>"
            f"<td><code>{type_label(s)}</code></td><td>{e(str(s.get('description', '')))}</td></tr>"
            for p, s in props.items()
        )
        out.append(f"<div class=schema><h4>{e(name)}</h4><table class=sch><thead><tr><th>Champ</th><th>Type</th>"
                   f"<th>Description</th></tr></thead><tbody>{rows}</tbody></table></div>")
    return "\n".join(out)


def render_auth() -> str:
    rows = "".join(
        f"<tr><td><span class='m m-{m.lower()}'>{m}</span></td><td><code>{e(p)}</code></td><td>{e(r)}</td>"
        f"<td>{e(d)}</td><td>{e(c)}</td></tr>"
        for m, p, r, d, c in AUTH_ROUTES
    )
    return ("<table class=api><thead><tr><th>Méthode</th><th>Route</th><th>Rôles</th><th>Description</th>"
            f"<th>Réponses</th></tr></thead><tbody>{rows}</tbody></table>")


def render_diagrams() -> str:
    out = []
    for i, (title, caption, code) in enumerate(DIAGRAMS, 1):
        out.append(f"<section class=diagram><h3>{i}. {e(title)}</h3><p class=caption>{e(caption)}</p>"
                   f"<pre class=mermaid>{e(code.strip())}</pre></section>")
    return "\n".join(out)


CSS = """
@page { size: A4; margin: 16mm 14mm; }
:root { --ink:#1f2937; --dim:#6b7280; --line:#e5e7eb; --accent:#1e3a8a; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", Arial, sans-serif; color: var(--ink); font-size: 10pt; line-height: 1.45; margin: 0; background:#fff; }
h1 { font-size: 24pt; color: var(--accent); margin: 0 0 6pt; }
h2 { font-size: 15pt; color: var(--accent); border-bottom: 2px solid var(--accent); padding-bottom: 3pt; margin: 0 0 10pt; }
h3 { font-size: 12pt; margin: 14pt 0 6pt; }
h4 { font-size: 10.5pt; margin: 8pt 0 4pt; }
code { font-family: Consolas, monospace; font-size: 8.8pt; }
.cover { height: 250mm; display: flex; flex-direction: column; justify-content: center; }
.cover .sub { font-size: 13pt; color: var(--dim); margin-bottom: 24pt; }
.meta { border-collapse: collapse; font-size: 10.5pt; }
.meta td { padding: 4pt 14pt 4pt 0; }
.meta td:first-child { color: var(--dim); }
.status { display:inline-block; background:#fef3c7; color:#92400e; padding:2pt 8pt; border-radius:4pt; font-weight:600; }
.chapter { break-before: page; }
.toc li { margin: 3pt 0; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 10pt; }
th, td { border: 1px solid var(--line); padding: 4pt 5pt; vertical-align: top; text-align: left; }
th { background: #f3f4f6; font-size: 9pt; }
table.api td { font-size: 8.8pt; }
tr { break-inside: avoid; }
.sum { font-weight: 600; margin-top: 2pt; }
.desc { color: var(--dim); font-size: 8.3pt; margin-top: 2pt; }
.dim { color: var(--dim); }
.m { display:inline-block; min-width: 42pt; text-align:center; font-weight:700; font-size: 8pt; padding: 1pt 4pt; border-radius: 3pt; color:#fff; }
.m-get { background:#047857; } .m-post { background:#1d4ed8; } .m-put { background:#b45309; } .m-delete { background:#b91c1c; }
.ok { color:#047857; font-weight:600; } .ko { color:#b91c1c; }
.diagram { break-inside: avoid; margin-bottom: 14pt; }
.caption { color: var(--dim); margin: 0 0 6pt; }
pre.mermaid { text-align: center; margin: 0; }
pre.mermaid svg { max-width: 100%; height: auto; max-height: 225mm; }
.schema { break-inside: avoid; }
table.sch td:first-child { width: 28%; } table.sch td:nth-child(2) { width: 32%; }
ul { margin: 4pt 0; }
"""


def build_html(spec) -> str:
    info = spec["info"]
    n_paths = len(spec["paths"])
    n_ops = sum(1 for p in spec["paths"].values() for m in p if m in METHOD_ORDER)
    today = datetime.date.today().strftime("%d/%m/%Y")
    errors = spec["components"]["schemas"]["Error"]["properties"]["code"].get("examples", [])
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><title>Contrat API et UML - Projet A</title>
<style>{CSS}</style>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
</head><body>

<section class=cover>
  <h1>Contrat d'API et diagrammes UML</h1>
  <div class=sub>Projet A — Répartition des services d'enseignement</div>
  <table class=meta>
    <tr><td>Formation</td><td>M2 DFS &amp; DE — Università di Corsica</td></tr>
    <tr><td>Groupe</td><td>Groupe 4 (agentique, projet A)</td></tr>
    <tr><td>Référent data (DE)</td><td>Mhand</td></tr>
    <tr><td>Référent API (DFS)</td><td>Touil</td></tr>
    <tr><td>Version du contrat</td><td>{e(str(info['version']))} — {n_paths} chemins, {n_ops} opérations</td></tr>
    <tr><td>Date</td><td>{today}</td></tr>
    <tr><td>Statut</td><td><span class=status>PROPOSÉ — à valider avec le groupe 1</span></td></tr>
    <tr><td>Sources</td><td><code>docs/openapi-projet-A.yaml</code>, <code>db/projet_a.sql</code>, <code>CHANGELOG.md</code> (H-001 à H-005)</td></tr>
  </table>
</section>

<section class=chapter>
  <h2>Sommaire</h2>
  <ol class=toc>
    <li>Conventions</li>
    <li>Diagrammes UML (cas d'utilisation, classes, états, séquences, déploiement)</li>
    <li>Contrat d'authentification du socle (H-003)</li>
    <li>Contrat d'API du projet A (H-005)</li>
    <li>Schémas de données de l'API</li>
    <li>Codes d'erreur et questions ouvertes</li>
  </ol>
  <h2 style="margin-top:18pt">1. Conventions</h2>
  <ul>
    <li><b>Authentification</b> : JWT dans l'en-tête <code>Authorization: Bearer &lt;jeton&gt;</code>.</li>
    <li><b>Rôles</b> : ADMIN, MANAGER, TEACHER, STUDENT. « (soi) » = l'utilisateur n'accède qu'à ses propres données.</li>
    <li><b>Heures</b> : décimales, en heures réelles. Les HETD sont calculées par l'API (CM × 1,5 ; TD × 1 ; TP × 1).</li>
    <li><b>Cycle de vie</b> : une affectation est DRAFT puis VALIDATED ; seules les DRAFT sont modifiables.</li>
    <li><b>Règles métier</b> : dépassement du volume d'une UE = bloquant (409) ; sur-service d'un enseignant = alerte non bloquante.</li>
    <li><b>Traçabilité</b> : toute écriture sur une affectation est enregistrée dans <code>audit_logs</code>.</li>
    <li><b>Algorithme</b> : conçu par les humains ; l'application n'appelle jamais de LLM.</li>
    <li>Dans les tableaux, <code>*</code> = paramètre ou champ obligatoire.</li>
  </ul>
</section>

<section class=chapter>
  <h2>2. Diagrammes UML</h2>
  {render_diagrams()}
</section>

<section class=chapter>
  <h2>3. Contrat d'authentification du socle (H-003)</h2>
  <p>Commun aux 4 groupes. Jeton d'accès valable 15 minutes, jeton de renouvellement valable 7 jours et révocable.</p>
  {render_auth()}
</section>

<section class=chapter>
  <h2>4. Contrat d'API du projet A (H-005)</h2>
  {render_api_tables(spec)}
</section>

<section class=chapter>
  <h2>5. Schémas de données de l'API</h2>
  {render_schemas(spec)}
</section>

<section class=chapter>
  <h2>6. Codes d'erreur et questions ouvertes</h2>
  <table><thead><tr><th>HTTP</th><th>Signification</th></tr></thead><tbody>
    <tr><td>400</td><td>Requête mal formée</td></tr>
    <tr><td>401</td><td>Jeton absent, invalide ou expiré</td></tr>
    <tr><td>403</td><td>Rôle insuffisant ou accès aux données d'un autre utilisateur</td></tr>
    <tr><td>404</td><td>Ressource introuvable</td></tr>
    <tr><td>409</td><td>Conflit avec une règle métier</td></tr>
    <tr><td>422</td><td>Données invalides</td></tr>
  </tbody></table>
  <p>Codes métier stables (champ <code>code</code> du corps d'erreur), utilisés par les tests communs :
  {", ".join(f"<code>{e(c)}</code>" for c in errors)}, et l'avertissement <code>TEACHER_OVER_SERVICE</code>.</p>
  <h3>Questions ouvertes (à trancher avec le groupe 1)</h3>
  <ul>
    <li>Peut-on valider une année s'il reste des heures non couvertes (409 ou simple avertissement) ?</li>
    <li>Les vœux portent-ils sur l'UE entière ou sur un volume (CM/TD/TP) ? Proposition : sur un volume.</li>
    <li>Faut-il une date limite de saisie des vœux (<code>academic_years.wish_deadline</code>) ?</li>
    <li>Un TD/TP se répète-t-il pour chaque groupe du même type ? (hypothèse de <code>v_subject_coverage</code>)</li>
    <li>Le projet B lit-il <code>GET /assignments?status=VALIDATED</code> ?</li>
  </ul>
</section>

<script>
  mermaid.initialize({{ startOnLoad: false, theme: "neutral", securityLevel: "loose",
    flowchart: {{ useMaxWidth: true }}, sequence: {{ useMaxWidth: true }}, er: {{ useMaxWidth: true }} }});
  mermaid.run().then(() => document.body.setAttribute("data-rendered", "1"))
               .catch(err => {{ document.body.setAttribute("data-rendered", "error"); console.error(err); }});
</script>
</body></html>"""


def find_browser() -> str:
    for b in BROWSERS:
        if Path(b).exists() or shutil.which(b):
            return b
    sys.exit("Aucun navigateur Edge/Chrome trouvé pour l'export PDF.")


def main():
    spec = load_spec()
    OUT_HTML.write_text(build_html(spec), encoding="utf-8")
    print(f"HTML : {OUT_HTML}")
    browser = find_browser()
    subprocess.run([
        browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
        "--virtual-time-budget=20000", "--run-all-compositor-stages-before-draw",
        f"--print-to-pdf={OUT_PDF}", OUT_HTML.as_uri(),
    ], check=True, capture_output=True, timeout=180)
    print(f"PDF  : {OUT_PDF}")


if __name__ == "__main__":
    main()
