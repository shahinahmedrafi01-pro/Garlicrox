"""Moderation commands: ban/unban, mute/unmute (timeout), warn, kick,
jail/unjail and blacklist/unblacklist (custom role logic).

Durations use a simple format: 30min, 2h, 1d, 1w, 1m (month = 30 days),
1y (year = 365 days). Combinations like 1d12h also work. No duration on
ban/jail/blacklist means permanent until lifted by staff. Timed cases
store an "Expires" field in their logs-channel case embed; a background
loop lifts them when the time runs out (survives restarts).
"""
import asyncio
import re
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

import config
import storage

RESTORE_KEYS = ("verified", "member", "announcement_ping", "giveaway_ping", "yt_upload_ping")

_UNIT_SECONDS = {
    "min": 60,
    "h": 3600,
    "d": 86400,
    "w": 7 * 86400,
    "m": 30 * 86400,   # month
    "y": 365 * 86400,  # year
}

TIME_HELP = "Optional time: 30min, 2h, 1d, 1w, 1m (month), 1y (year). Empty = permanent."


def parse_duration(text: str | None) -> timedelta | None:
    if not text:
        return None
    text = text.strip().lower().replace(" ", "")
    if not text:
        return None
    parts = re.findall(r"(\d+)(min|h|d|w|m|y)", text)
    if not parts or "".join(f"{n}{u}" for n, u in parts) != text:
        return None
    seconds = sum(int(n) * _UNIT_SECONDS[u] for n, u in parts)
    return timedelta(seconds=seconds) if seconds > 0 else None


def fmt_duration(delta: timedelta) -> str:
    seconds = int(delta.total_seconds())
    for unit, size in (("y", 365 * 86400), ("m", 30 * 86400), ("w", 7 * 86400),
                       ("d", 86400), ("h", 3600), ("min", 60)):
        if seconds >= size and seconds % size == 0:
            return f"{seconds // size}{unit}"
    return f"{max(1, seconds // 60)}min"


