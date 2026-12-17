from Common import GENERAL, ME
from discord.ext import commands
from discord import app_commands
import discord
import random
from Ikariam import General, ExpiredSession, Map
import asyncio
from typing import Dict, Tuple, List
import json
import decorators
from datetime import datetime
from dataclasses import asdict
import time
from views import AttackPages, AllyAttacksView, UnitsView, MAX_VIEWS
from database.db import db
from database.database import insert_log, insert_static_log



intents = discord.Intents().default()
intents.members = True
intents.message_content = True
intents.guilds = True
intents.reactions = True


with open("config.json", 'r') as f:
    guilds: Dict[int, Dict] = {int(id): item for id, item in json.load(f).items()}


# logging.basicConfig(filename="Khufra.log", level=logging.DEBUG, format='%(levelname)s - %(asctime)s - %(message)s')
General_Bot = commands.Bot(command_prefix='?', intents=intents)

tasks: Dict[int, Tuple[asyncio.Task, int]] = {}
whom_timeout: List[str] = []

active_views: Dict[int, List[Tuple[AllyAttacksView, discord.Message]]] = {}
guild_locks: Dict[int, asyncio.Lock] = {}

get_color = lambda: random.randint(0, 0xffffff)



async def register_view(guild_id: int, view: AllyAttacksView, msg):
    if guild_id not in guild_locks:
        guild_locks[guild_id] = asyncio.Lock()
    async with guild_locks[guild_id]:
        active_views.setdefault(guild_id, []).append((view, msg))

        while len(active_views[guild_id]) > MAX_VIEWS:
            old_view, old_msg = active_views[guild_id].pop(0)

            old_view.stop()

            try:
                channel = old_msg.channel
                real_msg = await channel.fetch_message(old_msg.id)
                await real_msg.edit(view=None)
            except (discord.NotFound, discord.Forbidden):
                pass


async def error(interaction: discord.Interaction, e: Exception):
    # me = interaction.client.get_user(ME)
    message = f'Coś poszło nie tak ... {e}'
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)
    person = interaction.user.global_name
    try:
        canal = interaction.channel.name
    except Exception:
        canal = interaction.channel_id
    function = interaction.command.name
    message = f'Osoba {person} na kanale {canal} miała problem z funkcją {function}'

    insert_log(db, interaction, General_Bot.user.name, status="ERROR", message=message)


def get_general(interaction: discord.Interaction) -> General:
    global generals
    global exception_generals
    if exception_generals.get(interaction.guild_id):
        if interaction.channel.id == guilds[interaction.guild_id]["exceptions"]["general"]["general_commends"]:
            return exception_generals[interaction.guild_id]
        return generals[interaction.guild_id]
    return generals[interaction.guild_id]


def create_maps() -> Dict[int, Dict]:
    maps: Dict[int, Map] = {}
    for id in guilds:
        maps[id] = Map(f"Ika_Map/{guilds[id]['id']}.json")
    return maps


maps: Dict[int, Map] = create_maps()


@General_Bot.event
async def on_ready():
    synced = await General_Bot.tree.sync()
    print(synced)
    global generals
    global maps
    global exception_generals
    generals = {id: General(guilds[id]["general"]["gf_token"], guilds[id]["general"]["nick"]) for id in guilds if guilds[id]["name"] == "Leto"}
    exception_generals = {id: General(guilds[id]["exceptions"]["general"]["gf_token"], guilds[id]["exceptions"]["general"]["nick"]) for id in guilds if "exceptions" in guilds[id] and "general" in guilds[id]["exceptions"]}

    try:
        for id in generals:
            maps[id].scan_all_cities()
    except Exception:
        pass
    General_Bot.loop.create_task(check_general())


@General_Bot.tree.command()
@decorators.restrict_to_guilds(guilds)
async def update_cities(interaction: discord.Interaction):
    global maps
    await interaction.response.defer()
    try:
        maps[interaction.guild_id].scan_all_cities()

        insert_log(db, interaction, General_Bot.user.name, ika_server=guilds[interaction.guild_id]["id"])

        await interaction.followup.send("Zaktualizowano miasta")
    except Exception as e:
        await error(interaction, e)


