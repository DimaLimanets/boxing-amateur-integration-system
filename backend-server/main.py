from fastapi import FastAPI
from pydantic import BaseModel
import math

app = FastAPI(title="Boxing Alberta Integration API")

# Define what data a fighter profile MUST contain
class Fighter(BaseModel):
    id: str
    name: str
    wins: int
    losses: int
    draws: int
    weight_kg: float

# Root test route to make sure the server is alive
@app.get("/")
def read_root():
    return {"status": "Boxing API is online", "region": "Alberta, Canada"}

# A test matchmaking endpoint using our logarithmic efficiency formula
@app.post("/matchmake/calculate-score")
def calculate_matchmaker_score(fighter: Fighter):
    total_bouts = fighter.wins + fighter.losses + fighter.draws
    
    # Calculate the win/loss efficiency ratio safely
    if total_bouts == 0:
        ratio = 0.0
    else:
        ratio = (fighter.wins + (0.5 * fighter.draws)) / (total_bouts + 1)
    
    # Logarithmic curve factor to protect safety based on pure experience
    experience_factor = math.log(total_bouts + 1)
    
    # Final structured score (60% weight on ratio performance, 40% on experience)
    matchmaker_score = (0.6 * ratio) + (0.4 * experience_factor)
    
    return {
        "fighter_name": fighter.name,
        "total_bouts": total_bouts,
        "efficiency_ratio": round(ratio, 3),
        "experience_factor": round(experience_factor, 3),
        "final_matchmaker_score": round(matchmaker_score, 3)
    }
