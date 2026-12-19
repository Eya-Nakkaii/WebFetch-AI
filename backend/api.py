from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import ALLOWED_ORIGINS, MAX_QUESTION_LENGTH
from graph import graph

app = FastAPI(
    title="WebFetch AI API",
    description="Internet research agent: multi-source web search, "
    "report writing and automated verification (LangGraph + LangChain + Groq + Tavily).",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class AskRequest(BaseModel):
    question: str = Field(max_length=MAX_QUESTION_LENGTH)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask")
def ask(request: AskRequest) -> dict:
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="La question est vide.")

    initial_state = {
        "question": request.question.strip(),
        "sub_questions": [],
        "sources": [],
        "draft_report": "",
        "final_report": "",
        "verification_status": "not_run",
        "verification_valid": None,
        "verification_score": None,
        "verification_issues": [],
        "numeric_checked_claims": 0,
        "numeric_issues": [],
        "revision_count": 0,
    }

    try:
        result = graph.invoke(initial_state, config={"recursion_limit": 20})
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"Agent en erreur : {error}") from error

    return result


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api:app", host="0.0.0.0", port=8020, reload=True)
