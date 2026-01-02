# New Year's Eve Quiz App

A real-time multiplayer quiz application for hosting New Year's Eve trivia with friends. Built with Django and designed for local network play.

## Overview

This app supports two user roles:
- **Host**: Controls the game flow, displays questions, manages scoring
- **Players**: Join via QR code, submit answers, view results

The game is designed for small groups (3 teams of 2 people) playing together in the same location, with everyone connected to the same WiFi network.

## Tech Stack

- **Backend**: Django 5.x with Python 3.12+
- **Package Management**: uv
- **Frontend**: Django templates with HTMX for dynamic updates
- **Real-time Updates**: Polling-based (every 1-2 seconds)
- **QR Codes**: python-qrcode library
- **Database**: SQLite (sufficient for local single-game use)

## Data Models

### Game
- `id`: UUID (used in join URLs)
- `code`: Short alphanumeric code for display (e.g., "NYE24")
- `status`: enum (lobby, active, question_display, answer_reveal, finished)
- `current_question`: FK to Question (nullable)
- `created_at`: datetime

### Team
- `id`: auto
- `game`: FK to Game
- `name`: string
- `total_score`: integer (default 0)
- `created_at`: datetime

### Question
- `id`: auto
- `game`: FK to Game
- `order`: integer (for sequencing)
- `text`: text (the question itself)
- `correct_answer`: text (for host reference)
- `time_limit`: integer in seconds (nullable, for timed questions)
- `image`: image field (optional, for displaying slide/visual)
- `created_at`: datetime

### Answer
- `id`: auto
- `question`: FK to Question
- `team`: FK to Team
- `text`: text
- `submitted_at`: datetime
- `is_correct`: boolean (nullable, set by host)

### ScoreEvent
- `id`: auto
- `team`: FK to Team
- `question`: FK to Question
- `points`: integer (usually 1, but host can award more)
- `created_at`: datetime

## User Journeys

### Host Journey

1. **Create Game**
   - Host visits `/host/`
   - Clicks "Create New Game"
   - Game is created with a unique code
   - Redirected to game setup page

2. **Add Questions**
   - Option A: Upload PDF (one question per slide, extracted as images)
   - Option B: Manual entry form (question text + optional correct answer + optional time limit)
   - Questions can be reordered
   - For PDF upload: each slide becomes a question with the image attached

3. **Game Lobby**
   - Displays QR code pointing to `http://<local-ip>:8000/join/<game-code>/`
   - Shows list of teams as they join
   - "Start Game" button (enabled when at least 1 team has joined)

4. **Question Flow** (repeats for each question)
   - Host clicks "Show Question"
   - Game status changes to `question_display`
   - If timed: countdown begins, visible to all
   - Host sees all incoming answers in real-time
   - Host clicks "Reveal Answer" when ready (or auto-triggered when timer ends)
   - Game status changes to `answer_reveal`
   - All answers displayed with correct answer shown
   - Host clicks on team answers to mark correct (toggles `is_correct`)
   - Host can click "+1" button on any team to award points (can click multiple times)
   - Scoreboard updates in real-time
   - Host clicks "Next Question" to proceed

5. **Final Results**
   - After last question, host clicks "End Game"
   - Final scoreboard displayed with rankings
   - Option to export results or start new game

### Player Journey

1. **Join Game**
   - Scan QR code with phone camera
   - Opens `/join/<game-code>/` in browser
   - Enter team name
   - Click "Join Game"
   - If team name already exists, rejoin that team (allows reconnection)

2. **Lobby**
   - See "Waiting for host to start..."
   - See list of other teams that have joined
   - Polls for game status change

3. **Question Phase**
   - Question appears (text or image)
   - If timed: countdown timer visible
   - Text input for answer
   - Submit button
   - After submit: "Answer submitted! Waiting for others..."
   - Can see own submitted answer
   - Polls for status change to `answer_reveal`

4. **Answer Reveal Phase**
   - See all team answers
   - See correct answer highlighted
   - See which answers were marked correct by host
   - See current scoreboard
   - Polls for next question

5. **Results Phase**
   - Final scoreboard with rankings
   - Celebration message for winners

## API Endpoints / Views

### Host Views
- `GET /host/` - Host dashboard, create game button
- `POST /host/create/` - Create new game
- `GET /host/game/<game_id>/setup/` - Add questions, see QR code
- `POST /host/game/<game_id>/upload-pdf/` - Upload PDF, extract slides as questions
- `POST /host/game/<game_id>/add-question/` - Add single question manually
- `POST /host/game/<game_id>/start/` - Start the game
- `GET /host/game/<game_id>/play/` - Main host control panel during game
- `POST /host/game/<game_id>/show-question/` - Advance to next question
- `POST /host/game/<game_id>/reveal-answer/` - Reveal answers
- `POST /host/game/<game_id>/mark-correct/<answer_id>/` - Toggle answer correctness
- `POST /host/game/<game_id>/award-point/<team_id>/` - Award point to team
- `POST /host/game/<game_id>/end/` - End the game

