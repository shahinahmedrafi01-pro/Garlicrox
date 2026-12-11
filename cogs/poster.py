"""Staff tool: post text/files through the bot (/post) and edit bot posts."""
import discord
from discord import app_commands
from discord.ext import commands


class EditPostModal(discord.ui.Modal, title="Edit Bot Post"):
    def __init__(self, message: discord.Message):
        super().__init__()
        self.message = message
        self.text = discord.ui.TextInput(
            label="Message text",
            style=discord.TextStyle.paragraph,
            default=message.content or "",
            required=False,
            max_length=2000,
        )
        self.add_item(self.text)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            await self.message.edit(content=self.text.value or None)
        except discord.HTTPException as exc:
            await interaction.followup.send(f"Edit failed: {exc}", ephemeral=True)
            return
        await interaction.followup.send("Post updated.", ephemeral=True)


class Poster(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.edit_menu = app_commands.ContextMenu(
            name="Edit Bot Post", callback=self.edit_post
        )
        self.edit_menu.default_permissions = discord.Permissions(administrator=True)
        bot.tree.add_command(self.edit_menu)

    async def cog_unload(self):
        self.bot.tree.remove_command(self.edit_menu.name, type=self.edit_menu.type)

    async def edit_post(
        self, interaction: discord.Interaction, message: discord.Message
    ):
        if message.author.id != self.bot.user.id:
            await interaction.response.send_message(
                "Only the bot's own posts can be edited this way.", ephemeral=True
            )
            return
        await interaction.response.send_modal(EditPostModal(message))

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
