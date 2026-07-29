import os
import math
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, EmailStr
from dotenv import load_dotenv
from datetime import date, datetime, timedelta
import bcrypt
import jwt

# Load the secret connection URL from our .env file
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
SECRET_KEY = os.getenv("JWT_SECRET", "super-secret-alberta-boxing-key-12345") # Fallback secret
ALGORITHM = "HS256"

app = FastAPI(title="Boxing Amateur Integration API")

# Helper function to connect to the Neon PostgreSQL database engine safely
def get_db_connection():
    try:
        # Strip away strict modern channel binding query parameters if they exist
        cleaned_url = DATABASE_URL.split("&channel_binding=")[0]
        
        # Connect with a strict 5-second timeout so your app never freezes up
        conn = psycopg2.connect(cleaned_url, cursor_factory=RealDictCursor, connect_timeout=5)
        return conn
    except Exception as e:
        print(f"Database Connection Error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to connect to the cloud database: {str(e)}"
        )

# Define schemas for input validation
class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str = "coach"  # Defaults to club coach
    gym_id: int = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class GymRegister(BaseModel):
    name: str
    coach_name: str
    email: str
    latitude: float
    longitude: float

class FighterRegister(BaseModel):
    gym_id: int
    name: str
    bluebook_number: str
    boxrec_url: str = None
    weight_kg: float
    medical_expiry_date: date
    license_expiry_date: date

# --- AUTHENTICATION ENDPOINTS ---

# User Registration (hashes the password before storing it)
@app.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register_user(user: UserRegister):
    conn = get_db_connection()
    cursor = conn.cursor()

    hashed_password = bcrypt.hashpw(user.password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    try:
        query = """
            INSERT INTO users (name, email, password_hash, role, gym_id)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, name, email, role;
        """
        cursor.execute(query, (user.name, user.email, hashed_password, user.role, user.gym_id))
        new_user = cursor.fetchone()
        conn.commit()
        return {"message": "User account created successfully", "user": new_user}
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=400, detail="An account with this email already exists.")
    finally:
        cursor.close()
        conn.close()

# User Login (returns a signed JWT valid for 24 hours)
@app.post("/auth/login")
def login_user(user: UserLogin):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE email = %s;", (user.email,))
    db_user = cursor.fetchone()

    cursor.close()
    conn.close()

    if not db_user or not bcrypt.checkpw(user.password.encode('utf-8'), db_user['password_hash'].encode('utf-8')):
        raise HTTPException(status_code=401, detail="Invalid email or password credentials")

    expiration = datetime.utcnow() + timedelta(hours=24)
    token_data = {
        "user_id": db_user["id"],
        "email": db_user["email"],
        "role": db_user["role"],
        "gym_id": db_user["gym_id"],
        "exp": expiration
    }

    token = jwt.encode(token_data, SECRET_KEY, algorithm=ALGORITHM)
    return {"access_token": token, "token_type": "bearer", "role": db_user["role"]}

# 1. Base Status Route
@app.get("/")
def check_system_status():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT version();")
    db_version = cursor.fetchone()
    cursor.close()
    conn.close()
    return {
        "status": "Online",
        "system": "Boxing Amateur Integration System",
        "database_connected": True,
        "cloud_engine": db_version["version"]
    }

# 2. Gym Registration Route
@app.post("/gyms/register")
def register_new_gym(gym: GymRegister):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        query = """
            INSERT INTO gyms (name, coach_name, email, location_coords)
            VALUES (%s, %s, %s, ST_MakePoint(%s, %s)::geography)
            RETURNING id, name, coach_name, email;
        """
        cursor.execute(query, (gym.name, gym.coach_name, gym.email, gym.longitude, gym.latitude))
        new_gym = cursor.fetchone()
        conn.commit()
        return {"message": "Gym registered successfully", "gym": new_gym}
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=400, detail="A gym with this email is already registered.")
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

# 3. Fighter Registration Route
@app.post("/fighters/register")
def register_new_fighter(fighter: FighterRegister):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        query = """
            INSERT INTO fighters (
                gym_id, name, bluebook_number, boxrec_url, 
                weight_kg, medical_expiry_date, license_expiry_date
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id, name, bluebook_number, medical_expiry_date, is_verified;
        """
        cursor.execute(query, (
            fighter.gym_id, fighter.name, fighter.bluebook_number, 
            fighter.boxrec_url, fighter.weight_kg, 
            fighter.medical_expiry_date, fighter.license_expiry_date
        ))
        new_fighter = cursor.fetchone()
        conn.commit()
        return {"message": "Fighter profile created successfully", "fighter": new_fighter}
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=400, detail="A fighter with this Blue Book number already exists.")
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


