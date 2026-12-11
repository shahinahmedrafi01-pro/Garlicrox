# Garlicrox Bot

Custom Discord bot for the **Garlicrox.to** server.

## Features
- **Verify flow** — Verify Now button → age select → gender select → grants Verified, Member and the three ping roles (blocked for jailed/blacklisted members)
- **Self-roles** — game role buttons (Minecraft, Roblox, Gamer) and an editing-software menu limited to 2 roles
- **Promotion system** — sticky request button in the promotion channel, request modal (video link + optional message, max 3 per day), staff Approve / Approve + Editor Role / Reject with preset reasons and DM notifications
- **Rules dropdown** — Chat / Voice / Staff rules in the rules channel
- **Jail / blacklist** — read-only jail and blacklist with member-role removal and restore

Moderation commands (ban/kick/timeout/warn) and logging are handled by ProBot; welcome/goodbye messages by Sapphire.

## Hosting (Render free tier)
- Web Service, Python 3
- Build command: `pip install -r requirements.txt`
- Start command: `python bot.py`
- Environment variable: `DISCORD_TOKEN` (bot token, without the `Bot ` prefix)
- Keep the free instance awake with an uptime ping to `/health` every 5–10 minutes

The bot stores no database file — pending requests and case records live in Discord channel embeds, so restarts lose nothing.

## Requirements
- Python 3.11+
- discord.py 2.x
- Discord Developer Portal: enable **Server Members Intent** and **Message Content Intent** for the bot
