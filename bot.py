#!/usr/bin/env python3
"""Garlicrox.to custom bot.

Features: verify flow, self-roles (software max 2), promotion system,
rules dropdown, jail/blacklist. Moderation commands and logging are
handled by ProBot; welcome/goodbye by Sapphire.

Token: DISCORD_TOKEN environment variable (set on the host, e.g. Render).
No database file is used — state lives in Discord (see storage.py), so the
bot survives restarts on ephemeral filesystems.
"""
import asyncio
import os

import discord
from discord.ext import commands

import config


class GarlicroxBot(commands.Bot):
    async def setup_hook(self):
        for cog in ("verify", "selfroles", "promo", "moderation", "rules", "welcome", "logging", "poster", "linkguard"):
            await self.load_extension(f"cogs.{cog}")
        guild = discord.Object(id=config.GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)

    async def on_ready(self):
        print(f"Logged in as {self.user} ({self.user.id})", flush=True)
        guild = self.get_guild(config.GUILD_ID)
        if guild:
            print(f"Guild: {guild.name} | members: {guild.member_count}", flush=True)


async def health_server():
    """Tiny HTTP endpoint so hosts like Render can keep the bot awake."""
    port = os.environ.get("PORT")
    if not port:
        return
    from aiohttp import web

    async def health(_request):
        return web.Response(text="Garlicrox bot is running")

    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(port)).start()
    print(f"Health server on port {port}", flush=True)


async def main():
    token = os.environ.get("DISCORD_TOKEN", "").strip().removeprefix("Bot ").strip()
    if not token:
        raise SystemExit("DISCORD_TOKEN environment variable is not set")
    intents = discord.Intents.default()
    intents.members = True
    intents.message_content = True
    intents.moderation = True
    await health_server()
    # Discord/Cloudflare rate-limits cloud IPs at login (HTTP 429). Retrying
    # while blocked extends the block, so back off hard: 3 min, doubling to
    # a 15 min cap, instead of crash-looping.
    delay = 180
    while True:
        bot = GarlicroxBot(command_prefix="!", intents=intents)
        try:
            await bot.start(token)
            return
        except discord.LoginFailure:
            raise SystemExit("Discord rejected the token (LoginFailure). Check DISCORD_TOKEN.")
        except (discord.HTTPException, discord.ConnectionClosed, OSError) as exc:
            print(f"Login/start failed ({exc!r}); retrying in {delay}s", flush=True)
            try:
                await bot.close()
            except Exception:
                pass
            await asyncio.sleep(delay)
            delay = min(delay * 2, 900)


if __name__ == "__main__":
    asyncio.run(main())
