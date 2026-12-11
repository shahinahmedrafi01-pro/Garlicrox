"""Verify flow: button -> age select -> gender select -> roles."""
import asyncio

import discord
from discord.ext import commands

import config
import storage


class GenderSelect(discord.ui.Select):
    def __init__(self, age_role_id: int):
        self.age_role_id = age_role_id
        options = [discord.SelectOption(label=name) for name in config.GENDER_ROLES]
        super().__init__(placeholder="Select your gender", options=options, custom_id="verify_gender")

    async def callback(self, interaction: discord.Interaction):
        # Answer Discord immediately so the interaction never times out,
        # then do the slower role work and reply via followup.
        await interaction.response.defer(ephemeral=True)
        member = interaction.user
        guild = interaction.guild
        jailed = guild.get_role(config.ROLES["jailed"])
        blacklisted = guild.get_role(config.ROLES["blacklisted"])
        if jailed in member.roles or blacklisted in member.roles:
            await interaction.followup.send(
                "You cannot verify while jailed or blacklisted. Please open a ticket to appeal.",
                ephemeral=True,
            )
            return
        gender_role_id = config.GENDER_ROLES[self.values[0]]
        role_ids = [
            config.ROLES["verified"],
            config.ROLES["member"],
            config.ROLES["announcement_ping"],
            config.ROLES["giveaway_ping"],
            config.ROLES["yt_upload_ping"],
            self.age_role_id,
            gender_role_id,
        ]
        roles = [guild.get_role(r) for r in role_ids if guild.get_role(r)]
        await member.add_roles(*roles, reason="Garlicrox verification")
        unverified = guild.get_role(config.ROLES["unverified"])
        if unverified in member.roles:
            await member.remove_roles(unverified, reason="Verified")
        await interaction.followup.send(
            "✅ You are verified! The full server is now open for you. Enjoy Garlicrox.to! 🎉",
            ephemeral=True,
        )


class AgeSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=name) for name in config.AGE_ROLES]
        super().__init__(placeholder="Select your age group", options=options, custom_id="verify_age")

    async def callback(self, interaction: discord.Interaction):
        age_role_id = config.AGE_ROLES[self.values[0]]
        view = discord.ui.View(timeout=180)
        view.add_item(GenderSelect(age_role_id))
        await interaction.response.edit_message(content="Almost done — one more question:", view=view)


class VerifyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Verify Now", style=discord.ButtonStyle.success, custom_id="verify_start")
    async def verify(self, interaction: discord.Interaction, button: discord.ui.Button):
        member = interaction.user
        guild = interaction.guild
        if guild.get_role(config.ROLES["verified"]) in member.roles:
            await interaction.response.send_message("You are already verified ✅", ephemeral=True)
            return
        view = discord.ui.View(timeout=180)
        view.add_item(AgeSelect())
        await interaction.response.send_message("First, select your age group:", view=view, ephemeral=True)


class Verify(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._ready_done = False

    async def cog_load(self):
        self.bot.add_view(VerifyView())
        self._post_task = asyncio.create_task(self._post_loop())

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if member.bot or member.guild.id != config.GUILD_ID:
            return
        guild = member.guild
        try:
            if config.VERIFY_ENABLED:
                role = guild.get_role(config.ROLES["unverified"])
                if role and role not in member.roles:
                    await member.add_roles(role, reason="New member (unverified)")
            else:
                # Verification temporarily off: grant member roles at once.
                keys = ("verified", "member", "announcement_ping",
                        "giveaway_ping", "yt_upload_ping")
                roles = [guild.get_role(config.ROLES[k]) for k in keys
                         if guild.get_role(config.ROLES[k])]
                if roles:
                    await member.add_roles(*roles, reason="Auto-verified (verification off)")
        except discord.HTTPException as exc:
            print(f"join role failed for {member.id}: {exc!r}", flush=True)

    async def _post_loop(self):
        await self.bot.wait_until_ready()
        while not self._ready_done:
            try:
                await self._post_once()
            except Exception as exc:
                print(f"verify post retry: {exc!r}", flush=True)
            if not self._ready_done:
                await asyncio.sleep(60)

    async def _post_once(self):
        guild = self.bot.get_guild(config.GUILD_ID)
        if not guild:
            return
        channel = guild.get_channel(config.CHANNELS["verify_now"])
        if not channel:
            return
        existing = await storage.find_bot_message(channel, "garlicrox-verify")
        if existing:
            self._ready_done = True
            return
        embed = discord.Embed(description=config.VERIFY_TEXT, color=0x2ECC71)
        embed.set_footer(text="garlicrox-verify")
        await channel.send(embed=embed, view=VerifyView())
        self._ready_done = True


async def setup(bot):
    await bot.add_cog(Verify(bot))
