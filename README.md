# Boxing Amateur Integration System (Alberta, Canada)

A modern, cross-platform mobile integration and matchmaking system designed specifically for amateur boxing clubs in Alberta. This application streamlines event organization, automates regulatory compliance, and ensures fighter safety through a data-driven, fair matchmaking system.

## 🚀 Core Features
*   **Dual-Platform Experience**: Runs natively on both iOS and Android from a single codebase.
*   **Algorithmic Matchmaking**: Evaluates matchups using a mathematical ratio-to-experience formula rather than simple win/loss tallies.
*   **AI Integration**: Leverages Large Language Models to evaluate physical attributes, ring stances, and experience gaps to justify match safety.
*   **Compliance & Automated Tracking**: Monitors medical exam validity and Boxing Alberta license statuses with automated expiration alerts.
*   **Spatial Radius Queries**: Computes real-world distances to map and display participating clubs within custom ranges of an event location.

## 🏗️ Technical Architecture
The repository splits cleanly into two modular frameworks:
*   📁 **`/mobile-client`**: Mobile frontend engineered in **TypeScript** using **React Native & Expo**.
*   📁 **`/backend-server`**: High-performance backend engine written in **Python** using **FastAPI**, backed by a spatial database setup.

---

## 🗺️ Project Roadmap & Milestones

### ⬜ Phase 1: Local Foundations & Data Modeling (Current)
*   [x] Scaffold Python backend structure and local FastAPI test server.
*   [x] Initialize cross-platform Expo TypeScript mobile application layout.
*   [ ] Configure local PostgreSQL/PostGIS database instance.
*   [ ] Write database migration scripts for Gym, Fighter, and Event tables.

### ⬜ Phase 2: Administrative Compliance & Authentication
*   [ ] Build secure user registration and role management (Coaches, Fighters, Admins).
*   [ ] Establish the hybrid "Blue Book" manual photo verification loop.
*   [ ] Implement the asynchronous background Cron Job for daily medical & license expiry checking.
*   [ ] Integrate Firebase Cloud Messaging (FCM) for automated push notifications to phones.

### ⬜ Phase 3: Spatial Engine & Data Syncing
*   [ ] Implement PostGIS radius queries to find clubs within specified km ranges of an event.
*   [ ] Develop an asynchronous background worker to parse and cache historical records from BoxRec.
*   [ ] Build backend routes allowing coaches to submit active fighters into upcoming card pools.

### ⬜ Phase 4: Algorithmic Matchmaking & AI Layer
*   [ ] Code the production mathematical win/loss-to-experience matchmaking matrix.
*   [ ] Connect the backend to an LLM API wrapper to evaluate match lists against strict Boxing Canada safety policies.
*   [ ] Generate human-scannable AI matchmaking justifications directly within the coach dashboard interface.

### ⬜ Phase 5: Mobile User Experience & Refinement
*   [ ] Design native dashboard screens displaying "Traffic Light" compliance badges for medical status.
*   [ ] Code calendar sync modules for easy medical booking reminders on device native calendars.
*   [ ] Connect the mobile app pages directly to the Python backend production endpoints.

---

## 🛠️ Local Development Sandbox Setup

### 1. Python Backend Execution
To launch the data and math scoring engine on your computer:
```bash
cd backend-server
# Activate virtual environment
.\venv\Scripts\Activate.ps1
# Boot up local API server
uvicorn main:app --reload
```
*Interactive Swagger Documentation will be accessible live at: `http://127.0.0`*

### 2. Mobile App Execution
To bundle and stream the client interface straight to your mobile device:
```bash
cd mobile-client
# Launch the compiler engine
npx expo start
```
*Scan the generated terminal QR code using your iPhone Camera app or the Android Expo Go application.*


