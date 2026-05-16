import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from agent import run_agent

# Load environment variables
load_dotenv()

app = FastAPI(title="GitHub Dev Card API")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure static directories exist
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
CARDS_DIR = os.path.join(STATIC_DIR, "cards")
os.makedirs(CARDS_DIR, exist_ok=True)

# Mount static files to serve the generated cards
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

class GenerateRequest(BaseModel):
    username: str

@app.post("/generate")
async def generate_dev_card(request: GenerateRequest):
    """
    Triggers the ADK agent to generate and save a GitHub dev card.
    """
    username = request.username
    try:
        # Run the agent orchestrator
        result_text = await run_agent(username)
        
        # Construct the expected URL
        card_url = f"/static/cards/{username}.html"
        
        # Verify the file was actually created by the agent
        file_path = os.path.join(CARDS_DIR, f"{username}.html")
        if not os.path.exists(file_path):
            return {
                "username": username,
                "agent_response": result_text,
                "card_url": None,
                "status": "partial_success"
            }

        return {
            "username": username,
            "card_url": card_url,
            "status": "success"
        }
    except Exception as e:
        print(f"Error generating card: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Cloud Run health check endpoint."""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
