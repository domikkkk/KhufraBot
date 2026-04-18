import discord
from discord.ui import View
from typing import List
from Ikariam import Player
import random
from datetime import datetime


def format_(p: Player) -> str:
    return (
        f"{list(set(['{}:{}'.format(city.pos.x, city.pos.y) for city in p.cities]))}"
    )


def chunk_players(players: List[Player], size=25):
    for i in range(0, len(players), size):
        yield players[i:i+size]


class PlayersView(View):
    def __init__(self, interaction: discord.Interaction, players: List[Player], tag:str):
        super().__init__(timeout=None)
        self.interaction: discord.Interaction = interaction
        self.tag=tag
        self.pages = list(chunk_players(players))
        self.page = 0
        self.message = None

    def get_embed(self):
        embed = discord.Embed(
            title=f"Gracze sojuszu [{self.tag}] — strona {self.page+1}/{len(self.pages)}",
            color= (lambda: random.randint(0, 0xffffff)%(0xffffff+1))(),
            timestamp=datetime.now()
        )
        for a in self.pages[self.page]:
            embed.add_field(
                name=f"{a.name}",
                value=format_(a),
                inline=False
            )
        return embed

    async def send(self):
        if not self.pages:   # <-- PUSTA LISTA
            await self.interaction.followup.send(
                f"Sojusz [{self.tag}] może nie istnieć",
                ephemeral=True
            )
            return

        self.message = await self.interaction.followup.send(
            embed=self.get_embed(),
            view=self
        )

    @discord.ui.button(label="◀️", style=discord.ButtonStyle.secondary)
    async def prev(self, interaction: discord.Interaction, button):
        self.page = (self.page - 1) % len(self.pages)
        await interaction.response.edit_message(
            embed=self.get_embed(),
            view=self
        )

    @discord.ui.button(label="▶️", style=discord.ButtonStyle.secondary)
    async def next(self, interaction: discord.Interaction, button):
        self.page = (self.page + 1) % len(self.pages)
        await interaction.response.edit_message(
            embed=self.get_embed(),
            view=self
        )