### Player Views
- `GET /join/<game_code>/` - Join page with team name form
- `POST /join/<game_code>/` - Submit team name, create/rejoin team
- `GET /play/<team_id>/` - Main player view (polls for updates)
- `POST /play/<team_id>/answer/` - Submit answer to current question

### Polling Endpoints (return JSON)
- `GET /api/game/<game_id>/state/` - Current game state (status, current question, timer, scores)
- `GET /api/game/<game_id>/answers/` - All answers for current question (when in reveal phase)
- `GET /api/game/<game_id>/teams/` - List of teams and scores

## UI/UX Guidelines

### Host Interface
- Large, clear buttons for game control
- Real-time answer feed during question phase
- Clear visual distinction between phases
- Easy point-awarding with big tap targets
- Always-visible scoreboard sidebar

### Player Interface
- Mobile-first design (phones in portrait mode)
- Large text input for answers
- Prominent countdown timer when applicable
- Clear feedback on answer submission
- Scoreboard always accessible

### General
- High contrast colors for readability
- Large fonts (party environment, distance viewing)
- Minimal navigation, single-screen flows where possible
- Fun, celebratory visual theme (New Year's!)

## Local Network Setup

To run locally and allow phone access:

```bash
# Find your local IP
# On Mac:
ipconfig getifaddr en0
# On Linux:
hostname -I | awk '{print $1}'

# Run Django bound to all interfaces
uv run python manage.py runserver 0.0.0.0:8000
```

The QR code should encode: `http://<local-ip>:8000/join/<game-code>/`

## Project Setup Commands

```bash
# Initialize project
uv init nye-quiz
cd nye-quiz

# Add dependencies
uv add django pillow qrcode python-qrcode pdf2image

# Note: pdf2image requires poppler system dependency
# On Mac: brew install poppler
# On Ubuntu: apt-get install poppler-utils

# Create Django project
uv run django-admin startproject config .
uv run python manage.py startapp quiz

# Run migrations
uv run python manage.py migrate

# Create superuser (optional, for admin access)
uv run python manage.py createsuperuser

# Run server
uv run python manage.py runserver 0.0.0.0:8000
```

## File Structure

```
nye-quiz/
├── config/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── quiz/
│   ├── __init__.py
│   ├── admin.py
│   ├── models.py
│   ├── views/
│   │   ├── __init__.py
│   │   ├── host.py
│   │   └── player.py
│   ├── urls.py
│   ├── forms.py
│   └── templates/
│       └── quiz/
│           ├── base.html
│           ├── host/
│           │   ├── dashboard.html
│           │   ├── setup.html
│           │   └── play.html
│           └── player/
│               ├── join.html
│               ├── lobby.html
│               └── play.html
├── static/
│   └── css/
│       └── style.css
├── media/
│   └── questions/  (uploaded images)
├── manage.py
├── pyproject.toml
└── README.md
```

## Implementation Notes

### Polling Implementation
- Use HTMX `hx-get` with `hx-trigger="every 2s"` for automatic polling
- Return partial HTML fragments for HTMX to swap
- Include timestamp/version in responses to detect changes

### Timer Implementation
- Store `question_started_at` on Game model when question is shown
- Calculate remaining time on each poll: `time_limit - (now - question_started_at)`
- Display countdown on both host and player views
- Auto-close submissions when timer reaches 0

### PDF Processing
- Use pdf2image to convert PDF pages to images
- Save each page as a Question with the image attached
- Question text can be left blank (host reads from displayed image)

### QR Code Generation
- Generate QR code in view using qrcode library
- Return as base64-encoded image in template
- Include game code as text below QR for manual entry fallback

## Development Phases

### Phase 1: Core Setup
- [x] Project structure
- [ ] Models and migrations
- [ ] Basic admin interface

### Phase 2: Host Flow
- [ ] Create game
- [ ] Add questions (manual)
- [ ] Game lobby with QR code
- [ ] Question display and flow control
- [ ] Answer marking and scoring

### Phase 3: Player Flow
- [ ] Join game
- [ ] Player lobby
- [ ] Answer submission
- [ ] Results viewing

### Phase 4: Polish
- [ ] PDF upload
- [ ] Timer functionality
- [ ] Visual styling
- [ ] Mobile optimization

### Phase 5: Testing
- [ ] Test with multiple devices on local network
- [ ] Edge cases (reconnection, late joins, etc.)
