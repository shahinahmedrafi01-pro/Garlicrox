"""Promotion system: sticky message + request modal + staff approve/reject.

State lives in the promo-requests channel embeds (footer marker
"garlicrox-promo"); no database file is used.
"""
import datetime
import re

import discord
from discord.ext import commands

import config
import storage

URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
MARKER = "garlicrox-promo"
BD_TZ = datetime.timezone(datetime.timedelta(hours=6))


def embed_field(embed: discord.Embed, name: str):
    for f in embed.fields:
        if f.name == name:
            return f.value
    return None


def request_data(message: discord.Message):
    """Extract request data from a staff-channel embed message."""
    if not message.embeds:
        return None
    emb = message.embeds[0]
    if not emb.footer or MARKER not in (emb.footer.text or ""):
        return None
    user_id_raw = embed_field(emb, "User ID")
    if not user_id_raw:
        return None
    return {
        "user_id": int(user_id_raw),
        "link": embed_field(emb, "Video Link"),
        "message": embed_field(emb, "Custom Message"),
        "status": embed_field(emb, "Status"),
    }


async def count_requests_today(channel: discord.TextChannel, user_id: int) -> int:
    today = datetime.datetime.now(BD_TZ).date()
    count = 0
    async for msg in channel.history(limit=300):
        data = request_data(msg)
        if not data or data["user_id"] != user_id:
            continue
        if msg.created_at.astimezone(BD_TZ).date() == today:
            count += 1
    return count


async def mark_decided(message: discord.Message, status_text: str):
    emb = message.embeds[0]
    # Replace any existing Status field.
    for i, f in enumerate(emb.fields):
        if f.name == "Status":
            emb.remove_field(i)
            break
    emb.add_field(name="Status", value=status_text, inline=False)
    await message.edit(embed=emb, view=None)


class RejectReasonSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=r) for r in config.REJECT_REASONS]
        super().__init__(placeholder="Choose a rejection reason", options=options)

    async def callback(self, interaction: discord.Interaction):
        reason = self.values[0]
        staff_message_id = self.view.staff_message_id
        if reason.startswith("Other"):
            await interaction.response.send_modal(CustomReasonModal(staff_message_id))
            return
        await finish_reject(interaction, staff_message_id, reason)


class CustomReasonModal(discord.ui.Modal, title="Rejection reason"):
    reason = discord.ui.TextInput(label="Reason", style=discord.TextStyle.paragraph, max_length=300)

    def __init__(self, staff_message_id: int):
        super().__init__()
        self.staff_message_id = staff_message_id

    async def on_submit(self, interaction: discord.Interaction):
        await finish_reject(interaction, self.staff_message_id, str(self.reason))


async def finish_reject(interaction: discord.Interaction, staff_message_id: int, reason: str):
    channel = await storage.ensure_promo_requests_channel(interaction.guild)
    try:
        message = await channel.fetch_message(staff_message_id)
    except discord.NotFound:
        await interaction.response.send_message("Request message not found.", ephemeral=True)
        return
    data = request_data(message)
    if not data or data["status"]:
        await interaction.response.send_message("This request was already decided.", ephemeral=True)
        return
    member = interaction.guild.get_member(data["user_id"])
    if member:
        try:
            await member.send(
                "❌ Your promotion request was cancelled.\n"
                f"**Reason:** {reason}\n"
                f"**Your video:** {data['link']}\n"
                "You can send a new request after improving your video."
            )
        except discord.Forbidden:
            pass
    await mark_decided(message, f"❌ Rejected by {interaction.user.mention} — {reason}")
    await interaction.response.send_message("Request rejected and member notified.", ephemeral=True)


