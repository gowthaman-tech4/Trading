"""Streamlit entrypoint for DelexCryptOSBot v2.0.6.

Run:
    streamlit run bot_app.py
    streamlit run bot_app.py -- --backtest
"""

from delex_bot.ui import run_app

if __name__ == "__main__":
    run_app()