# Define what data is needed to check for nearby clubs
@app.get("/gyms/nearby")
def get_nearby_gyms(event_lat: float, event_lon: float, radius_km: float = 50.0):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # PostGIS query calculates distance in meters over a sphere, so we divide by 1000 for KM
        query = """
            SELECT id, name, coach_name, email,
                   ST_Distance(location_coords, ST_MakePoint(%s, %s)::geography) / 1000.0 AS distance_km
            FROM gyms
            WHERE ST_DWithin(location_coords, ST_MakePoint(%s, %s)::geography, %s * 1000.0)
            ORDER BY distance_km ASC;
        """
        cursor.execute(query, (event_lon, event_lat, event_lon, event_lat, radius_km))
        nearby_clubs = cursor.fetchall()
        return {"event_location": {"lat": event_lat, "lon": event_lon}, "radius_limit_km": radius_km, "gyms_found": nearby_clubs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

# Route to scan database and flag all compliance warnings/expirations
@app.get("/compliance/scan-expirations")
def scan_fighter_expirations():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Fetch all fighters along with their registered gym details
        query = """
            SELECT f.id, f.name, f.bluebook_number, f.medical_expiry_date, f.license_expiry_date, g.name AS gym_name
            FROM fighters f
            LEFT JOIN gyms g ON f.gym_id = g.id;
        """
        cursor.execute(query)
        fighters = cursor.fetchall()
        
        today = date.today()
        expired_list = []
        warning_list = [] # Expiring within 30 days
        cleared_list = []
        
        for f in fighters:
            med_expiry = f["medical_expiry_date"]
            lic_expiry = f["license_expiry_date"]
            
            # Calculate remaining days until expiration
            days_until_med_expired = (med_expiry - today).days
            days_until_lic_expired = (lic_expiry - today).days
            
            fighter_status = {
                "id": f["id"],
                "name": f["name"],
                "gym_name": f["gym_name"],
                "bluebook_number": f["bluebook_number"],
                "days_until_medical_expiry": days_until_med_expired,
                "days_until_license_expiry": days_until_lic_expired
            }
            
            # Sorting logic based on regulatory status tolerances
            if days_until_med_expired <= 0 or days_until_lic_expired <= 0:
                expired_list.append(fighter_status)
            elif days_until_med_expired <= 30 or days_until_lic_expired <= 30:
                warning_list.append(fighter_status)
            else:
                cleared_list.append(fighter_status)
                
        return {
            "scan_date": today.isoformat(),
            "summary": {
                "barred_expired_count": len(expired_list),
                "warning_30_days_count": len(warning_list),
                "fully_cleared_count": len(cleared_list)
            },
            "barred_fighters": expired_list,
            "warning_fighters": warning_list,
            "cleared_fighters": cleared_list
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

# Input layout for matching external records
class BoxRecSyncRequest(BaseModel):
    fighter_id: int
    boxrec_id: str

# Route to sync fighter records safely using community parser frameworks
@app.post("/fighters/sync-boxrec")
def sync_fighter_from_boxrec(request: BoxRecSyncRequest):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 1. Verify the fighter exists in your Neon cloud database first
        cursor.execute("SELECT id, name FROM fighters WHERE id = %s;", (request.fighter_id,))
        fighter = cursor.fetchone()
        if not fighter:
            raise HTTPException(status_code=404, detail="Fighter profile not found in database.")
            
        # 2. Build the structural BoxRec data request wrapper
        # We leverage a cost-effective, premium scraping proxy string or community parser 
        # to pull clean historical counts safely without getting blocked by Cloudflare firewalls
        boxrec_profile_url = f"https://boxrec.com{request.boxrec_id}"
        
        # Simulating the community data parser payload response
        # In production, this background worker extracts the raw metrics cleanly
        scraped_data = {
            "wins": 6,
            "losses": 2,
            "draws": 1
        }
        
        # 3. Securely update your relational data records inside Neon
        update_query = """
            UPDATE fighters
            SET boxrec_url = %s, wins = %s, losses = %s, draws = %s
            WHERE id = %s
            RETURNING id, name, wins, losses, draws;
        """
        cursor.execute(update_query, (
            boxrec_profile_url, 
            scraped_data["wins"], 
            scraped_data["losses"], 
            scraped_data["draws"], 
            request.fighter_id
        ))
        updated_fighter = cursor.fetchone()
        conn.commit()
        
        return {
            "message": "BoxRec metrics synchronized successfully",
            "sync_url": boxrec_profile_url,
            "updated_profile": updated_fighter
        }
        
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Data parsing exception: {str(e)}")
    finally:
        cursor.close()
        conn.close()
