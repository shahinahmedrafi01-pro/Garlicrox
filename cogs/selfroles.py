"""Self-role buttons: games (toggle) + software (max 2)."""
import asyncio

import discord
from discord.ext import commands

import config
import storage


class GameButton(discord.ui.Button):
    def __init__(self, label: str, role_id: int, emoji: str):
        super().__init__(label=label, emoji=emoji, style=discord.ButtonStyle.secondary,
                         custom_id=f"selfrole_game_{role_id}")
        self.role_id = role_id

    async def callback(self, interaction: discord.Interaction):
        role = interaction.guild.get_role(self.role_id)
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role, reason="Self-role toggle")
            await interaction.response.send_message(f"Removed {role.name}", ephemeral=True)
        else:
            await interaction.user.add_roles(role, reason="Self-role toggle")
            await interaction.response.send_message(f"Added {role.name} ✅", ephemeral=True)


class SoftwareSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=name) for name in config.SOFTWARE_ROLES]
        super().__init__(placeholder=f"Pick up to {config.SOFTWARE_MAX} editing software",
                         options=options, min_values=0, max_values=config.SOFTWARE_MAX,
                         custom_id="selfrole_software")

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        chosen = {config.SOFTWARE_ROLES[name] for name in self.values}
        all_sw = set(config.SOFTWARE_ROLES.values())
        current = {r.id for r in interaction.user.roles} & all_sw
        to_add = [guild.get_role(r) for r in chosen - current]
        to_remove = [guild.get_role(r) for r in current - chosen]
        if to_add:
            await interaction.user.add_roles(*to_add, reason="Self-role software")
        if to_remove:
            await interaction.user.remove_roles(*to_remove, reason="Self-role software")
        names = ", ".join(self.values) if self.values else "none"
        await interaction.response.send_message(f"Your software roles: {names} ✅", ephemeral=True)


class SelfRolesView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(GameButton("Minecraft", config.ROLES["minecraft"], "⛏️"))
        self.add_item(GameButton("Roblox", config.ROLES["roblox"], "🎮"))
        self.add_item(GameButton("Gamer", config.ROLES["gamer"], "🕹️"))
        self.add_item(SoftwareSelect())


class SelfRoles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._ready_done = False

    async def cog_load(self):
        self.bot.add_view(SelfRolesView())
        self._post_task = asyncio.create_task(self._post_loop())

    async def _post_loop(self):
        await self.bot.wait_until_ready()
        while not self._ready_done:
            try:
                await self._post_once()
            except Exception as exc:
                print(f"selfroles post retry: {exc!r}", flush=True)
            if not self._ready_done:
                await asyncio.sleep(60)

    async def _post_once(self):
        guild = self.bot.get_guild(config.GUILD_ID)
        if not guild:
            return
        channel = await storage.ensure_setup_channel(guild)
        existing = await storage.find_bot_message(channel, "garlicrox-selfroles")
        if existing:
            self._ready_done = True
            return
        embed = discord.Embed(
            title="🎮 Pick your roles",
            description=(
                "Click a game button to add or remove that role.\n"
                f"🎬 **Editing software** — pick up to {config.SOFTWARE_MAX} from the menu."
            ),
            color=0x9B59B6,
        )
        embed.set_footer(text="garlicrox-selfroles")
        await channel.send(embed=embed, view=SelfRolesView())
        self._ready_done = True


async def setup(bot):
    await bot.add_cog(SelfRoles(bot))
