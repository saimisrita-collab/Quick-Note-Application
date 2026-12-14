# QuickNotes Pro

A polished, multi-user note workspace built with Flask, SQLAlchemy, Flask-Login and SQLite.

## Product features

- Private user accounts with securely hashed passwords
- Create, edit and permanently delete notes
- Pin important notes and archive completed ones
- Search note titles and full text
- Organize notes with reusable tags and color labels
- Paginated note grid with active/archive views
- JSON export and validated backup import
- Responsive interface, character counter and clear empty states
- CSRF protection, server-side validation, per-user data ownership checks

## Architecture

```text
quicknotes_pro/
├── app/
│   ├── auth/          # Registration, login, logout
│   ├── notes/         # Note workflows, search, archive, backup
│   ├── templates/     # Jinja templates
│   ├── static/        # CSS and JavaScript
│   ├── models.py     # User, Note, Tag and relationships
│   ├── extensions.py # Shared Flask extensions
│   └── __init__.py   # Application factory
├── instance/          # Local SQLite database (created automatically)
├── config.py
├── run.py
└── requirements.txt
```

## Run on Windows

1. Extract this ZIP.
2. Open the extracted `quicknotes_pro` folder.
3. Click the File Explorer address bar, type `cmd`, and press Enter.
4. Create a virtual environment:

   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   ```

5. Install dependencies:

   ```bash
   py -m pip install -r requirements.txt
   ```

6. Start the app:

   ```bash
   py run.py
   ```

7. Visit **http://127.0.0.1:5000** and create your account.

## Important security note

This is a strong local-development/portfolio foundation, not a production deployment as-is. Before public deployment, set a long random `SECRET_KEY`, use HTTPS, configure secure cookies, add database migrations, rate limiting, automated tests, backups and a production WSGI server. Do not use the development server for public hosting.

## Suggested portfolio extensions

- Markdown editor with safe rendering
- Attachments stored outside the web root
- Note revision history and restore
- SQLite FTS5 or PostgreSQL full-text search
- API layer with token authentication
- Automated tests and CI pipeline
- Docker deployment and observability
