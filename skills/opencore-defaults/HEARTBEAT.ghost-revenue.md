# Ghost weekly MRR HEARTBEAT (append to ~/.luminara/HEARTBEAT.md)

The backend also registers this via cron (`scripts/luminara_ghost_revenue_weekly.py`).
Use HEARTBEAT if you want it visible and editable in one file.

```markdown
## ghost-weekly-mrr-report
- Schedule: every monday at 8am
- Description: Run Ghost membership weekly MRR report. Call ghost_monetisation action=weekly_report (or POST /ghost-monetisation/weekly-report). Summarise MRR, paid count, 7-day new paid vs churn in one Telegram-friendly line.
- Notify: telegram:YOUR_CHAT_ID
- Skills: ghost-monetisation
- Enabled: true
```

Requires `TELEGRAM_BOT_TOKEN` and `LUMINARA_GHOST_REVENUE_TELEGRAM_CHAT_ID` in `~/.luminara/.env`.

See `docs/GHOST_MONETISATION.md`.
