# WebFetch AI

**Agent intelligent de recherche sur Internet** qui cherche sur le web, analyse plusieurs sources, vérifie lui-même la fiabilité de sa réponse, et produit un rapport structuré et sourcé.

---

## 1. Contexte du projet

Ce projet est réalisé dans le cadre du module **IA avancée**, parmi la liste de projets proposés.

**Projet choisi : Projet 6 — Agent intelligent de recherche sur Internet**

> *"Créer un agent capable de rechercher des informations, analyser plusieurs sources, vérifier les résultats et produire un rapport."*
> Technologies demandées : **LangGraph, LangChain, outils de recherche, LLM.**

Ce sujet a été choisi parce qu'il correspond exactement à un problème concret et actuel de l'IA appliquée : un simple appel à un LLM ne garantit ni la fraîcheur de l'information (les modèles ont une date de coupure), ni son exactitude (un LLM peut inventer des chiffres avec assurance). L'objectif ici n'était pas de construire "un chatbot de plus", mais un agent qui :

- va chercher l'information là où elle existe réellement (le web, via Tavily),
- compare plusieurs sources avant de conclure,
- **se vérifie lui-même** avant de rendre sa réponse définitive, avec deux mécanismes différents (voir §5),
- et le dit honnêtement quand il n'est pas sûr, plutôt que d'inventer une validation de façade.

## 2. Architecture

```
                 ┌─────────────────────┐        HTTP         ┌──────────────────────┐
                 │  Frontend React/TS  │ ──────────────────▶ │   Backend FastAPI     │
                 │  (interface carnet) │ ◀────────────────── │   endpoint /ask        │
                 └─────────────────────┘                     └──────────┬────────────┘
                                                                          │
                                                                          ▼
                                                        ┌──────────────────────────────┐
                                                        │   Agent LangGraph             │
                                                        │                               │
                                                        │  Planner → Recherche → Writer │
                                                        │              ↓          ↓     │
                                                        │           Tavily      Groq    │
                                                        │                          ↓     │
                                                        │                       Critic   │
                                                        │                          ↓     │
                                                        │              (corrige si besoin)│
                                                        └──────────────────────────────┘
```

| Couche | Technologie | Rôle |
|---|---|---|
| Orchestration | **LangGraph** | Machine à états qui enchaîne les 4 étapes de l'agent, avec une boucle de correction conditionnelle |
| Intégration LLM et outils | **LangChain** (`langchain-core`, `langchain-groq`, `langchain-tavily`) | Standardise les appels au LLM (messages, sorties structurées) et à l'outil de recherche |
| LLM | **Groq API** (`openai/gpt-oss-20b`) | Génère le plan, rédige le rapport, vérifie le rapport |
| Outil de recherche | **Tavily** | Recherche web, plusieurs requêtes par question |
| Supervision déterministe | `fact_guard.py` (code maison) | Vérifie par calcul, pas par IA, que chaque pourcentage cité existe réellement dans une source |
| Fiabilité réseau | **Tenacity** | Retry automatique sur les pannes réseau transitoires uniquement |
| Backend | **FastAPI** | Expose l'API (`/ask`, `/health`) |
| Frontend | **React + TypeScript + Vite** | Interface "carnet de recherche" avec mascotte, sans framework UI générique |
| Tests | **pytest** | 30 tests automatisés |
| CI | **GitHub Actions** | Tests + build exécutés automatiquement à chaque envoi sur GitHub |

## 3. Fonctionnement — ce qui se passe quand on pose une question

Une question envoyée à `/ask` traverse 4 étapes dans l'ordre, avec une possibilité de boucle :

1. **Planificateur (`planner_node`)** — si la question est complexe (ex. "compare...", "analyse..."), elle est découpée en sous-questions par le LLM. Si elle est simple, cette étape est ignorée pour ne pas gaspiller un appel inutile.

2. **Recherche (`search_node`)** — la question originale et ses éventuelles sous-questions sont envoyées à Tavily. Les résultats de toutes les requêtes sont fusionnés et dédoublonnés par URL.

3. **Rédaction (`writer_node`)** — le LLM rédige un rapport structuré en français à partir **uniquement** des sources trouvées, avec des citations `[S1]`, `[S2]`... Il lui est explicitement interdit d'inventer un fait absent des sources.

4. **Vérification (`critic_node`)** — **deux contrôles indépendants** évaluent le rapport :
   - un second appel LLM, qui rejoue le rôle de relecteur critique,
   - un contrôle numérique déterministe (`fact_guard.py`) qui ne fait aucune confiance au jugement du LLM.

   Si **l'un des deux** échoue, le rapport repart en étape 3 avec les problèmes signalés, pour correction — jusqu'à 2 fois. Si après 2 corrections le problème persiste, le rapport final est quand même renvoyé, mais avec le statut de vérification marqué comme non validé, **jamais maquillé en succès**.

## 4. Installation et exécution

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

Ouvrir l'adresse affichée (`http://localhost:5173` ou similaire). Le serveur de développement redirige automatiquement `/api/*` vers le backend sur le port 8020.

### Tests

```bash
pip install pytest httpx
pytest tests/ -v
```

## 5. Captures d'écran — fonctionnement réel

### a) Page d'accueil

Interface volontairement minimale : une question, un bouton, pas de menu technique.

![Accueil](screenshot_accueil.png)

### b) Résultat d'une recherche réelle

Question posée : *"Quel pourcentage des entreprises françaises utilisent déjà l'IA générative en 2026 ?"*