class ReviewView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Approve", style=discord.ButtonStyle.success, custom_id="promo_approve")
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._approve(interaction, grant_editor=False)

    @discord.ui.button(label="Approve + Editor Role", style=discord.ButtonStyle.primary,
                       custom_id="promo_approve_editor")
    async def approve_editor(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._approve(interaction, grant_editor=True)

    @discord.ui.button(label="Reject", style=discord.ButtonStyle.danger, custom_id="promo_reject")
    async def reject(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = discord.ui.View(timeout=180)
        select = RejectReasonSelect()
        view.add_item(select)
        view.staff_message_id = interaction.message.id
        await interaction.response.send_message("Choose a reason:", view=view, ephemeral=True)

    async def _approve(self, interaction: discord.Interaction, grant_editor: bool):
        data = request_data(interaction.message)
        if not data or data["status"]:
            await interaction.response.send_message("This request was already decided.", ephemeral=True)
            return
        guild = interaction.guild
        channel = guild.get_channel(config.CHANNELS["promotion"])
        member = guild.get_member(data["user_id"])
        credit = f"\n\n🎬 Edit by {member.mention}" if member else ""
        if data["message"]:
            content = f"{data['message']}\n\n{data['link']}{credit}"
        else:
            content = f"{data['link']}{credit}"
        posted = await channel.send(content)
        if grant_editor and member:
            editor = guild.get_role(config.ROLES["editor"])
            if editor and editor not in member.roles:
                await member.add_roles(editor, reason="Promotion approved with Editor role")
        if member:
            try:
                await member.send(
                    f"✅ Your promotion was approved and posted!\n{posted.jump_url}"
                    + ("\n🎬 You also received the Editor role — great work!" if grant_editor else "")
                )
            except discord.Forbidden:
                pass
        await mark_decided(interaction.message,
                           f"✅ Approved by {interaction.user.mention} — {posted.jump_url}")
        await interaction.response.send_message("Approved and posted.", ephemeral=True)


class RequestModal(discord.ui.Modal, title="Promotion Request"):
    video_link = discord.ui.TextInput(label="Video Link", placeholder="https://youtube.com/...", max_length=300)
    custom_message = discord.ui.TextInput(
        label="Custom Message (optional)", required=False,
        style=discord.TextStyle.paragraph, max_length=500,
        placeholder="Write something about your video (optional)",
    )

    async def on_submit(self, interaction: discord.Interaction):
        link = str(self.video_link).strip()
        if not URL_RE.match(link):
            await interaction.response.send_message(
                "❌ Please enter a valid video link (starting with https://).", ephemeral=True)
            return
        staff_channel = await storage.ensure_promo_requests_channel(interaction.guild)
        if await count_requests_today(staff_channel, interaction.user.id) >= config.PROMO_DAILY_LIMIT:
            await interaction.response.send_message(
                f"❌ You reached today's limit of {config.PROMO_DAILY_LIMIT} promotion requests. Try again tomorrow.",
                ephemeral=True)
            return
        message = str(self.custom_message).strip() or None
        embed = discord.Embed(title="📩 Promotion Request", color=0xFFB800,
                              timestamp=discord.utils.utcnow())
        embed.add_field(name="Member", value=interaction.user.mention, inline=True)
        embed.add_field(name="User ID", value=str(interaction.user.id), inline=True)
        embed.add_field(name="Video Link", value=link, inline=False)
        if message:
            embed.add_field(name="Custom Message", value=message, inline=False)
        embed.set_footer(text=MARKER)
        await staff_channel.send(embed=embed, view=ReviewView())
        await interaction.response.send_message(
            "✅ Your promotion request was sent to staff for review.", ephemeral=True)


class StickyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Send Promotion Request", style=discord.ButtonStyle.primary,
                       emoji="📩", custom_id="promo_request_start")
    async def request(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RequestModal())


class Promo(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._sticky_lock = False
        self._ready_done = False

    async def cog_load(self):
        self.bot.add_view(StickyView())
        self.bot.add_view(ReviewView())

    async def refresh_sticky(self, channel: discord.TextChannel):
        if self._sticky_lock:
            return
        self._sticky_lock = True
        try:
            old = await storage.find_bot_message(channel, "garlicrox-sticky")
            if old:
                try:
                    await old.delete()
                except discord.NotFound:
                    pass
            embed = discord.Embed(description=config.STICKY_TEXT, color=0xFFB800)
            embed.set_footer(text="garlicrox-sticky")
            await channel.send(embed=embed, view=StickyView())
        finally:
            self._sticky_lock = False

    @commands.Cog.listener()
    async def on_ready(self):
        if self._ready_done:
            return
        guild = self.bot.get_guild(config.GUILD_ID)
        if guild:
            await storage.ensure_promo_requests_channel(guild)
            channel = guild.get_channel(config.CHANNELS["promotion"])
            if channel:
                existing = await storage.find_bot_message(channel, "garlicrox-sticky")
                if not existing:
                    await self.refresh_sticky(channel)
            self._ready_done = True

        self._ready_done = True
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.channel.id != config.CHANNELS["promotion"]:
            return
        # Keep the sticky at the very bottom: any new message (including the
        # bot's own approved promo posts) pushes it down again. Skip only
        # the sticky message itself to avoid a loop.
        if storage.is_marker(message, "garlicrox-sticky"):
            return
        await self.refresh_sticky(message.channel)


async def setup(bot):
    await bot.add_cog(Promo(bot))
