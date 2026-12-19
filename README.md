# WebFetch AI

**Agent intelligent de recherche sur Internet** — recherche des informations sur le web, analyse plusieurs sources, vérifie ses propres résultats, et produit un rapport structuré et sourcé.

Projet réalisé dans le cadre du module *IA avancée* (Projet 6 : *Agent intelligent de recherche sur Internet*).

## 1. Description et objectifs

Poser une question déclenche un agent multi-étapes qui :

1. **Planifie** — décompose les questions complexes en sous-questions (si besoin).
2. **Recherche** — interroge le web (Tavily) sur la question et ses sous-questions, dédoublonne les sources.
3. **Rédige** — synthétise un rapport structuré en français, avec citations `[S1]`, `[S2]`...
4. **Vérifie** — deux contrôles indépendants évaluent le rapport : un second passage du LLM (affirmations non soutenues, citations incorrectes, confusions entre sources) **et** un contrôle déterministe des chiffres cités (voir §2).
5. **Corrige** — si l'un des deux contrôles échoue, le rapport est réécrit en tenant compte des problèmes signalés (jusqu'à 2 corrections), avant d'être présenté comme définitif.

L'objectif : produire des rapports de recherche fiables, où chaque affirmation peut être retracée à une source, et où une supervision automatique (pas seulement un second avis du même type de modèle) réduit le risque d'erreurs factuelles.

## 2. Architecture et technologies

```
[Frontend React] --HTTP--> [Backend FastAPI] --> [LangGraph : planner -> recherche -> rédaction -> vérification]
                                                         |              |            |
                                                      Groq (LLM)    Tavily (web)   Groq (LLM)
```

| Composant | Technologie | Rôle |
|---|---|---|
| Orchestration de l'agent | **LangGraph** | Machine à états : planificateur → recherche → rédacteur → vérificateur, avec boucle de correction conditionnelle |
| Intégration LLM | **LangChain** (`langchain-groq`) | Wrapper `ChatGroq`, sorties structurées (`with_structured_output`) pour le plan et la vérification |
| LLM | **Groq API** (`openai/gpt-oss-20b`) | Génération du plan, rédaction du rapport, vérification |
| Outil de recherche | **Tavily** (`langchain-tavily`) | Recherche web multi-requêtes |
| Fiabilité réseau | **Tenacity** | Retry/backoff sur les erreurs transitoires uniquement (Groq et Tavily), jamais sur une clé invalide |
| **Supervision d'exactitude (déterministe)** | `fact_guard.py` | Vérifie que chaque pourcentage cité dans le rapport apparaît réellement dans au moins une source — détecte les statistiques inventées qu'un second LLM pourrait valider par erreur |
| **Observabilité** | **Langfuse** (optionnel) | Trace chaque nœud LangGraph (latence, entrées/sorties) ; inactif sans clé configurée, aucune dépendance bloquante |
| Backend | **FastAPI** | Expose `/ask` (et `/health`) |
| Frontend | **React + TypeScript + Vite** | Interface "carnet de recherche" (CSS pur, sans framework UI) |
| Rendu du rapport | `marked` + `DOMPurify` | Rendu Markdown sécurisé (le contenu web récupéré n'est jamais injecté comme HTML de confiance) |
| Tests | **pytest** | 30 tests unitaires et d'intégration (API mockée, routage, planificateur, vérification, supervision numérique) |
| CI | **GitHub Actions** | Tests backend + lint/build frontend à chaque push |

### Pourquoi deux contrôles de vérification séparés ?

Le rédacteur et le vérificateur LLM sont deux appels distincts avec des instructions différentes : le vérificateur ne voit que le rapport final et les sources, et doit juger s'il existe une affirmation non soutenue. Mais un LLM qui évalue la sortie d'un autre LLM peut être trompé par une statistique inventée qui *a l'air* plausible. `fact_guard.py` ajoute un second contrôle, non négociable : il extrait chaque pourcentage cité dans le rapport et vérifie, par simple correspondance textuelle, qu'il apparaît effectivement dans au moins une source récupérée. Un chiffre absent des sources invalide le rapport, **même si le LLM vérificateur l'a approuvé**.

**Bug réel trouvé et corrigé pendant le développement** : la vérification LLM échouait systématiquement sur certains rapports longs avec l'erreur Groq *"Tool choice is required, but model did not call a tool"*. La cause : `ChatGroq.with_structured_output()` utilise par défaut le mode *tool-calling forcé* (`method="function_calling"`), que le modèle n'invoquait pas de façon fiable sur des réponses longues. Passer explicitement à `method="json_schema"` (mode de sortie structurée natif de Groq) a résolu le problème — reproduit, corrigé, et verrouillé par un test de non-régression (`test_invoke_structured_uses_json_schema_mode`).

## 3. Installation et exécution

### Prérequis
- Python 3.11+
- Node.js 18+
- Une clé API [Groq](https://console.groq.com) et une clé [Tavily](https://tavily.com) (offres gratuites disponibles)

### Backend

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
```

Copier `.env.example` vers `.env` et renseigner les clés :

```dotenv
GROQ_API_KEY=ta_cle_groq
GROQ_MODEL=openai/gpt-oss-20b
TAVILY_API_KEY=ta_cle_tavily
```

`LANGFUSE_PUBLIC_KEY`/`LANGFUSE_SECRET_KEY` sont optionnelles (voir `.env.example`) : laissées vides, aucune trace n'est envoyée nulle part.

Lancer le serveur :

```bash
cd backend
python -m uvicorn api:app --reload --port 8020
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Ouvrir `http://localhost:5173` (ou le port affiché). Le serveur de développement redirige automatiquement `/api/*` vers le backend sur le port 8020.

### Tests

```bash
pip install pytest httpx
pytest tests/ -v
```

## 4. Exemple d'utilisation

1. Poser une question, par exemple : *"Quels sont les derniers modèles de langage sortis en 2026 ?"*
2. L'agent recherche sur le web, rédige un rapport structuré avec tableaux et citations, puis l'évalue automatiquement.
3. Le rapport final affiche : les sources utilisées, le nombre de corrections effectuées, le statut de vérification (validé / problèmes signalés), et permet de copier ou d'exporter le rapport en Markdown.

## 5. Captures d'écran

**Accueil**

![Accueil](screenshot_accueil.png)

**Résultat d'une recherche (extrait)**

![Résultat](screenshot_resultat.png)

Le rapport complet généré pour cette question inclut une analyse croisée des sources (tableau de divergences entre sources), une synthèse chronologique, et des recommandations — voir `screenshot_resultat_complet.png` pour le rapport entier.

## 6. Preuves de fiabilité concrètes (pas des affirmations)

Chaque point ci-dessous est reproductible avec `pytest tests/ -v` (30/30 verts) — aucun n'est une promesse non vérifiée.

**a) `fact_guard.py` détecte réellement la réutilisation frauduleuse d'un chiffre.**
Scénario testé (`test_reused_value_for_an_unrelated_claim_is_caught`) : un rapport cite "20 %" pour un premier fait réellement sourcé, puis réutilise le même "20 %" pour un second fait totalement différent et non sourcé. Une première version du contrôle (qui vérifiait juste "ce chiffre existe-t-il quelque part dans une source") laissait passer les deux. La version actuelle compare le contexte lexical autour de chaque occurrence et ne valide que la première : `checked_claims == 2, issues == 1`.

**b) Un vrai bug a été trouvé, reproduit, corrigé, puis verrouillé par un test.**
La vérification LLM échouait avec l'erreur Groq *"Tool choice is required, but model did not call a tool"*. Cause identifiée : `ChatGroq.with_structured_output()` utilise par défaut le mode tool-calling forcé, que le modèle n'honore pas toujours sur un prompt long. Corrigé en passant à `method="json_schema"`. Reproduit deux fois avant le correctif, confirmé deux fois après, et `test_invoke_structured_uses_json_schema_mode` empêche toute régression silencieuse si quelqu'un retire ce paramètre plus tard.

