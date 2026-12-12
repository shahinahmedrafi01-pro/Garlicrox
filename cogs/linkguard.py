"""Link guard for the edits channel.

Members share edited photos/videos as file uploads in #edits. Links are
deleted; the member gets a DM pointing to the self-promotion request
system, at most once every 7 days per member. Staff and bots are exempt.
DM history is stored as marker embeds in the logs channel.
"""
import re
from datetime import datetime, timedelta, timezone

import discord
from discord.ext import commands

import config

LINK_RE = re.compile(r"https?://|www\.|discord\.gg/|youtube\.com|youtu\.be|tiktok\.com|instagram\.com", re.I)
COOLDOWN = timedelta(days=7)


class LinkGuard(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def _is_staff(self, member):
        perms = member.guild_permissions
        return perms.administrator or perms.manage_messages

    async def _last_dm_at(self, guild, user_id):
        channel = guild.get_channel(config.CHANNELS["logs"])
        if channel is None:
            return None
        async for msg in channel.history(limit=300):
            if not msg.embeds:
                continue
            emb = msg.embeds[0]
            if not emb.footer or "garlicrox-linkguard" not in (emb.footer.text or ""):
                continue
            if f"({user_id})" in (emb.description or ""):
                return msg.created_at
        return None

    async def _record_dm(self, guild, member):
        channel = guild.get_channel(config.CHANNELS["logs"])
        if channel is None:
            return
        emb = discord.Embed(
            description=f"Link-guard DM sent to {member.mention} ({member.id})",
            color=0xF1C40F,
        )
        emb.set_footer(text="garlicrox-linkguard")
        try:
            await channel.send(embed=emb)
        except discord.HTTPException:
            pass

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or message.guild is None:
            return
        if message.guild.id != config.GUILD_ID:
            return
        if message.channel.id != config.CHANNELS["edits"]:
            return
        if isinstance(message.author, discord.Member) and self._is_staff(message.author):
            return
        has_link = bool(LINK_RE.search(message.content or ""))
        if has_link and message.attachments:
            # Upload with a link in the caption stays, but the link's
            # embed preview is suppressed.
            try:
                await message.edit(suppress=True)
            except discord.HTTPException:
                pass
            return
        if not has_link:
            # Text-only messages are removed silently; uploads (with or
            # without a caption) stay.
            if not message.attachments:
                try:
                    await message.delete()
                except discord.HTTPException:
                    pass
            return
        try:
            await message.delete()
        except discord.HTTPException:
            return
        last = await self._last_dm_at(message.guild, message.author.id)
        now = datetime.now(timezone.utc)
        if last and now - last < COOLDOWN:
            return
        promo = message.guild.get_channel(config.CHANNELS["promotion"])
        promo_ref = promo.mention if promo else "#self-promotion"
        try:
            await message.author.send(
                "Hello! Your link in the **edits** channel was removed.\n\n"
                "The edits channel is for uploading your edited photos and videos "
                "directly in the edits channel.\n\n"
                f"If you want to promote your edit with a link, please use the "
                f"**Submit Your Edit** button in {promo_ref} — our staff will "
                "review it and approved edits will be featured there. 🎬"
            )
            await self._record_dm(message.guild, message.author)
        except discord.HTTPException:
            pass


async def setup(bot):
    await bot.add_cog(LinkGuard(bot))
