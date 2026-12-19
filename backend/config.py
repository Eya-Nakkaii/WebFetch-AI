import os

from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

MAX_SUBQUESTIONS = 2
MAX_REVISIONS = 2
MAX_SOURCES_PER_QUERY = 3

# Nothing capped the size of a single /ask request body - an arbitrarily
# long question would be forwarded as-is into every Groq/Tavily call with
# no limit, a real cost/availability risk if this API is ever reachable
# publicly. 2000 characters is generously above any genuine research
# question (several paragraphs) while still bounding worst-case cost.
MAX_QUESTION_LENGTH = 2000

ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