**c) Le contrôle numérique a été calibré sur de vrais rapports générés, pas seulement sur des exemples inventés.**
Testé en conditions réelles contre un rapport Groq authentique sur l'adoption de l'IA générative (6 à 11 pourcentages cités selon les runs) : la première version du contrôle a produit un faux positif sur une phrase qui *reformulait* un chiffre déjà validé ailleurs dans le même rapport, plutôt que d'inventer un fait. Compromis assumé et documenté dans le code (`fact_guard.py`, fonction `_claims_with_context`) : élargir le contexte réglait ce faux positif mais rouvrait exactement la faille du point (a). Le code garde donc la version la plus stricte des deux, au prix d'un signal "non validé" occasionnel sur une reformulation honnête plutôt que du risque inverse (laisser passer une fabrication). Documenté par un test dédié (`test_same_fact_restated_in_a_sentence_without_anchor_words`) qui encode explicitement ce compromis au lieu de le cacher.

**d) La CI est verte sur GitHub, pas seulement en local.**
Deux échecs réels de CI ont été corrigés avant d'y arriver : un conflit de versions de dépendances qui ne se reproduisait qu'avec un environnement vierge (figé via `pip freeze` depuis un environnement confirmé fonctionnel), et 4 tests qui passaient en local uniquement parce que ma machine avait une vraie clé Groq dans `.env` — corrigés en isolant complètement la construction du client LLM dans les tests concernés.

## 7. Limites connues

- Le contrôle déterministe (`fact_guard.py`) ne vérifie que les **pourcentages** cités (symbole `%` ou "pour cent" en chiffres) — un nombre absolu inventé (ex. "1,2 milliard d'utilisateurs") ou un pourcentage entièrement écrit en lettres ("soixante-dix pour cent") n'est pas détecté par ce contrôle ; seul le vérificateur LLM peut alors le signaler.
- Comme expliqué au §6c, une reformulation honnête d'un chiffre déjà validé peut occasionnellement déclencher une correction inutile — compromis délibéré en faveur de la détection de fabrication plutôt que du silence.
- Dépend de la disponibilité et des quotas des API Groq et Tavily.
- Pas de persistance : l'historique des recherches est conservé uniquement côté navigateur, pour la session en cours.
- Pas d'authentification ni de limitation de débit sur l'API — acceptable pour un usage local/démo, à ajouter avant toute exposition publique. Une limite de longueur de question (2000 caractères) borne au moins le coût d'une seule requête.
