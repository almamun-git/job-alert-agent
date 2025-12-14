# Job Alert Agent 🚨

An intelligent job hunting agent that automatically monitors multiple job boards (Greenhouse, Lever, Google Jobs) and notifies you when high-scoring matches are found based on your skills and preferences.

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

Or if you prefer using a virtual environment (recommended):

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Companies to Track

Edit `main.py` and add companies to track:

**Google Jobs API (via SerpApi)** - Already configured with 60+ companies! Just add your SerpApi key.

```python
TARGET_SERPAPI_COMPANIES = [
    "Shopify", "Wealthsimple", "Stripe", "Datadog",
    # ... 60+ companies already configured
]
```

**Greenhouse** (optional):
```python
TARGET_GREENHOUSE_COMPANIES = [
    "stripe",      # Example: https://stripe.com/jobs -> "stripe"
    "shopify",     # Example: https://shopify.com/careers -> "shopify"
]
```

**Lever** (optional):
```python
TARGET_LEVER_COMPANIES = [
    "anthropic",   # Example: https://jobs.lever.co/anthropic -> "anthropic"
    "openai",
]
```

**How to find company slugs:**
- **Google Jobs (SerpApi)**: Use company names directly (e.g., "Shopify", "Stripe")
- **Greenhouse**: Visit the company's careers page, look at the URL. For example, `https://boards.greenhouse.io/stripe` → slug is `"stripe"`
- **Lever**: Visit `https://jobs.lever.co/[company-name]` → slug is `[company-name]`

### 3. Set Up API Keys (Required for Google Jobs)

Create a `.env` file in the project root:

```bash
# SerpApi key (REQUIRED for Google Jobs searches)
# Get free API key at: https://serpapi.com/users/sign_up
SERPAPI_KEY=your_serpapi_key_here
SERPAPI_LOCATION=Toronto, ON, Canada  # Optional: change location

# Telegram notifications (optional - app will still work without these)
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# Optional configuration
SCORE_THRESHOLD=8.0              # Minimum score to notify (0-10)
POLL_INTERVAL_MINUTES=10         # How often to check for new jobs
USE_LLM_SCORING=false            # Set to "true" to use OpenAI for scoring (costs money)
FETCH_FULL_DESCRIPTIONS=true     # Fetch full job descriptions (slower but more accurate)
OPENAI_API_KEY=your_key_here     # Only needed if USE_LLM_SCORING=true
```

**To get SerpApi key:**
1. Sign up at https://serpapi.com/users/sign_up (free tier available)
2. Get your API key from the dashboard
3. Add it to `.env` as `SERPAPI_KEY=your_key_here`

**To get Telegram credentials:**
1. Create a bot: Message [@BotFather](https://t.me/botfather) on Telegram, send `/newbot`, follow instructions
2. Get your chat ID: Message [@userinfobot](https://t.me/userinfobot) on Telegram, it will reply with your chat ID

### 4. Run the Application

```bash
python main.py
```

The app will:
- Run an initial check immediately
- Then check every 10 minutes (or your configured interval)
- Print job matches to the console
- Send Telegram notifications for jobs scoring ≥ threshold (if configured)

Press `Ctrl+C` to stop.

## How It Works

1. **Fetches jobs** from Greenhouse and Lever job boards
2. **Scores each job** against your profile in `profile.json` (0-10 scale)
3. **Notifies you** when a job scores above the threshold (default: 8.0)
4. **Tracks jobs** in a SQLite database (`jobs.db`) to avoid duplicates

## Configuration

### Profile (`profile.json`)

Your job preferences are stored in `profile.json`. Edit this file to match your skills, target titles, and preferences.

### Environment Variables

All environment variables are optional with sensible defaults:

| Variable | Default | Description |
|----------|---------|-------------|
| `SERPAPI_KEY` | - | **Required** for Google Jobs searches. Get free key at serpapi.com |
| `SERPAPI_LOCATION` | `Toronto, ON, Canada` | Location for Google Jobs searches |
| `SCORE_THRESHOLD` | `8.0` | Minimum score (0-10) to trigger notifications |
| `POLL_INTERVAL_MINUTES` | `10` | Minutes between job checks |
| `USE_LLM_SCORING` | `false` | Use OpenAI for more accurate scoring (costs money) |
| `FETCH_FULL_DESCRIPTIONS` | `true` | Fetch full job descriptions (slower but more accurate) |
| `TELEGRAM_BOT_TOKEN` | - | Telegram bot token for notifications |
| `TELEGRAM_CHAT_ID` | - | Your Telegram chat ID |
| `OPENAI_API_KEY` | - | OpenAI API key (only if `USE_LLM_SCORING=true`) |

## Scoring System

The app uses keyword-based scoring by default:
- **Must-have skills** (0-4 points): Critical skills from your profile
- **Nice-to-have skills** (0-3 points): Other relevant skills
- **Title match** (0-2 points): Job title matches your target titles
- **Location** (0-1 point): Matches your location preferences

Optional LLM scoring (with `USE_LLM_SCORING=true`) uses GPT-4o-mini for more nuanced matching.

## Database

Jobs are stored in `jobs.db` (SQLite). The database tracks:
- All jobs seen
- Scores and reasons
- Notification status

You can query it directly or delete it to start fresh.

## Troubleshooting

**"No jobs found"**
- Make sure you've added company slugs to `TARGET_GREENHOUSE_COMPANIES` or `TARGET_LEVER_COMPANIES` in `main.py`

**"Telegram not configured"**
- This is fine! The app will still work, just print matches to console instead of sending notifications

**"Error fetching jobs"**
- Check that company slugs are correct
- Some companies may have different slugs or use different job board systems

## Running in Background

To run continuously in the background:

**Linux/Mac:**
```bash
nohup python main.py > job_hunter.log 2>&1 &
```

**Or use a process manager like `systemd`, `supervisord`, or `pm2`**

