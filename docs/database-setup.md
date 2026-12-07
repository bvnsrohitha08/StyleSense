# StyleSense Database Setup Guide (Windows PowerShell)

Follow these steps to create a fresh local SQLite3 database from the committed source files. You do **not** need anyone else's `.db` file or any external AI API keys (GroqCloud/Cloudinary) to initialize, test, or run the database layer.

## Step-by-Step Setup

1. **Clone the repository and enter the project root:**
   ```powershell
   git clone <repository-url>
   cd StyleSense
   ```

2. **Switch to the database integration branch:**
   ```powershell
   git checkout feature/database
   ```

3. **Enter the backend directory:**
   ```powershell
   cd backend
   ```

4. **Create a Python virtual environment:**
   > **Python version note:** Database dependencies run cleanly on Python `3.11`–`3.14`. If you will also run local `faiss-cpu` / embedding libraries in the same environment, prefer **Python 3.11 or 3.12**.
   ```powershell
   python -m venv .venv
   ```

5. **Activate the virtual environment:**
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

6. **Install required database and backend dependencies:**
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

7. **Create your local `.env` from `.env.example`:**
   ```powershell
   Copy-Item .env.example .env
   ```

8. **Run Alembic migrations to create all 19 application tables:**
   ```powershell
   .\.venv\Scripts\python.exe -m alembic upgrade head
   ```

9. **Seed the shared catalog (12 aesthetics, 10 brands, 20 fictional demo products):**
   ```powershell
   .\.venv\Scripts\python.exe -m scripts.seed_database --catalog-only
   ```

10. **(Optional) Seed demonstration users and sample records:**
    ```powershell
    .\.venv\Scripts\python.exe -m scripts.seed_database --demo
    ```
    > Demo users are created with `is_active=False` and unusable password hashes so they cannot bypass authentication.

11. **Verify the database foundation and schema:**
    ```powershell
    .\.venv\Scripts\python.exe -m scripts.verify_database
    .\.venv\Scripts\python.exe -m scripts.verify_schema
    ```

12. **Run the automated test suite (uses isolated temporary SQLite databases):**
    ```powershell
    .\.venv\Scripts\python.exe -m pytest tests -q -rs
    ```

13. **Start the FastAPI development server:**
    ```powershell
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
    ```

14. **Open Swagger documentation in your browser:**
    - Swagger UI: `http://127.0.0.1:8000/docs`
    - ReDoc: `http://127.0.0.1:8000/redoc`
    - Health check: `http://127.0.0.1:8000/health/database`

## Manual Backup & Recovery

Never copy an active WAL-mode `.db` file blindly. Always use SQLite's online backup API via:

```powershell
# Create a timestamped, integrity-verified backup in backend/backups/
.\.venv\Scripts\python.exe -m scripts.backup_database

# Create a backup and verify restoration into an isolated temporary file
.\.venv\Scripts\python.exe -m scripts.backup_database --verify-restore-temp
```

To restore manually when the server is stopped, use `scripts.backup_database.restore_database_backup` into a clean destination path, and note that SQLite backups do **not** include external FAISS indexes or Cloudinary image assets.
