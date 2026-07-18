from fastapi import FastAPI
from pydantic import BaseModel
from src.agents.supervisor import supervisor

app = FastAPI(title="HDB Analytics Agent")

class QueryRequest(BaseModel):
    question: str

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/query")
async def query(req: QueryRequest):
    result = supervisor.execute(req.question)
    return result

@app.get("/evaluate")
async def evaluate():
    from src.agents.evaluator import Evaluator
    evaluator = Evaluator()
    report = evaluator.evaluate_all()
    return {
        "accuracy": f"{report['accuracy']:.2%}",
        "hallucination_rate": f"{report['hallucination_rate']:.2%}",
        "total_qa_pairs": report["total"],
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
