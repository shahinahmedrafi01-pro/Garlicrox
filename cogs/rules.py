"""Rules dropdown in the rules channel (Febro-style)."""
import discord
from discord.ext import commands

import config
import storage

LABELS = {
    "chat": "💬 Chat Rules",
    "voice": "🎙️ Voice Rules",
    "staff": "🛡️ Staff Rules",
}


class RulesSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=label, value=key) for key, label in LABELS.items()]
        super().__init__(placeholder="Select rules to read", options=options,
                         custom_id="rules_select")

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_message(config.RULES[self.values[0]], ephemeral=True)


class RulesView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(RulesSelect())


class Rules(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._ready_done = False

    async def cog_load(self):
        self.bot.add_view(RulesView())

    @commands.Cog.listener()
    async def on_ready(self):
        if self._ready_done:
            return
        guild = self.bot.get_guild(config.GUILD_ID)
        if not guild:
            return
        channel = guild.get_channel(config.CHANNELS["rules"])
        if not channel:
            return
        existing = await storage.find_bot_message(channel, "garlicrox-rules")
        if existing:
            self._ready_done = True
            return
        embed = discord.Embed(
            title="📜 Server Rules",
            description="Welcome to **Garlicrox.to**! Please read our rules.\n"
                        "Use the menu below to read each section.",
            color=0x14B8CC,
        )
        embed.set_footer(text="garlicrox-rules")
        await channel.send(embed=embed, view=RulesView())
        self._ready_done = True


async def setup(bot):
    await bot.add_cog(Rules(bot))
