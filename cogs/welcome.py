"""Welcome and goodbye messages (HavenCraft-style layout)."""
import os

import discord
from discord.ext import commands

import config

BANNER_PATH = os.path.join(os.path.dirname(__file__), "..", "assets", "welcome_banner.png")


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
            title="⚔️ WELCOME TO GARLICROX.TO ⚔️",
            description=f"👤 Hello!\n{member.mention}",
            color=0x14B8CC,
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        # Spacer pushes the fields below the thumbnail so the channel
        # mentions stay on straight, full-width lines.
        embed.add_field(name="​", value="​", inline=False)
        embed.add_field(
            name="📋 GET STARTED:",
            value=(
                f"📜 Rules — {rules.mention if rules else '#rules'}\n"
                f"💬 Chat — {chat.mention if chat else '#global-chat'}"
            ),
            inline=False,
        )
        embed.add_field(
            name="​",
            value="⚠️ *Read rules first!*\n\n🎮 GL HF!",
            inline=False,
        )
        embed.set_footer(text=f"Member #{member.guild.member_count}")
        file = None
        if os.path.exists(BANNER_PATH):
            file = discord.File(BANNER_PATH, filename="welcome_banner.png")
            embed.set_image(url="attachment://welcome_banner.png")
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
