# Study Well • VS Code and Render

This release includes the registration patch. Use one installation method only. Your GitHub repository at commit 26a14be is the baseline. Use Python 3.12, Git, VS Code and the Microsoft Python extension.

## 1. Choose a starting point

**To publish through your existing GitHub repository**, use VS Code → Ctrl+Shift+P (Cmd+Shift+P on Mac) → Git: Clone. Paste https://github.com/biwek02/studywell.git and open the clone. If you have an existing checkout with work in progress, use a fresh clone in a different folder to avoid conflicts. Place StudyWell-full.patch beside run.py. Open Terminal → New Terminal and run each command separately.

```sh
git status
git switch main
git pull --ff-only
git switch -c fix/study-well
git apply --check StudyWell-full.patch
git apply --index StudyWell-full.patch
git diff --cached --stat
```

A successful check is silent. If it fails, stop and compare your current files with the ZIP using VS Code's Select for Compare and Compare with Selected. The patch includes the original registration changes. Applying both patches creates conflicts. If the earlier registration patch is already merged, use the incremental patch StudyWell-after-registration.patch instead, after checking it with git apply --check.

**To run without Git**, extract StudyWell-full.zip. In VS Code open the studywell folder containing run.py. It already has the updates. Skip all Git commands and patches. Never replace your .env file, uploads or database with demo data.

## 2. Create an isolated Python environment

In VS Code select Terminal → New Terminal. On Windows choose Command Prompt from the terminal dropdown.

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
```

For PowerShell use .\.venv\Scripts\Activate.ps1 instead of activate.bat. On macOS or Linux use

```sh
python3.12 -m venv .venv
source .venv/bin/activate
```

Select Python: Select Interpreter → .venv from the Command Palette. Run these in the activated terminal.

```sh
python -m pip install -r requirements.txt pytest
python -m pytest -q
python -c "import secrets; print(secrets.token_hex(32))"
```

The last command generates a local secret. Keep it private. Copy .env.example to a new file named .env in this fresh checkout. Paste the generated string after SECRET_KEY=. For a new empty local demo database only, set both ENABLE_SELF_REGISTRATION and OWNERSHIP_READY to true. Leave DATABASE_URL pointing to the demo SQLite file. Never point local tests or manual scripts at production.

```sh
python run.py
```

Open http://127.0.0.1:5000/auth/register and use a new username with 3–32 letters, numbers or underscores and a password of 15–128 characters. Stop the server with Ctrl+C.

## 3. Verify the student journey

1. Sign in. In Profile & settings, change your display name. Generate a recovery code using your current password. Save it in a password manager. Signing out and using Forgot password consumes the code. After a reset or password change, generate a new code. There is no email reset service.
2. Add a course such as Data Structures (CS101). In AI Syllabus enter “Homework 1 is due January 25, 2028.” Adjust the date to a future semester. Analyze and confirm. Test a text-based PDF too. Scans require OCR first.
3. Check the dashboard for your next step and ranked tasks. Recommendations use the existing priority calculation. Add an available time slot for tomorrow and generate a seven-day schedule with 25-minute sessions and five-minute breaks. Schedule regeneration replaces pending sessions.
4. Add a personal reward. In Focus Mode select a session, pause, return and resume. After finishing the timer verify the reward and analytics. Camera access is optional.
5. Import tasks in Learning Topics. Add notes with at least 50 words and multiple factual definitions. Generate a three-question quiz, submit answers and review the score in Analytics. Verify the session and quiz on a mobile browser as well.

## 4. Publish the tested changes

In the patched Git clone review the staged files. Do not stage the downloaded patch, .env, databases or uploads.

```sh
git diff --cached --check
git diff --cached --stat
git commit -m "Improve Study Well registration, recovery, dashboard and focus workflows"
git push -u origin fix/study-well
```

Open the GitHub repository → Compare & pull request → base main. Review the changes. Before merging, back up the production database and check Render auto-deploy settings.

## 5. Render

Use a persistent PostgreSQL database. Confirm a working backup and keep the existing production SECRET_KEY and DATABASE_URL. Do not regenerate the production key or paste it in chat. Keep APP_ENV=production. Public signup requires ENABLE_SELF_REGISTRATION=true and OWNERSHIP_READY=true. Only enable these after checking existing records belong to the correct accounts. Leave existing settings intact if unsure.

The application creates the new account_security table through db.create_all() at startup. It needs permission to create that table. Existing user records remain unchanged. For an existing service keep its working start command. A new service can use the following settings.

- Python 3.12
- Build command `python -m pip install -r requirements.txt`
- Start command `gunicorn run:app --bind 0.0.0.0:$PORT`
- Health check path `/health`

Merge after review. If automatic deploy is disabled, use Render → web service → Manual Deploy → Deploy latest commit. Verify the live commit matches GitHub. Check /health, then repeat the student journey with a dedicated test account. Do not alter real student records. A health response alone does not verify database writes.

If registration fails, check Render logs around the failure for “Registration failed”. Redact credentials, connection strings, hashes, student details and SQL parameters before sharing. The connection check handles stale idle connections only. For a regression, roll back to the prior working deploy and revert the merge. Do not drop any tables. Older code does not enforce password-reset session invalidation, so coordinate a forced sign-out if reverting after password changes.