@General_Bot.tree.command(description="Wypisuje stan wojsk w sojuszu")
@app_commands.describe(what="Stan lądu czy floty?")
@app_commands.choices(what=[
    app_commands.Choice(name="Ląd", value=True),
    app_commands.Choice(name="Flote", value=False),
])
@decorators.check_role([])
@decorators.restrict_to_guilds(guilds)
async def get_units(interaction: discord.Interaction, what: app_commands.Choice[int]):
    general = get_general(interaction)
    await interaction.response.defer()
    try:
        units = general.check_alliance_units(what.value)
        units_names = list(asdict(list(units.values())[0]).keys())

        pages = UnitsView(interaction, units, what.value, units_names)

        insert_log(db, interaction, General_Bot.user.name, params={"what": what.name}, ika_server=guilds[interaction.guild_id]["id"])

        await pages.send()
    except ExpiredSession:
        await interaction.followup.send(f"<@{ME}> potrzebna nowa sesja.")
        exit(0)
    except Exception as e:
        await error(interaction, e)


@General_Bot.tree.command()
@decorators.check_role([])
@decorators.restrict_to_guilds(guilds)
async def get_stationed_units(interaction: discord.Interaction):
    general = get_general(interaction)
    await interaction.response.defer()
    units = general.get_stationed_units()
    pages = AttackPages(interaction, units)

    insert_log(db, interaction, General_Bot.user.name, ika_server=guilds[interaction.guild_id]["id"])

    await pages.send()


async def nick_autocomplete(interaction: discord.Interaction, current: str):
    general = get_general(interaction)
    battles = general.active_battles

    players = list(set([player.who.name for battle in battles for player in battle.actions]))

    return [
        app_commands.Choice(name=p, value=p)
        for p in players
        if current.lower() in p.lower()
    ][:25]


@General_Bot.tree.command()
@app_commands.describe(nick="Gracz dla, którego chcesz zobaczyć walki")
@app_commands.autocomplete(nick=nick_autocomplete)
@decorators.check_role([])
@decorators.restrict_to_guilds(guilds)
async def get_ally_attacks(interaction: discord.Interaction, nick: str=None):
    general = get_general(interaction)
    global maps
    await interaction.response.defer(thinking=True)
    try:
        battles = general.active_battles
        if nick:
            battles = [battle for battle in battles if any(player.who.name == nick for player in battle.actions)]

        for_who = f' dla {nick}' if nick else ''
        if not battles:
            await interaction.followup.send(
                "Brak aktywnych bitew"+for_who
            )
            return

        view = AllyAttacksView(battles, maps[interaction.guild_id])
        
        title = "Bitwy"
        if nick:
            title += f" gracza: {nick}"
        msg = await interaction.followup.send(
            title,
            view=view
        )

        insert_log(db, interaction, General_Bot.user.name, params={"nick": nick}, ika_server=guilds[interaction.guild_id]["id"])

        await register_view(interaction.guild_id, view, msg)
    except Exception as e:
        await error(interaction, e)


@General_Bot.tree.command(description="Tylko dla wtajemniczonych")
@app_commands.describe(duration="Czas na przerwę od ataków.")
@app_commands.choices(duration=[
    app_commands.Choice(name="3min", value=180),
    app_commands.Choice(name="5min", value=300),
    app_commands.Choice(name="10min", value=600),
    app_commands.Choice(name="15min", value=900),
    app_commands.Choice(name="1h", value=3600),
    app_commands.Choice(name="8h", value=28800),
])
@decorators.check_role(["olek", "zweryfikowany"])
@decorators.restrict_to_guilds(guilds)
async def disable(interaction: discord.Interaction, duration: app_commands.Choice[int]):
    stamper = round(time.time()) + duration.value
    user_id = interaction.user.id
    players = guilds[interaction.guild_id].get("general", {"players": None}).get("players")
    player = players[str(user_id)]

    async def sleep_task():
        await asyncio.sleep(duration.value)
        await interaction.user.send(f"Skończył się czas obijania...")
        if user_id in tasks:
            whom_timeout.remove(player)
            del tasks[user_id]

    if user_id in tasks:
        stamp = tasks[user_id][1]
        date = datetime.fromtimestamp(stamp)
        await interaction.response.send_message(f"Już jesteś pominięty do {date}", ephemeral=True)
        return
    
    task = asyncio.create_task(sleep_task())
    tasks[user_id] = task, stamper
    whom_timeout.append(player)
    date = datetime.fromtimestamp(stamper)

    insert_log(db, interaction, General_Bot.user.name, params={"duration": duration.value}, ika_server=guilds[interaction.guild_id]["id"])

    await interaction.response.send_message(f"Jesteś zbanowany do {date}", ephemeral=True)


