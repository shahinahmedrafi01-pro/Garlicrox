"""Discord-as-storage helpers.

Render's free filesystem is ephemeral, so the bot keeps no database file.
All state lives in Discord itself:
- pending promotion requests = bot embeds in the promo-requests channel
- case records = bot embeds in the logs channel
- sticky / verify / rules messages are found by footer markers
"""
import discord

import config


def find_category(guild: discord.Guild, keyword: str):
    for cat in guild.categories:
        if keyword.lower() in cat.name.lower():
            return cat
    return None


def find_channel_by_name(guild: discord.Guild, name_part: str):
    for ch in guild.text_channels:
        if name_part.lower() in ch.name.lower():
            return ch
    return None


async def ensure_promo_requests_channel(guild: discord.Guild):
    # Fixed channel ID first: name matching broke when the channel was
    # renamed to small-caps, which made the bot create duplicates.
    ch = guild.get_channel(config.CHANNELS.get("promo_requests", 0))
    if ch:
        return ch
    ch = find_channel_by_name(guild, "promo-requests")
    if ch:
        return ch
    staff_cat = find_category(guild, "staff")
    staff_chat = guild.get_channel(config.CHANNELS["staff_chat"])
    overwrites = {}
    if staff_chat:
        overwrites = {t: o for t, o in staff_chat.overwrites.items()}
    return await guild.create_text_channel(
        "〔📩〕・promo-requests",
        category=staff_cat,
        overwrites=overwrites,
        topic="Promotion requests waiting for staff review",
        reason="Garlicrox bot setup",
    )


async def ensure_setup_channel(guild: discord.Guild):
    ch = guild.get_channel(config.CHANNELS.get("setup", 0))
    if ch:
        return ch
    ch = find_channel_by_name(guild, "setup")
    if ch:
        return ch
    cat = find_category(guild, "dashboard") or find_category(guild, "member")
    verified = guild.get_role(config.ROLES["verified"])
    member = guild.get_role(config.ROLES["member"])
    everyone = guild.default_role
    overwrites = {
        everyone: discord.PermissionOverwrite(view_channel=False),
    }
    bot_role = guild.get_role(config.ROLES["bot"])
    if bot_role:
        overwrites[bot_role] = discord.PermissionOverwrite(
            view_channel=True, send_messages=True, embed_links=True,
            read_message_history=True,
        )
    for role in (verified, member):
        if role:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=False, read_message_history=True,
                add_reactions=True,
            )
    return await guild.create_text_channel(
        "〔🛠️〕・setup",
        category=cat,
        overwrites=overwrites,
        topic="Pick your roles here",
        reason="Garlicrox bot setup",
    )


def is_marker(message: discord.Message, marker: str) -> bool:
    """True if this message is the bot's marker message (embed footer)."""
    for emb in message.embeds:
        if emb.footer and emb.footer.text and marker in emb.footer.text:
            return True
    return marker in (message.content or "")


async def find_bot_message(channel: discord.TextChannel, marker: str, limit: int = 50):
    """Find the bot's own message whose embed footer contains marker."""
    if channel is None:
        return None
    async for msg in channel.history(limit=limit):
        if msg.author.id != channel.guild.me.id:
            continue
        for emb in msg.embeds:
            if emb.footer and emb.footer.text and marker in emb.footer.text:
                return msg
        if marker in (msg.content or ""):
            return msg
    return None


async def log_case(guild: discord.Guild, action: str, target: discord.Member,
                   moderator: discord.Member, reason: str, extra: dict | None = None):
    channel = guild.get_channel(config.CHANNELS["logs"])
    if channel is None:
        return
    embed = discord.Embed(title=f"Case: {action}", color=0x14B8CC,
                          timestamp=discord.utils.utcnow())
    embed.add_field(name="User", value=f"{target.mention} ({target.id})", inline=False)
    embed.add_field(name="Moderator", value=moderator.mention, inline=True)
    embed.add_field(name="Reason", value=reason or "-", inline=True)
    if extra:
        for k, v in extra.items():
            embed.add_field(name=k, value=str(v), inline=False)
    embed.set_footer(text="garlicrox-case")
    try:
        await channel.send(embed=embed)
    except discord.HTTPException as exc:
        print(f"log_case failed: {exc!r}", flush=True)