L'agent a cherché sur le web, trouvé 3 sources, et produit un rapport structuré en tableau avec citations — **sans aucune intervention humaine** entre la question et la réponse.

![Résultat de recherche](screenshot_resultat.png)

### c) Preuve de vérification — pas juste un badge décoratif

En bas du même rapport : le statut de vérification réel renvoyé par l'agent, avec le détail des sources effectivement utilisées (cliquables, avec leur contenu brut affiché pour audit).

![Vérification et sources](screenshot_fiabilite.png)

Sur cet exemple : **12 chiffres cités ont été contrôlés un par un** contre les sources récupérées, le rapport a été **validé** (score 1.00/1), et les 3 sources réelles sont listées avec leurs URL. Rien de tout cela n'est simulé — c'est le résultat exact de l'exécution capturée.

## 6. Fiabilité — preuves concrètes, pas des affirmations

C'est le cœur de ce qui différencie cet agent d'un simple "appel LLM + affichage". Chaque point ci-dessous est reproductible avec `pytest tests/ -v` (**30/30 tests verts**).

### a) Deux contrôles de vérification indépendants, pas un seul

Le rédacteur et le vérificateur LLM utilisent le même type de modèle — un LLM qui évalue un autre LLM peut être trompé par une statistique inventée mais plausible. `fact_guard.py` ajoute un contrôle qui **ne dépend d'aucune IA** : il extrait chaque pourcentage cité dans le rapport et vérifie, par comparaison de texte, qu'il apparaît réellement dans une source, **avec un contexte cohérent** (pas juste le chiffre isolé — voir point suivant).

### b) Un vrai bug de sécurité du contrôle a été trouvé et corrigé

Première version du contrôle : il vérifiait seulement "ce chiffre existe-t-il quelque part dans une source". Test de résistance (`test_reused_value_for_an_unrelated_claim_is_caught`) : un rapport cite "20 %" pour un fait réel et sourcé, puis réutilise le même "20 %" pour un **second fait totalement différent et non sourcé**. La première version laissait passer les deux. Corrigé en comparant aussi le contexte autour du chiffre (quels mots l'entourent), pas seulement sa valeur brute.

### c) Le contrôle a été calibré sur un vrai rapport généré, pas sur des exemples inventés

Testé contre un rapport réellement généré par Groq (celui de la capture §5c). Une version intermédiaire du correctif ci-dessus a produit un faux positif sur une phrase qui *reformulait* un chiffre déjà validé ailleurs dans le même rapport. Plutôt que de cacher ce compromis, il est documenté directement dans le code (`fact_guard.py`) et encodé comme test explicite (`test_same_fact_restated_in_a_sentence_without_anchor_words`) : la version retenue préfère occasionnellement signaler une reformulation honnête que de laisser passer une fabrication.

### d) Un vrai bug d'intégration a été trouvé, reproduit et corrigé

La vérification LLM échouait systématiquement sur certains rapports avec l'erreur Groq *"Tool choice is required, but model did not call a tool"*. Cause identifiée : `ChatGroq.with_structured_output()` force par défaut un mode d'appel d'outil que le modèle n'honore pas toujours sur un prompt long. Corrigé en passant au mode `json_schema` natif de Groq, reproduit et corrigé, puis verrouillé par un test de non-régression.

### e) La CI est verte sur GitHub, pas seulement "ça marche chez moi"

Deux échecs réels de CI ont été rencontrés et corrigés avant d'y arriver : un conflit de versions de dépendances qui ne se reproduisait que dans un environnement vierge, et des tests qui passaient en local uniquement parce que la machine de développement avait une vraie clé API dans son `.env` — invisibles tant que le code n'avait pas été testé dans les conditions exactes de la CI (sans aucune clé).

## 7. Limites connues

- Le contrôle déterministe ne vérifie que les **pourcentages** — un nombre absolu inventé (ex. "1,2 milliard d'utilisateurs") n'est pas couvert par ce contrôle, seul le vérificateur LLM peut alors le signaler.
- Comme expliqué au §6c, une reformulation honnête d'un chiffre déjà validé peut occasionnellement déclencher une correction inutile — compromis assumé en faveur de la détection de fabrication.
- Dépend de la disponibilité et des quotas des API Groq et Tavily.
- Pas de persistance : l'historique des recherches est conservé uniquement côté navigateur, pour la session en cours.
- Pas d'authentification ni de limitation de débit sur l'API — acceptable pour un usage local/démo, à ajouter avant toute exposition publique. Une limite de longueur de question (2000 caractères) borne au moins le coût d'une seule requête.

## 8. Perspectives

Pistes d'amélioration identifiées mais hors du périmètre de ce projet :

- **Étendre le contrôle numérique** aux nombres absolus et aux dates, pas seulement aux pourcentages.
- **Mémoire inter-sessions** : actuellement l'historique des recherches disparaît à la fermeture du navigateur ; une persistance légère (ex. base de données locale) permettrait de retrouver ses recherches passées.
- **Authentification et limitation de débit** avant tout déploiement public, pour éviter qu'un usage non contrôlé n'épuise le quota des API.
- **Observabilité en production** : le projet intègre déjà un point d'ancrage Langfuse (`tracing.py`), prêt à l'emploi dès qu'une clé est configurée, pour analyser les coûts et les latences réelles une fois déployé.
- **Comparaison multi-modèles** : évaluer si un autre modèle Groq (ou un second fournisseur) améliore le taux de validation du rapport dès la première tentative, réduisant le nombre de corrections nécessaires.