async def check_general():
    await General_Bot.wait_until_ready()
    global generals
    global maps
    pos = lambda coord: f"[{coord.x}:{coord.y}] "
    loop = asyncio.get_running_loop()

    channels = {id: General_Bot.get_channel(guilds[id]["general"]["general_warnings"]) for id in guilds if guilds[id]["name"] == "Leto"}
    exception_channels = {id: General_Bot.get_channel(guilds[id]["exceptions"]["general"]["general_warnings"]) for id in guilds if "exceptions" in guilds[id] and "general" in guilds[id]["exceptions"]}

    while not General_Bot.is_closed():
        await asyncio.sleep(120)
        for id in channels:
            try:
                attacks = await loop.run_in_executor(None, generals[id].analyse_attacks)
                # players = guilds[id].get("players")
                for attack in attacks:
                    whom = attack.whom.name
                    if attack.who.name in "Barbarzyńcy" or attack.units < 100 or whom in whom_timeout:
                        continue
                    coord_from = maps[id].cities.get(attack.who.cityid)
                    coord_to = maps[id].cities.get(attack.whom.cityid)
                    coord_from = pos(coord_from) if coord_from else ''
                    coord_to = pos(coord_to) if coord_to else ''
                    mes = f"<t:{attack.when}:R> {attack.action} - {attack.who.name} {attack.who.f} {coord_from}=> {whom} {attack.whom.f} {coord_to}- units: {attack.units}"
                    insert_static_log(db,
                                        General_Bot.user.name,
                                        "check_general",
                                        id,
                                        channels[id].guild.name,
                                        channels[id].id,
                                        channels[id].name,
                                        message=mes,
                                        ika_server=guilds[id]["id"]
                                    )
                    await channels[id].send(mes)
            except ExpiredSession:
                await channels[id].send(f"<@{ME}> potrzebna nowa sesja.")
                exit(0)
            except Exception as e:
                with open("general_error.txt", 'a') as f:
                    f.write(str(e))

        for id in exception_channels:
            try:
                attacks = await loop.run_in_executor(None, exception_generals[id].analyse_attacks)
                for attack in attacks:
                    whom = attack.whom.name
                    if attack.who.name in "Barbarzyńcy":
                        continue
                    coord_from = maps[id].cities.get(attack.who.cityid)
                    coord_to = maps[id].cities.get(attack.whom.cityid)
                    coord_from = pos(coord_from) if coord_from else ''
                    coord_to = pos(coord_to) if coord_to else ''
                    mes = f"<t:{attack.when}:R> {attack.action} - {attack.who.name} {attack.who.f} {coord_from}=> {whom} {attack.whom.f} {coord_to}- units: {attack.units}"
                    insert_static_log(db,
                                        General_Bot.user.name,
                                        "check_general",
                                        id,
                                        exception_channels[id].guild.name,
                                        exception_channels[id].id,
                                        exception_channels[id].name,
                                        message=mes,
                                        ika_server=guilds[id]["id"]
                                    )
                    await exception_channels[id].send(mes)
            except ExpiredSession:
                await exception_channels[id].send(f"<@{ME}> potrzebna nowa sesja.")
                exit(0)
            except Exception as e:
                with open("general_error.txt", 'a') as f:
                    f.write(str(e))


        await asyncio.sleep(120)

        for id in channels:
            try:
                await loop.run_in_executor(None, generals[id].analyse_Ally_attacks)
            except ExpiredSession:
                await channels[id].send(f"<@{ME}> potrzebna nowa sesja.")
                exit(0)
            except Exception as e:
                with open("general_error2.txt", 'a') as f:
                    f.write(str(e))
        
        for id in exception_channels:
            try:
                await loop.run_in_executor(None, exception_generals[id].analyse_Ally_attacks)
            except ExpiredSession:
                await exception_channels[id].send(f"<@{ME}> potrzebna nowa sesja.")
                exit(0)
            except Exception as e:
                with open("general_error2.txt", 'a') as f:
                    f.write(str(e))


General_Bot.run(GENERAL)
