# Ghost CMS content cadence (append to ~/.luminara/HEARTBEAT.md)

Uncomment each block, set `Enabled: true`, replace `YOUR_CHAT_ID`, then restart the backend (or gateway) so jobs sync to cron.

```markdown
## ghost-weekly-seo-post
- Schedule: every monday at 7am
- Description: Research a trending SME pain point in AU/SEA, write a 1200-word SEO article targeting one long-tail keyword, publish to Ghost with tags seo, agency, australia. Use ghost_publish with meta_title and meta_description.
- Notify: telegram:YOUR_CHAT_ID
- Enabled: true

## ghost-case-study-monthly
- Schedule: first tuesday of month at 9am
- Description: Draft and publish a client case study on Ghost CMS. Pull recent wins from MEMORY.md. Include results metrics. visibility public. Tags case-study, luminara, australia.
- Notify: telegram:YOUR_CHAT_ID
- Enabled: true

## ghost-newsletter-digest
- Schedule: every thursday at 10am
- Description: List this week's published Ghost posts via ghost_publish list. Compile a newsletter email for free members with AU/SEA digital marketing angle. Publish as Ghost email post or scheduled newsletter. Subject references the week's top trend.
- Notify: telegram:YOUR_CHAT_ID
- Enabled: true
```

Prerequisites: `LUMINARA_CMS_MODE=native` (or leave `GHOST_URL` unset), skill `ghost-publisher`, Telegram bot for notify.

See `docs/HEARTBEAT_GHOST_CONTENT.md`.
