"""Instant message logging: deleted and edited messages go to the logs channel."""
import discord
from discord.ext import commands

import config


class Logging(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def _logs_channel(self, guild):
        if guild is None or guild.id != config.GUILD_ID:
            return None
        return guild.get_channel(config.CHANNELS["logs"])

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if message.author.bot or message.guild is None:
            return
        channel = self._logs_channel(message.guild)
        if not channel or message.channel.id == channel.id:
            return
        embed = discord.Embed(title="🗑️ Message deleted", color=0xE74C3C,
                              timestamp=discord.utils.utcnow())
        embed.add_field(name="Author", value=f"{message.author.mention} ({message.author.id})", inline=True)
        embed.add_field(name="Channel", value=message.channel.mention, inline=True)
        embed.add_field(name="Content", value=(message.content or "*(no text)*")[:1000], inline=False)
        if message.attachments:
            embed.add_field(name="Attachments",
                            value="\n".join(a.url for a in message.attachments)[:1000], inline=False)
        embed.set_footer(text="garlicrox-log")
        try:
            await channel.send(embed=embed)
        except discord.HTTPException as exc:
            print(f"delete log failed: {exc!r}", flush=True)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        if before.author.bot or before.guild is None or before.content == after.content:
            return
        channel = self._logs_channel(before.guild)
        if not channel or before.channel.id == channel.id:
            return
        embed = discord.Embed(title="✏️ Message edited", color=0xF1C40F,
                              timestamp=discord.utils.utcnow())
        embed.add_field(name="Author", value=f"{before.author.mention} ({before.author.id})", inline=True)
        embed.add_field(name="Channel", value=before.channel.mention, inline=True)
        embed.add_field(name="Before", value=(before.content or "*(no text)*")[:1000], inline=False)
        embed.add_field(name="After", value=(after.content or "*(no text)*")[:1000], inline=False)
        embed.set_footer(text="garlicrox-log")
        try:
            await channel.send(embed=embed)
        except discord.HTTPException as exc:
            print(f"edit log failed: {exc!r}", flush=True)


async def setup(bot):
    await bot.add_cog(Logging(bot))
