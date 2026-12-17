import discord
from discord.ui import View
from discord import app_commands
from typing import List, Dict, Tuple
from Ikariam import Troops, Fleets
import random
from datetime import datetime
from dataclasses import asdict


def format_(p: Tuple[str, Troops | Fleets], units_names: List[str]) -> str:
    player_units = asdict(p[1])
    to_see = ""
    for unit_name in units_names:
        to_see += unit_name+': ' + str(player_units[unit_name]) + ", " if player_units[unit_name] != 0 else ""
    return f"{to_see[:-2]}"


def chunk_allies(allies: List[Tuple[str, Troops | Fleets]], size=25):
    for i in range(0, len(allies), size):
        yield allies[i:i+size]


class UnitsView(View):
    def __init__(self, interaction: discord.Interaction, units: Dict[str, Troops | Fleets], type_: bool, units_names: List[str]):
        super().__init__(timeout=None)
        self.interaction: discord.Interaction = interaction
        self.pages = list(chunk_allies(list(units.items())))
        self.page = 0
        self.units_names = units_names
        self.message = None
        self.title = "Ląd sojuszu" if type_ else "Flota sojuszu"

    def get_embed(self):
        embed = discord.Embed(
            title=self.title + f" — strona {self.page+1}/{len(self.pages)}",
            color= (lambda: random.randint(0, 0xffffff))(),
            timestamp=datetime.now()
        )
        for p in self.pages[self.page]:
            p: Tuple[str, Troops | Fleets]
            embed.add_field(
                name=f"{p[0]}",
                value=format_(p, self.units_names),
                inline=False
            )
        return embed

    async def send(self):
        if not self.pages:   # <-- PUSTA LISTA
            await self.interaction.followup.send(
                f"Sojusz może nie istnieć",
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
