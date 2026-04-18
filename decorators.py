import discord
from functools import wraps
from typing import Dict, List

from database.db import db
from database.database import insert_log


def restrict_to_guilds(guilds_id: Dict):
    def decorator(func):
        @wraps(func)
        async def wrapper(interaction: discord.Interaction, *args, **kwargs):
            if not interaction.guild:
                mes = "Ta komenda nie jest dostępna w wiadomościach prywatnych."
                insert_log(db, interaction, interaction.client.user.name, action="DENIED", message=mes)
                await interaction.response.send_message(mes)
                return
            if interaction.guild.id not in guilds_id:
                mes = "Nie masz dostępu do tej komendy na tym serwerze."
                insert_log(db, interaction, interaction.client.user.name, action="DENIED", message=mes)
                await interaction.response.send_message(mes, ephemeral=True)
                return
            return await func(interaction, *args, **kwargs)
        return wrapper
    return decorator


def check_role(allowed_roles: List[str]):
    def decorator(func):
        @wraps(func)
        async def wrapper(interaction: discord.Interaction, *args, **kwargs):
            user = interaction.user
            if user.guild_permissions.administrator:
                return await func(interaction, *args, **kwargs)
            user_roles = [role.name for role in user.roles]
            if not any(role in user_roles for role in allowed_roles):
                mes = "Nie masz wymaganej rangi ani uprawnień administratora, aby użyć tej komendy."
                insert_log(db, interaction, interaction.client.user.name, action="DENIED", message=mes)
                await interaction.response.send_message(mes, ephemeral=True)
                return
            return await func(interaction, *args, **kwargs)
        return wrapper
    return decorator
