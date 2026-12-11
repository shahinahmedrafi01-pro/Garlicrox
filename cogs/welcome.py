"""Welcome and goodbye messages."""
import discord
from discord.ext import commands

import config


class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if member.guild.id != config.GUILD_ID:
            return
        channel = member.guild.get_channel(config.CHANNELS["welcome"])
        if not channel:
            return
        embed = discord.Embed(
            description=config.WELCOME_TEXT.format(user=member.mention),
            color=0x2ECC71,
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"Member #{member.guild.member_count}")
        try:
            await channel.send(embed=embed)
        except discord.HTTPException as exc:
            print(f"welcome failed: {exc!r}", flush=True)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if member.guild.id != config.GUILD_ID:
            return
        channel = member.guild.get_channel(config.CHANNELS["good_bye"])
        if not channel:
            return
        embed = discord.Embed(
            description=config.GOODBYE_TEXT.format(user=str(member)),
            color=0xE74C3C,
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        try:
            await channel.send(embed=embed)
        except discord.HTTPException as exc:
            print(f"goodbye failed: {exc!r}", flush=True)


async def setup(bot):
    await bot.add_cog(Welcome(bot))
