"""Staff tool: post text/files through the bot (/post)."""
import discord
from discord import app_commands
from discord.ext import commands


class Poster(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="post", description="Post a message or file as the bot")
    @app_commands.describe(
        channel="Channel to post in",
        message="Text to post (optional)",
        file="File, photo or video to attach (optional)",
    )
    async def post(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        message: str = "",
        file: discord.Attachment = None,
    ):
        await interaction.response.defer(ephemeral=True)
        if not message and not file:
            await interaction.followup.send(
                "Give a message, a file, or both.", ephemeral=True
            )
            return
        files = []
        if file:
            try:
                files.append(await file.to_file())
            except discord.HTTPException as exc:
                await interaction.followup.send(
                    f"Could not read that file: {exc}", ephemeral=True
                )
                return
        try:
            sent = await channel.send(content=message or None, files=files)
        except discord.HTTPException as exc:
            await interaction.followup.send(
                f"Post failed: {exc}", ephemeral=True
            )
            return
        await interaction.followup.send(
            f"Posted in {channel.mention}: {sent.jump_url}", ephemeral=True
        )


async def setup(bot):
    await bot.add_cog(Poster(bot))
