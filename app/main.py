from fastapi import FastAPI
from pydantic import BaseModel
from agents import Orchestrator

app = FastAPI(title="GenAI Agentic Analysis API")

class CodeInput(BaseModel):
    content: str

class AnalysisOut(BaseModel):
    stack: list
    expert_reports: list

@app.post('/analyze', response_model=AnalysisOut)
def analyze(input_data: CodeInput):
    orchestrator = Orchestrator()
    results = orchestrator.run_analysis(input_data.content)
    return results

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
