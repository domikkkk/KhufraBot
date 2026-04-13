import discord
from discord.ui import View, Select, Button
from typing import List
from Ikariam.dataStructure import ActiveBattle
from datetime import datetime
import random


class MultiSelect(Select):
    def __init__(self, view, battles: List[ActiveBattle]):
        self.view_ref = view
        self.battles = battles
        options = [
            discord.SelectOption(
                label=f"{b.where.name} {b.where.f}",
                value=str(i)
            )
            for i, b in enumerate(battles)
        ]

        super().__init__(
            placeholder="Wybierz jedną opcję",
            min_values=1,
            max_values=1,  # max 25
            options=options
        )

    async def callback(self, interaction: discord.Interaction):
        index = int(self.values[0])
        battle = self.battles[index]

        self.view_ref.selected_battle = battle

        embed = discord.Embed(
            title=f"Miasto: {battle.where.f[1:-2]}",
            description=f"Gracz: {battle.where.name}",
            color=(lambda: random.randint(0, 0xffffff)%(0xffffff+1))()
        )
        for attack in battle.actions:
            action = '⚔️ ' if 'open battle' in attack.action.lower() else ':watch:  '
            embed.add_field(
                name=action + attack.action,
                value=f"{datetime.fromtimestamp(attack.when)} | {attack.who.name}\t{attack.units}",
                inline=False
            )

        self.view_ref.embed = embed
        await interaction.response.edit_message(
            embed=embed,
            view=self.view_ref
        )


class AllyAttacksView(View):
    def __init__(self, battles: List[ActiveBattle]):
        super().__init__(timeout=None)  # Można też podać timeout np. 60 sekund
        self.battles = battles
        self.selected_battle = None

        self.embed = discord.Embed(
            title="Wybierz bitwę",
            description="Brak wybranej bitwy",
            color=0x2ecc71
        )

        self.add_item(MultiSelect(self, battles))
