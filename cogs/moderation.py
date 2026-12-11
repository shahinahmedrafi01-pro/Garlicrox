"""Moderation commands: jail / blacklist (custom role logic) plus
ban, kick, timeout and warn. Case records are written as embeds in
the logs channel (footer marker "garlicrox-case").
"""
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands

import config
import storage

RESTORE_KEYS = ("verified", "member", "announcement_ping", "giveaway_ping", "yt_upload_ping")


def staff_only():
    async def predicate(interaction: discord.Interaction) -> bool:
        perms = interaction.user.guild_permissions
        return perms.administrator or perms.ban_members or perms.kick_members
    return app_commands.check(predicate)


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def _dm(self, member: discord.Member, text: str):
        try:
            await member.send(text)
        except discord.Forbidden:
            pass

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="jail", description="Jail a member (read-only)")
    @staff_only()
    async def jail(self, interaction: discord.Interaction, member: discord.Member,
                   reason: str = "No reason given"):
        await interaction.response.defer()
        jailed = interaction.guild.get_role(config.ROLES["jailed"])
        await member.add_roles(jailed, reason=reason)
        await storage.log_case(interaction.guild, "jail", member, interaction.user, reason)
        await self._dm(member, f"🔒 You were jailed in Garlicrox.to.\n**Reason:** {reason}\n"
                               "You can appeal in the jail channel.")
        await interaction.followup.send(f"🔒 Jailed {member.mention} — {reason}")

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="unjail", description="Release a jailed member")
    @staff_only()
    async def unjail(self, interaction: discord.Interaction, member: discord.Member):
        await interaction.response.defer()
        jailed = interaction.guild.get_role(config.ROLES["jailed"])
        await member.remove_roles(jailed, reason="Unjailed by staff")
        await storage.log_case(interaction.guild, "unjail", member, interaction.user, "")
        await interaction.followup.send(f"🔓 Unjailed {member.mention}")

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="blacklist", description="Blacklist a member (removes member roles)")
    @staff_only()
    async def blacklist(self, interaction: discord.Interaction, member: discord.Member,
                        reason: str = "No reason given"):
        await interaction.response.defer()
        guild = interaction.guild
        removed = []
        for key in RESTORE_KEYS:
            role = guild.get_role(config.ROLES[key])
            if role and role in member.roles:
                removed.append(role)
        if removed:
            await member.remove_roles(*removed, reason="Blacklisted")
        await member.add_roles(guild.get_role(config.ROLES["blacklisted"]), reason=reason)
        await storage.log_case(
            guild, "blacklist", member, interaction.user, reason,
            extra={"Removed role IDs": ",".join(str(r.id) for r in removed) or "-"},
        )
        await self._dm(member, f"⛔ You were blacklisted in Garlicrox.to.\n**Reason:** {reason}")
        await interaction.followup.send(f"⛔ Blacklisted {member.mention} — {reason}")

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="unblacklist", description="Remove blacklist (restores member roles)")
    @staff_only()
    async def unblacklist(self, interaction: discord.Interaction, member: discord.Member):
        await interaction.response.defer()
        guild = interaction.guild
        await member.remove_roles(guild.get_role(config.ROLES["blacklisted"]),
                                  reason="Unblacklisted")
        restore_ids = await self._last_blacklist_roles(guild, member.id)
        if not restore_ids:
            restore_ids = [config.ROLES[k] for k in ("verified", "member")]
        roles = [guild.get_role(r) for r in restore_ids if guild.get_role(r)]
        if roles:
            await member.add_roles(*roles, reason="Unblacklisted")
        await storage.log_case(guild, "unblacklist", member, interaction.user, "")
        await interaction.followup.send(f"✅ Unblacklisted {member.mention}")

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="ban", description="Ban a member")
    @staff_only()
    async def ban(self, interaction: discord.Interaction, member: discord.Member,
                  reason: str = "No reason given"):
        await interaction.response.defer()
        await self._dm(member, f"🔨 You were banned from Garlicrox.to.\n**Reason:** {reason}")
        await member.ban(reason=reason)
        await storage.log_case(interaction.guild, "ban", member, interaction.user, reason)
        await interaction.followup.send(f"🔨 Banned {member.mention} — {reason}")

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="kick", description="Kick a member")
    @staff_only()
    async def kick(self, interaction: discord.Interaction, member: discord.Member,
                   reason: str = "No reason given"):
        await interaction.response.defer()
        await self._dm(member, f"👢 You were kicked from Garlicrox.to.\n**Reason:** {reason}")
        await member.kick(reason=reason)
        await storage.log_case(interaction.guild, "kick", member, interaction.user, reason)
        await interaction.followup.send(f"👢 Kicked {member.mention} — {reason}")

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="timeout", description="Timeout a member (minutes)")
    @staff_only()
    async def timeout(self, interaction: discord.Interaction, member: discord.Member,
                      minutes: int, reason: str = "No reason given"):
        await interaction.response.defer()
        minutes = max(1, min(minutes, 40320))  # Discord max: 28 days
        await member.timeout(timedelta(minutes=minutes), reason=reason)
        await storage.log_case(interaction.guild, "timeout", member, interaction.user,
                               f"{reason} ({minutes} min)")
        await self._dm(member, f"⏱️ You were timed out in Garlicrox.to for {minutes} minutes.\n"
                               f"**Reason:** {reason}")
        await interaction.followup.send(
            f"⏱️ Timed out {member.mention} for {minutes} min — {reason}")

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="warn", description="Warn a member (DM + case record)")
    @staff_only()
    async def warn(self, interaction: discord.Interaction, member: discord.Member,
                   reason: str = "No reason given"):
        await interaction.response.defer()
        await storage.log_case(interaction.guild, "warn", member, interaction.user, reason)
        await self._dm(member, f"⚠️ You received a warning in Garlicrox.to.\n**Reason:** {reason}")
        await interaction.followup.send(f"⚠️ Warned {member.mention} — {reason}")

    async def _last_blacklist_roles(self, guild: discord.Guild, user_id: int):
        channel = guild.get_channel(config.CHANNELS["logs"])
        if channel is None:
            return []
        async for msg in channel.history(limit=300):
            if not msg.embeds:
                continue
            emb = msg.embeds[0]
            if not emb.footer or "garlicrox-case" not in (emb.footer.text or ""):
                continue
            if emb.title != "Case: blacklist":
                continue
            fields = {f.name: f.value for f in emb.fields}
            if f"({user_id})" not in (fields.get("User") or ""):
                continue
            raw = fields.get("Removed role IDs") or ""
            return [int(x) for x in raw.split(",") if x.strip().isdigit()]
        return []


async def setup(bot):
    await bot.add_cog(Moderation(bot))
