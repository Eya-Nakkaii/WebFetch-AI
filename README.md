# WebFetch AI

**Agent intelligent de recherche sur Internet** — recherche des informations sur le web, analyse plusieurs sources, vérifie ses propres résultats, et produit un rapport structuré et sourcé.

Projet réalisé dans le cadre du module *IA avancée* (Projet 6 : *Agent intelligent de recherche sur Internet*).

## 1. Description et objectifs

Poser une question déclenche un agent multi-étapes qui :

1. **Planifie** — décompose les questions complexes en sous-questions (si besoin).
2. **Recherche** — interroge le web (Tavily) sur la question et ses sous-questions, dédoublonne les sources.
3. **Rédige** — synthétise un rapport structuré en français, avec citations `[S1]`, `[S2]`...
4. **Vérifie** — un second passage du LLM évalue le rapport par rapport aux sources (affirmations non soutenues, citations incorrectes, confusions entre sources).
5. **Corrige** — si la vérification échoue, le rapport est réécrit en tenant compte des problèmes signalés (jusqu'à 2 corrections), avant d'être présenté comme définitif.

L'objectif : produire des rapports de recherche fiables, où chaque affirmation peut être retracée à une source, et où une étape de vérification automatique réduit le risque d'erreurs factuelles plutôt que de faire confiance aveuglément à la première réponse du modèle.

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
| Fiabilité réseau | **Tenacity** | Retry/backoff sur les erreurs transitoires uniquement (jamais sur une clé invalide) |
| Backend | **FastAPI** | Expose `/ask` (et `/health`) |
| Frontend | **React + TypeScript + Vite** | Interface "carnet de recherche" (CSS pur, sans framework UI) |
| Rendu du rapport | `marked` + `DOMPurify` | Rendu Markdown sécurisé (le contenu web récupéré n'est jamais injecté comme HTML de confiance) |
| Tests | **pytest** | Tests unitaires et d'intégration (API mockée, logique de routage et de vérification) |

### Pourquoi une étape de vérification séparée ?

Le rédacteur et le vérificateur sont deux appels LLM distincts avec des instructions différentes. Le vérificateur ne voit que le rapport final et les sources, et doit juger s'il existe une affirmation non soutenue — ce qui l'oblige à comparer plutôt qu'à simplement "faire confiance" au premier texte généré. Si la vérification échoue deux fois de suite (schéma de sortie trop complexe pour le modèle sur un rapport très long), le pipeline le signale honnêtement au lieu d'inventer un faux verdict de validation.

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

## 6. Limites connues

- La vérification peut occasionnellement échouer sur des rapports très longs et complexes (sortie structurée refusée par le modèle) ; le pipeline le signale alors clairement au lieu de masquer l'échec, et le rapport reste néanmoins disponible.
- Dépend de la disponibilité et des quotas des API Groq et Tavily.
- Pas de persistance : l'historique des recherches est conservé uniquement côté navigateur, pour la session en cours.