def staff_only():
    async def predicate(interaction: discord.Interaction) -> bool:
        perms = interaction.user.guild_permissions
        return perms.administrator or perms.ban_members or perms.kick_members
    return app_commands.check(predicate)


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._expiry_task = None

    async def cog_load(self):
        self._expiry_task = asyncio.create_task(self._expiry_loop())

    async def cog_unload(self):
        if self._expiry_task:
            self._expiry_task.cancel()

    async def _dm(self, member, text: str):
        try:
            await member.send(text)
        except (discord.Forbidden, discord.HTTPException):
            pass

    async def _open_case_thread(self, guild, channel_key, member, title, body):
        """Private thread visible only to this member + staff."""
        channel = guild.get_channel(config.CHANNELS[channel_key])
        if channel is None:
            return None
        try:
            thread = await channel.create_thread(
                name=f"{title}-{member.name}"[:100],
                type=discord.ChannelType.private_thread,
                invitable=False,
                reason="Garlicrox moderation case",
            )
            await thread.add_user(member)
            embed = discord.Embed(description=body, color=0xE74C3C)
            embed.set_footer(text="garlicrox-case-thread")
            await thread.send(content=member.mention, embed=embed)
            return thread
        except discord.HTTPException as exc:
            print(f"case thread failed: {exc!r}", flush=True)
            return None

    async def _close_case_thread(self, guild, member, action):
        thread_id = await self._last_case_field(guild, action, member.id, "Thread ID")
        if not thread_id or not thread_id.isdigit():
            return
        thread = guild.get_thread(int(thread_id))
        if thread is None:
            try:
                thread = await guild.fetch_channel(int(thread_id))
            except discord.HTTPException:
                return
        try:
            await thread.remove_user(member)
            await thread.edit(archived=True, locked=True, reason="Case closed")
        except discord.HTTPException as exc:
            print(f"close thread failed: {exc!r}", flush=True)

    async def _last_case_field(self, guild, action, user_id, field_name):
        channel = guild.get_channel(config.CHANNELS["logs"])
        if channel is None:
            return None
        async for msg in channel.history(limit=300):
            if not msg.embeds:
                continue
            emb = msg.embeds[0]
            if not emb.footer or "garlicrox-case" not in (emb.footer.text or ""):
                continue
            if emb.title != f"Case: {action}":
                continue
            fields = {f.name: f.value for f in emb.fields}
            if f"({user_id})" not in (fields.get("User") or ""):
                continue
            return fields.get(field_name)
        return None

    def _expiry_extra(self, duration: timedelta | None) -> dict:
        if not duration:
            return {}
        expires = datetime.now(timezone.utc) + duration
        return {"Expires": expires.isoformat(), "Duration": fmt_duration(duration)}

    # ------------------------------------------------------------- ban
    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="ban", description="Ban a member (optional time = tempban)")
    @app_commands.describe(member="Member to ban", reason="Reason (optional)", time=TIME_HELP)
    @staff_only()
    async def ban(self, interaction: discord.Interaction, member: discord.Member,
                  reason: str = "No reason given", time: str = ""):
        await interaction.response.defer()
        duration = parse_duration(time)
        if time and duration is None:
            await interaction.followup.send(
                "⚠️ Invalid time format. Use like `1d`, `1w`, `1m`, `1y`, `2h`, `30min`.")
            return
        until = f" for {fmt_duration(duration)}" if duration else " permanently"
        await self._dm(member, f"🔨 You were banned from Garlicrox.to{until}.\n**Reason:** {reason}")
        await member.ban(reason=reason)
        await storage.log_case(interaction.guild, "ban", member, interaction.user, reason,
                               extra=self._expiry_extra(duration))
        await interaction.followup.send(f"🔨 Banned {member.mention}{until} — {reason}")

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="unban", description="Unban a user")
    @app_commands.describe(user="User to unban", reason="Reason (optional)")
    @staff_only()
    async def unban(self, interaction: discord.Interaction, user: discord.User,
                    reason: str = "Unbanned by staff"):
        await interaction.response.defer()
        try:
            await interaction.guild.unban(user, reason=reason)
        except discord.NotFound:
            await interaction.followup.send(f"⚠️ {user.mention} is not banned.")
            return
        await storage.log_case(interaction.guild, "unban", user, interaction.user, reason)
        await interaction.followup.send(f"✅ Unbanned {user.mention}")

    # ------------------------------------------------------------ mute
    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="mute", description="Mute a member (timeout)")
    @app_commands.describe(member="Member to mute", time="Time: 30min, 2h, 1d, 1w, 1m (max 28d). Empty = 28 days.",
                           reason="Reason (optional)")
    @staff_only()
    async def mute(self, interaction: discord.Interaction, member: discord.Member,
                   time: str = "", reason: str = "No reason given"):
        await interaction.response.defer()
        duration = parse_duration(time)
        if time and duration is None:
            await interaction.followup.send(
                "⚠️ Invalid time format. Use like `30min`, `2h`, `1d`, `1w`, `1m`.")
            return
        if duration is None:
            duration = timedelta(days=28)
        duration = min(duration, timedelta(days=28))  # Discord timeout maximum
        await member.timeout(duration, reason=reason)
        await storage.log_case(interaction.guild, "mute", member, interaction.user,
                               f"{reason} ({fmt_duration(duration)})")
        await self._dm(member, f"🔇 You were muted in Garlicrox.to for {fmt_duration(duration)}.\n"
                               f"**Reason:** {reason}")
        await interaction.followup.send(
            f"🔇 Muted {member.mention} for {fmt_duration(duration)} — {reason}")

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="unmute", description="Remove a mute (timeout)")
    @app_commands.describe(member="Member to unmute", reason="Reason (optional)")
    @staff_only()
    async def unmute(self, interaction: discord.Interaction, member: discord.Member,
                     reason: str = "Unmuted by staff"):
        await interaction.response.defer()
        await member.timeout(None, reason=reason)
        await storage.log_case(interaction.guild, "unmute", member, interaction.user, reason)
        await interaction.followup.send(f"🔊 Unmuted {member.mention}")

    # ------------------------------------------------------------ warn
    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="warn", description="Warn a member (DM + case record)")
    @app_commands.describe(member="Member to warn", reason="Reason (required - sent to the member's inbox)")
    @staff_only()
    async def warn(self, interaction: discord.Interaction, member: discord.Member,
                   reason: str):
        await interaction.response.defer()
        await storage.log_case(interaction.guild, "warn", member, interaction.user, reason)
        await self._dm(member, f"⚠️ You received a warning in Garlicrox.to.\n**Reason:** {reason}")
        await interaction.followup.send(f"⚠️ Warned {member.mention} — {reason}")

    # ------------------------------------------------------------ kick
    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="kick", description="Kick a member")
    @app_commands.describe(member="Member to kick", reason="Reason (optional)")
    @staff_only()
    async def kick(self, interaction: discord.Interaction, member: discord.Member,
                   reason: str = "No reason given"):
        await interaction.response.defer()
        await self._dm(member, f"👢 You were kicked from Garlicrox.to.\n**Reason:** {reason}")
        await member.kick(reason=reason)
        await storage.log_case(interaction.guild, "kick", member, interaction.user, reason)
        await interaction.followup.send(f"👢 Kicked {member.mention} — {reason}")

    # ------------------------------------------------------------ jail
    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="jail", description="Jail a member (read-only, optional time)")
    @app_commands.describe(member="Member to jail", reason="Reason (optional)", time=TIME_HELP)
    @staff_only()
    async def jail(self, interaction: discord.Interaction, member: discord.Member,
                   reason: str = "No reason given", time: str = ""):
        await interaction.response.defer()
        duration = parse_duration(time)
        if time and duration is None:
            await interaction.followup.send(
                "⚠️ Invalid time format. Use like `1d`, `1w`, `1m`, `1y`, `2h`, `30min`.")
            return
        jailed = interaction.guild.get_role(config.ROLES["jailed"])
        await member.add_roles(jailed, reason=reason)
        until = f" for {fmt_duration(duration)}" if duration else ""
        thread = await self._open_case_thread(
            interaction.guild, "jail", member, "jail",
            f"🔒 **You were jailed in Garlicrox.to{until}.**\n"
            f"**Reason:** {reason}\n\n"
            "This thread is private — only you and staff can see it. "
            "You can appeal here.",
        )
        extra = self._expiry_extra(duration)
        if thread:
            extra["Thread ID"] = str(thread.id)
        await storage.log_case(interaction.guild, "jail", member, interaction.user, reason,
                               extra=extra)
        await self._dm(member, f"🔒 You were jailed in Garlicrox.to{until}.\n**Reason:** {reason}\n"
                               "You can appeal in the jail channel.")
        await interaction.followup.send(f"🔒 Jailed {member.mention}{until} — {reason}")

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="unjail", description="Release a jailed member")
    @staff_only()
    async def unjail(self, interaction: discord.Interaction, member: discord.Member):
        await interaction.response.defer()
        await self._release_jail(interaction.guild, member, interaction.user, "Unjailed by staff")
        await interaction.followup.send(f"🔓 Unjailed {member.mention}")

    async def _release_jail(self, guild, member, moderator, reason):
        jailed = guild.get_role(config.ROLES["jailed"])
        if jailed and jailed in member.roles:
            await member.remove_roles(jailed, reason=reason)
        await self._close_case_thread(guild, member, "jail")
        await storage.log_case(guild, "unjail", member, moderator, reason)

    # ------------------------------------------------------- blacklist
    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="blacklist", description="Blacklist a member (removes member roles, optional time)")
    @app_commands.describe(member="Member to blacklist", reason="Reason (optional)", time=TIME_HELP)
    @staff_only()
    async def blacklist(self, interaction: discord.Interaction, member: discord.Member,
                        reason: str = "No reason given", time: str = ""):
        await interaction.response.defer()
        duration = parse_duration(time)
        if time and duration is None:
            await interaction.followup.send(
                "⚠️ Invalid time format. Use like `1d`, `1w`, `1m`, `1y`, `2h`, `30min`.")
            return
        guild = interaction.guild
        removed = []
        for key in RESTORE_KEYS:
            role = guild.get_role(config.ROLES[key])
            if role and role in member.roles:
                removed.append(role)
        if removed:
            await member.remove_roles(*removed, reason="Blacklisted")
        await member.add_roles(guild.get_role(config.ROLES["blacklisted"]), reason=reason)
        until = f" for {fmt_duration(duration)}" if duration else ""
        thread = await self._open_case_thread(
            guild, "blacklist", member, "blacklist",
            f"⛔ **You were blacklisted in Garlicrox.to{until}.**\n"
            f"**Reason:** {reason}\n\n"
            "This thread is private — only you and staff can see it. "
            "You can appeal here.",
        )
        extra = {"Removed role IDs": ",".join(str(r.id) for r in removed) or "-"}
        extra.update(self._expiry_extra(duration))
        if thread:
            extra["Thread ID"] = str(thread.id)
        await storage.log_case(guild, "blacklist", member, interaction.user, reason, extra=extra)
        await self._dm(member, f"⛔ You were blacklisted in Garlicrox.to{until}.\n**Reason:** {reason}")
        await interaction.followup.send(f"⛔ Blacklisted {member.mention}{until} — {reason}")

    @app_commands.default_permissions(administrator=True)
    @app_commands.command(name="unblacklist", description="Remove blacklist (restores member roles)")
    @staff_only()
    async def unblacklist(self, interaction: discord.Interaction, member: discord.Member):
        await interaction.response.defer()
        await self._release_blacklist(interaction.guild, member, interaction.user, "Unblacklisted")
        await interaction.followup.send(f"✅ Unblacklisted {member.mention}")

    async def _release_blacklist(self, guild, member, moderator, reason):
        blacklisted = guild.get_role(config.ROLES["blacklisted"])
        if blacklisted and blacklisted in member.roles:
            await member.remove_roles(blacklisted, reason=reason)
        restore_ids = await self._last_blacklist_roles(guild, member.id)
        if not restore_ids:
            restore_ids = [config.ROLES[k] for k in ("verified", "member")]
        roles = [guild.get_role(r) for r in restore_ids if guild.get_role(r)]
        if roles:
            await member.add_roles(*roles, reason=reason)
        await self._close_case_thread(guild, member, "blacklist")
        await storage.log_case(guild, "unblacklist", member, moderator, reason)

    # --------------------------------------------------------- expiry
    async def _expiry_loop(self):
        await self.bot.wait_until_ready()
        while True:
            try:
                await self._lift_expired()
            except Exception as exc:
                print(f"expiry loop: {exc!r}", flush=True)
            await asyncio.sleep(60)

    async def _lift_expired(self):
        guild = self.bot.get_guild(config.GUILD_ID)
        if not guild:
            return
        channel = guild.get_channel(config.CHANNELS["logs"])
        if channel is None:
            return
        cases = []  # (created_at, action, user_id, expires)
        async for msg in channel.history(limit=300):
            if not msg.embeds:
                continue
            emb = msg.embeds[0]
            if not emb.footer or "garlicrox-case" not in (emb.footer.text or ""):
                continue
            if not (emb.title or "").startswith("Case: "):
                continue
            fields = {f.name: f.value for f in emb.fields}
            m = re.search(r"\((\d+)\)", fields.get("User") or "")
            if not m:
                continue
            expires = None
            if fields.get("Expires"):
                try:
                    expires = datetime.fromisoformat(fields["Expires"])
                except ValueError:
                    pass
            cases.append((msg.created_at, emb.title[6:], int(m.group(1)), expires))
        now = datetime.now(timezone.utc)
        lifts = {"ban": "unban", "jail": "unjail", "blacklist": "unblacklist"}
        for created, action, user_id, expires in cases:
            if action not in lifts or not expires or expires > now:
                continue
            already = any(
                a == lifts[action] and uid == user_id and c > created
                for c, a, uid, _ in cases
            )
            if already:
                continue
            try:
                if action == "ban":
                    user = await self.bot.fetch_user(user_id)
                    await guild.unban(user, reason="Tempban expired")
                    await storage.log_case(guild, "unban", user, guild.me, "Tempban expired (auto)")
                else:
                    member = guild.get_member(user_id)
                    if member is None:
                        continue
                    if action == "jail":
                        await self._release_jail(guild, member, guild.me, "Jail time expired (auto)")
                    else:
                        await self._release_blacklist(guild, member, guild.me,
                                                      "Blacklist time expired (auto)")
                print(f"auto-lifted {action} for {user_id}", flush=True)
            except discord.HTTPException as exc:
                print(f"auto-lift {action} {user_id} failed: {exc!r}", flush=True)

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
