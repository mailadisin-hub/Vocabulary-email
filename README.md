# 11+ Vocab Weekly

A simple web app that sends 10 vocabulary words every Monday to subscribers preparing for the 11+ exam.

## Features

- Subscribers sign up on the homepage and receive their first pack the following Monday
- Each pack contains 10 words with definition, example sentence, synonyms and antonyms
- Packs are delivered in order — subscribers work through all packs, then loop back to pack 1
- Admin dashboard to upload a word list, preview packs, and trigger sends manually

## Setup

### 1. Install dependencies

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your values
```

Key settings in `.env`:

| Variable | Description |
|---|---|
| `SECRET_KEY` | Random secret for Flask sessions |
| `ADMIN_PASSWORD` | Password to access `/admin` |
| `GMAIL_USER` | Your Gmail address |
| `GMAIL_APP_PASSWORD` | Gmail App Password (not your real password) |
| `APP_URL` | Public URL of the app (for unsubscribe links) |

**Getting a Gmail App Password:**
1. Go to myaccount.google.com → Security → 2-Step Verification → App Passwords
2. Create a new app password and paste it into `.env`

### 3. Run

```bash
python app.py
```

Visit `http://localhost:5000`

## Uploading words

1. Prepare a CSV file with these columns:

   ```
   word, definition, example, synonyms, antonyms
   ```

   - `synonyms` and `antonyms` are comma-separated within the cell (quote with `"` if they contain commas)
   - A sample file is available at `/static/sample_words.csv`

2. Go to `/admin?key=YOUR_ADMIN_PASSWORD`
3. Upload the CSV — words are auto-grouped into packs of 10 in order

## Admin panel

Visit `/admin?key=YOUR_ADMIN_PASSWORD` to:

- Upload a word list
- Preview any pack as an email
- Send a test email to yourself
- Manually trigger the Monday send
- View all subscribers and email logs

## Deployment

The app works on any Python host. Recommended free options:

- **Render** — add a `render.yaml` or just connect the repo
- **Railway** — one-click deploy from GitHub
- **Fly.io** — `fly launch` from the project directory

Set all `.env` variables as environment variables on your host.

The Monday scheduler runs inside the Flask process via APScheduler, so no separate cron job is needed as long as the app is running.
