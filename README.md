# CreatorAI — AI-Based Digital Media Content Generator

A Streamlit academic project that generates blogs, social media captions, summaries and advertisements using the OpenAI API.

## Features
- Account creation, sign-in and logout
- Personalized dashboard and activity metrics
- AI content generation with format, tone, language, audience, keywords and word count controls
- Saved generation history and TXT downloads
- SQLite storage and password hashing

## Run locally
1. Install Python 3.10 or newer.
2. Install dependencies:
   `pip install -r requirements.txt`
3. Set your OpenAI API key as an environment variable named `OPENAI_API_KEY`.
4. Run:
   `streamlit run app.py`

On Windows PowerShell, set the key for the current terminal with:
`$env:OPENAI_API_KEY="your-key-here"`

## Deploy on Streamlit Community Cloud
- Connect this public GitHub repository.
- Select `app.py` as the main file.
- Add `OPENAI_API_KEY` under App settings → Secrets:
  `OPENAI_API_KEY = "your-key-here"`

Never commit API keys or passwords to GitHub.

## Important deployment note
The included SQLite database is suitable for a classroom demonstration and local testing. Some hosted environments may reset local files when an app restarts or redeploys. For long-term multi-user production use, connect a managed database and add email verification, password reset and stronger operational controls.

Academic capstone project.
