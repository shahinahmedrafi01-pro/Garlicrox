"""Welcome and goodbye messages (HavenCraft-style layout)."""
import base64
import io
import os

import discord
from discord.ext import commands

import config

BANNER_B64_PATH = os.path.join(
    os.path.dirname(__file__), "..", "assets", "banner_b64.txt"
)


def _banner_file():
    try:
        with open(BANNER_B64_PATH) as fh:
            data = base64.b64decode(fh.read().strip())
    except (OSError, ValueError):
        return None
    return discord.File(io.BytesIO(data), filename="welcome_banner.jpg")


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
        rules = member.guild.get_channel(config.CHANNELS["rules"])
        chat = member.guild.get_channel(config.CHANNELS["global_chat"])
        embed = discord.Embed(
            description=(
                "## 🎬 WELCOME TO GARLICROX.TO 🎬\n"
                f"👤 Hello!\n{member.mention}"
            ),
            color=0x14B8CC,
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(
            name="📋 GET STARTED:",
            value=(
                f"📜 {rules.mention if rules else '#rules'}\n"
                f"💬 {chat.mention if chat else '#global-chat'}"
            ),
            inline=False,
        )
        embed.add_field(
            name="​",
            value="⚠️ *Read rules first!*\n\n🎮 GL HF!",
            inline=False,
        )
        file = _banner_file()
        if file:
            embed.set_image(url="attachment://welcome_banner.jpg")
        else:
            print("welcome banner file missing/unreadable", flush=True)
        try:
            await channel.send(embed=embed, file=file)
        except discord.HTTPException as exc:
            print(f"welcome failed: {exc!r}", flush=True)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if member.guild.id != config.GUILD_ID:
            return
        channel = member.guild.get_channel(config.CHANNELS["good_bye"])
        if not channel:
            return
        name = member.display_name
        embed = discord.Embed(
            description=f"**{name} left.**\n\nThank you {name} for being our member ❤️",
            color=0x14B8CC,
        )
        try:
            await channel.send(embed=embed)
        except discord.HTTPException as exc:
            print(f"goodbye failed: {exc!r}", flush=True)


async def setup(bot):
    await bot.add_cog(Welcome(bot))
