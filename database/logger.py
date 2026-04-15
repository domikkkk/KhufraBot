import oracledb
import json
import discord
from discord.ext import commands


class DB:
    def __init__(self, user, password, dsn):
        self.pool = oracledb.SessionPool(
            user=user,
            password=password,
            dsn=dsn,
            min=1,
            max=5,
            increment=1,
            threaded=True,
            getmode=oracledb.SPOOL_ATTRVAL_WAIT
        )

    def insert_log(self, payload):
        with self.pool.acquire() as conn:
            with conn.cursor() as cur:
                cur.callproc("logger.log_dc", json.dumps(payload))


def insert_log(
        db: DB,
        interaction: discord.Interaction,
        bot: commands.Bot,
        params: dict={},
        status: str= None,
        action: str= None,
        message: str=None
    ):
    guild = interaction.guild
    channel = interaction.channel
    function = interaction.command.name

    payload = {
        "bot": bot,
        "function": function,
        "guild_id": getattr(guild, "id", None),
        "guild_name": getattr(guild, "name", None),
        "channel_id": interaction.channel_id,
        "channel_name": getattr(channel, "name", None),
        "user_id": interaction.user.id,
        "user_name": interaction.user.name,
    }

    if status:
        payload["status"] = status

    if params:
        payload["params"] = json.dumps(params)

    if action:
        payload["action"] = action

    if message:
        payload["message"] = message

    db.insert_log(payload)


def insert_static_log(
        db: DB,
        bot: commands.Bot,
        function: str,
        guild_id: int,
        guild_name: str,
        channel_id: int,
        channel_name: str,
        params: dict={},
        status: str= None,
        action: str= None,
        message: str=None
    ):
    payload = {
        "bot": bot,
        "function": function,
        "guild_id": guild_id,
        "guild_name": guild_name,
        "channel_id": channel_id,
        "channel_name": channel_name,
    }

    if status:
        payload["status"] = status

    if params:
        payload["params"] = json.dumps(params)

    if action:
        payload["action"] = action

    if message:
        payload["message"] = message
    
    db.insert_log(payload)
