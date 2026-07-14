@echo off
echo Starting HCP CRM Backend...
cd /d "%~dp0backend"
if not exist venv (
    echo Creating virtual environment...
    py -3.11 -m venv venv 2>nul || python -m venv venv
)
call venv\Scripts\activate
pip install -r requirements.txt -q
if not exist .env copy .env.example .env
echo.
echo Backend starting on http://localhost:8000
echo API docs: http://localhost:8000/docs
uvicorn app.main:app --reload --port 8000
