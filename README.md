# CODE ODYSSEY — Round 2: Directory Decoder

## How the round works

- There are **6 teams**. Each team has separate progress through the same **7 files**, with **4 questions per file** (**28 questions total**).
- All teams get the same questions, but in team-specific orders. Team 1 starts each file with its first question; Team 2 gets that same question fourth. Each team keeps its assigned order across all files.
- Teams answer each file's 4 questions in order. After all 4 are correct, the app shows that team a key; entering it unlocks the next file.
- An incorrect answer or key can be tried again. Teams cannot skip questions or files.
- The timer starts when a team presses **Start Round**.
- The admin dashboard shows live team progress and the current top four for next-round selection. Teams are ranked by fully completed files, correct answers in the current file, then elapsed time from **Start Round** to their latest correct answer. Teams need at least one correct answer to qualify; the selection is admin-only and final when all teams complete or time out.
- The admin dashboard lets the organizer edit questions and answers, set the timer, view team codes, and reset progress.
- Answer keys are stored as password hashes and are not shown to teams.

The question bank covers computer fundamentals, logic gates (with visual gate diagrams), binary, Python code-output questions, C program-output questions, coding/number prediction, and interactive river-crossing and treasure-hunt puzzles. Sign in as an administrator to edit the questions and accepted answers before the round. File keys are generated separately for each team after they complete a file.

The river-crossing and treasure-hunt visuals, character dolls, and animations use locally served HTML, CSS, and SVG assets; they require no additional packages or external assets. The treasure hunt allows two wrong picks per map before requiring a reset.

The admin leaderboard flags a team only after its game tab remains hidden for at least one second. Normal question/file navigation is not flagged. Switching apps or minimizing may also hide the tab, so a flag is only an indicator—not proof of cheating. Browsers cannot determine whether a participant is looking at a separate physical screen.

## Run locally on Windows

1. Install Python 3.10 or later.
2. Open PowerShell or Command Prompt in the project folder.
3. Create and activate a virtual environment, then install dependencies:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

   In Command Prompt, activate it with `.venv\Scripts\activate.bat`.

4. For a fresh database only, set the initial admin password. PowerShell:

   ```powershell
   $env:ADMIN_PASSWORD = "choose-a-strong-admin-password"
   ```

   Command Prompt:

   ```bat
   set "ADMIN_PASSWORD=choose-a-strong-admin-password"
   ```

5. Start the server:

   ```powershell
   py app.py
   ```

   If `SECRET_KEY` is not set, the app generates a strong random key and saves it in `instance/.flask_secret` for reuse on later starts. The `instance` folder is excluded from Git. You can optionally set `SECRET_KEY` yourself for deployment. `ADMIN_PASSWORD` is only needed when initializing a fresh database; an existing database keeps its saved password hash.

6. Open [http://127.0.0.1:5000](http://127.0.0.1:5000). Teams sign in at `/team/login`; the organizer signs in at `/admin/login`.

For phones on the same Wi-Fi, use the laptop's IPv4 address with port `5000` (find it with `ipconfig`), not `localhost` or `127.0.0.1`; those addresses refer to the phone itself. Allow Python through Windows Firewall for private networks if prompted. For phones on a different network, use a public tunnel URL and keep both the app and tunnel running. Do not expose the admin page through a public tunnel with a weak or shared admin password.

On first startup, `INITIAL_TEAM_CODES.txt` is created in the project folder. Share each code only with its assigned team. A fresh database requires `ADMIN_PASSWORD`; the app does not use a built-in password. The admin password is stored as a hash. Changing the environment variable after the database has been initialized does not change the stored password.

The admin dashboard has a **Black theme** button in its top-right corner. Its setting is shared by all connected team devices and persists across page loads; devices sync the theme every five seconds. The button changes to **White theme** when dark mode is active.

## Update the question bank

1. Sign in at `/admin/login`.
2. In **Question editor**, expand a file.
3. Edit each question's title, prompt, and category. Enter an accepted answer to replace its key; leave the answer blank to keep the current key.
4. Select **Save All Questions**. Each question must have a title and prompt. The app creates the next-file key automatically after all four answers in a file are correct.
5. Reset team progress before starting a new event.

When upgrading an existing database from either the original 7-challenge version or the mistaken 196-question version, the seven original sample questions are retained as the first question in each of the 7 files. Team progress and attempts are reset because the old progress does not map to the file-and-key flow.

## Deploy on Render

1. Push the project to a GitHub repository. Do not upload `INITIAL_TEAM_CODES.txt`, database files, or secrets.
2. In Render, choose **New > Blueprint**, connect the repository, and deploy using `render.yaml`.
3. Set a strong `ADMIN_PASSWORD`; Render generates `SECRET_KEY`.
4. Render provides the public HTTPS address. Team sign-in is at `/team/login`; admin sign-in is at `/admin/login`.
5. Keep the team codes private and confirm the deployment has persistent storage for the SQLite database.

## Before the event

- Replace all 28 sample questions and answer keys.
- Set a suitable round duration in the admin dashboard.
- Test team and admin sign-in, question progression, and the leaderboard.
- Confirm persistent database storage and test the public link from a separate network.
