import discord
from discord.ext import commands
from discord import app_commands
from Common import ME
import time
from datetime import datetime, timedelta
import asyncio
from Ikariam import rgBot, ExpiredSession, Map, Coords, Cityd, Player, gc, get_time, get_time_from_float, cIsland, Time
import random
import json
from typing import Dict, Tuple, List
from decorators import restrict_to_guilds
import uuid
import re
from views import PlayersView, MAX_VIEWS
from database.db import db
from database.database import insert_log, insert_static_log


intents = discord.Intents().default()
intents.members = True
intents.message_content = True
intents.guilds = True
intents.reactions = True


# logging.basicConfig(filename="Khufra.log", level=logging.DEBUG, format='%(levelname)s - %(asctime)s - %(message)s')
Khufra = commands.Bot(command_prefix='?', intents=intents)
get_color = lambda: random.randint(0, 0xffffff)%(0xffffff+1)

active_views: Dict[int, List[Tuple[discord.ui.View, discord.Message]]] = {}
guild_locks: Dict[int, asyncio.Lock] = {}

with open("config.json", 'r') as f:
    guilds: Dict[int, Dict] = {int(id): item for id, item in json.load(f).items()}


async def error(interaction: discord.Interaction, e: Exception):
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

    insert_log(db, interaction, Khufra.user.name, status="ERROR", message=message)


async def register_view(guild_id: int, view: discord.ui.View, msg):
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


def create_maps() -> Dict[int, Dict]:
    maps: Dict[int, Map] = {}
    for id in guilds:
        maps[id] = Map(f"Ika_Map/{guilds[id]['id']}.json")
    return maps


maps: Dict[int, Map] = create_maps()

tasks: Dict[int, Dict[str, Tuple[asyncio.Task, str, int]]] = {}


@Khufra.event
async def on_ready():
    synced = await Khufra.tree.sync()
    print(len(synced))
    global rg_bots
    global maps
    rg_bots = {id: rgBot(guilds[id]["rg_bot"]["gf_token"], guilds[id]["rg_bot"]["nick"]) for id in guilds}
    for id in maps:
        try:
            maps[id].scan_map()
        except Exception:
            print(f"Nie wczytano mapy: {id}.json")
            continue
    Khufra.loop.create_task(check_generals())


@Khufra.tree.command(description="Ustawia przypomnienie")
@app_commands.describe(what="Co przypomnieć?", h="Ile godzin?", m="Ile minut?", s="Ile sekund?")
async def remindme(interaction: discord.Interaction, what: str, h:int = 0, m:int = 0, s:int = 0):
    if h == 0 and m == 0 and s == 0:
        await interaction.response.send_message("Musisz podać czas", ephemeral=True)
        return
    t = 3600 * h + 60 * m + s
    stamper = round(time.time()) + t
    reminder_id = str(uuid.uuid4())
    user_id = interaction.user.id

    async def reminder_task():
        await asyncio.sleep(t)
        try:
            await interaction.user.send(f"Przypominam: {what}")
        except Exception as e:
            await error(interaction, e)
        if user_id in tasks and reminder_id in tasks[user_id]:
            del tasks[user_id][reminder_id]
            if not tasks[user_id]:
                del tasks[user_id]

    task = asyncio.create_task(reminder_task())
    if user_id not in tasks:
        tasks[user_id] = {}
    tasks[user_id][reminder_id] = task, what, stamper

    insert_log(db, interaction, Khufra.user.name, params={"what": what, "h": h, "m": m, "s": s, "reminder_id": reminder_id})

    await interaction.response.send_message(f"Chyba załapałem, więc Ci przypomne {what} <t:{stamper}:R>", ephemeral=True)


@Khufra.tree.command(description="Wyświelta liste aktywnych przypomnień")
async def remindme_list(interaction: discord.Interaction):
    user_id = interaction.user.id
    user_tasks = tasks.get(user_id)
    if not user_tasks:
        await interaction.response.send_message("Nie masz żadnych przypomnień")
        return
    reminders = '\n'.join([f"{id}\t{task[1]} <t:{task[2]}:R>" for id, task in user_tasks.items()])
    await interaction.response.send_message(f"Twoje przypomnienia:\n{reminders}", ephemeral=True)


@Khufra.tree.command(description="Usuwa wskazane przypomnienie")
@app_commands.describe(uuid="Id przypomnienia")
async def remindme_remove(interaction: discord.Interaction, uuid: str):
    user_id = interaction.user.id
    user_tasks = tasks.get(user_id)
    if not user_tasks:
        await interaction.response.send_message("Nie masz żadnych przypomnień", ephemeral=True)
        return
    if not uuid in user_tasks:
        reminders = '\n'.join([f"{id}\t{task[1]} <t:{task[2]}:R>" for id, task in user_tasks.items()])
        await interaction.response.send_message(f"Twoje przypomnienia:\n{reminders}", ephemeral=True)
        await interaction.followup.send(f"Nie ma takiego {uuid} w powyższej liście", ephemeral=True)
        return
    task, what, _ = user_tasks.get(uuid, (None, None, None))
    if task and not task.done():
        task.cancel()
        del user_tasks[uuid]
        if not user_tasks:
            del tasks[user_id]
        
        insert_log(db, interaction, Khufra.user.name, params={"what": what, "reminder_id": uuid})
        
        await interaction.response.send_message(f"Usunięto przypomnienie {what}", ephemeral=True)
    else:
        await interaction.response.send_message("Zadanie się skończyło i nie zostało jeszcze usunięte", ephemeral=True)


@Khufra.tree.command()
@app_commands.describe(date="Od kiedy? Format: YYYY-MM. Domyślnie bierze ostatnie 30 dni.")
@restrict_to_guilds(guilds)
async def update_rg(interaction: discord.Interaction, date: str=None):
    await interaction.response.defer()

    def filtr_date(date: str=None) -> datetime:
        if not date:
            date = datetime.now() - timedelta(days=30)
        else:
            [year, month] = date.split('-')
            year = int(year)
            month = int(month)
            date = datetime(year, month, day=1)
        return date

    global rg_bots
    try:
        channel = interaction.guild.get_channel(guilds[interaction.guild_id]["rg_bot"]["rg_channel"])
        date: datetime = filtr_date(date)
        await interaction.followup.send("Aktualizuje skarbonki, chwile to potrwa.{}".format(f" Od {date}" if date else ''))
        await analyze_history(channel, interaction.guild_id, date)

        insert_log(db, interaction, Khufra.user.name, params={"date": date.strftime("%Y-%m-%d %H:%M:%S")}, ika_server=guilds[interaction.guild_id]["id"])

        await interaction.followup.send("Ukończono")
    except ValueError:
        await interaction.followup.send("Data musi być w formacie YYYY-MM")
    except Exception as e:
        await error(interaction, e)


@Khufra.tree.command()
@restrict_to_guilds(guilds)
async def save(interaction: discord.Interaction):
    global rg_bots
    try:
        rg_bots[interaction.guild_id].save_as(interaction.guild_id)

        insert_log(db, interaction, Khufra.user.name, ika_server=guilds[interaction.guild_id]["id"])

        await interaction.response.send_message("Zapisano")
    except Exception as e:
        await error(interaction, e)


@Khufra.tree.command()
@restrict_to_guilds(guilds)
async def update_players(interaction: discord.Interaction):
    global maps
    await interaction.response.defer()
    try:
        maps[interaction.guild_id].scan_map()

        insert_log(db, interaction, Khufra.user.name, ika_server=guilds[interaction.guild_id]["id"])

        await interaction.followup.send("Zaktualizowano graczy z pliku")
    except Exception as e:
        await error(interaction, e)


@Khufra.tree.command(description="Zwraca liste sojuszy wraz z ich rg na skarbonkach")
@restrict_to_guilds(guilds)
async def rg_list(interaction: discord.Interaction):
    await interaction.response.defer()
    try:
        ranking = rg_bots[interaction.guild_id].get_ranking()
        response = "# Ranking rg sojuszy"
        for ally in ranking:
            response += f'\n- {ally}\t{ranking[ally]:,}'
        
        insert_log(db, interaction, Khufra.user.name, message=response, ika_server=guilds[interaction.guild_id]["id"])

        await interaction.followup.send(response)
    except Exception as e:
        await error(interaction, e)


@Khufra.tree.command(description="Zwraca właściciela podanej skarbonki o ile istnieje")
@app_commands.describe(name="Nazwa skarbonki")
@restrict_to_guilds(guilds)
async def owner(interaction: discord.Interaction, name: str):
    await interaction.response.defer()
    try:
        rg_keepers = rg_bots[interaction.guild_id].guess_rg_holder(name)
        if len(rg_keepers) == 0:
            await interaction.followup.send(f"Nie znaleziono żadnej podobnej skarbonki do {name}")
            return
        response = ""
        for rg_keeper, score in rg_keepers:
            response += f"{rg_keeper} - {rg_bots[interaction.guild_id].rg_keepers[rg_keeper].whose or 'brak właściciela'} rg: {rg_bots[interaction.guild_id].rg_keepers[rg_keeper].rg}\t{round(score, 2)}\n"
    
        insert_log(db, interaction, Khufra.user.name, params={"name": name}, message=response, ika_server=guilds[interaction.guild_id]["id"])

        await interaction.followup.send(response)
    except Exception as e:
        await error(interaction, e)


@Khufra.tree.command(description="To chyba oczywiste...")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(
        f"{round(Khufra.latency * 1000, 1)}ms")


@Khufra.tree.command(description="Discordowy licznik")
@app_commands.describe(t="Ile chcesz odliczać w s?")
async def timer(interaction: discord.Interaction, t: int = 0):
    utc = round(time.time()) + t
    await interaction.response.send_message(f"<t:{utc}:R>")


@Khufra.tree.command(description="Oblicza limit garnizonu lądowego lub morskiego")
@app_commands.describe(what="Czy garnizon lądowy?", args="Dla lądowego poziom ratusza i muru,\
    dla morskiego max poziomu budynków morskich")
@app_commands.choices(what=[
    app_commands.Choice(name="Lądowy", value=True),
    app_commands.Choice(name="Morski", value=False),
])
async def garrison(interaction: discord.Interaction, what: app_commands.Choice[int], args: str):
    args = [int(x) for x in args.split()]
    if what.value:
        if len(args) != 2:
            await interaction.response.send_message("Podaj poziom ratusza i muru.")
            return
        if args[0] < 1 or args[1] < 0:
            await interaction.response.send_message("Poziom ratusza nie może być mniejszy\
    od 1, zaś muru od 0", ephemeral=True)
            return
    else:
        if len(args) != 1:
            await interaction.response.send_message("Podaj wyższy poziom budynku morskiego.")
            return
        if args[0] < 1:
            await interaction.response.send_message("Poziom nie może być mniejszy\
    od 1", ephemeral=True)
            return
    res = gc(*args)
    await interaction.response.send_message(res)


@Khufra.tree.command(description="Wyznacza liczbę punktów akcji dla podanego\
poziomu ratusza")
@app_commands.describe(r="Poziom ratusza")
async def a_p(interaction: discord.Interaction, r: int):
    if r < 1:
        await interaction.response.send_message("Poziom nie może być mniejszy\
 od 1", ephemeral=True)
        return
    p = 3 + r // 4
    await interaction.response.send_message(f"{p} / {p-2}")


@Khufra.tree.command(description="Wyznacza czas płynięcia po zakupy...")
@app_commands.describe(x1="Kordy x 1 wyspy", y1="Kordy y 1 wyspy", 
                       x2="Kordy x 2 wyspy", y2="Kordy y 2 wyspy", 
                       d="Czy delfin na 5 włączony?", c="Pojemność statku",  t="Liczba trytonów")
@app_commands.choices(d=[
    app_commands.Choice(name="Delfin włączony", value=1),
    app_commands.Choice(name="Brak delfina", value=0),
])
@app_commands.choices(t=[
    app_commands.Choice(name="1 tryton", value=1),
    app_commands.Choice(name="2 trytony", value=2),
    app_commands.Choice(name="3 trytony", value=3),
])
@app_commands.choices(c=[
    app_commands.Choice(name="Zwiększona pojemność na 1", value=1),
    app_commands.Choice(name="Zwiększona pojemność na 2", value=2),
    app_commands.Choice(name="Zwiększona pojemność na 3", value=3),
    app_commands.Choice(name="Zwiększona pojemność na 4", value=4),
    app_commands.Choice(name="Zwiększona pojemność na 5", value=5),
])
async def ttime(
    interaction: discord.Interaction,
    x1: int, y1: int,
    x2: int, y2: int,
    d: app_commands.Choice[int] | None = None,
    c: app_commands.Choice[int] | None = None,
    t: app_commands.Choice[int] | None = None,
):
    d = d.value if d else 0
    t = t.value if t else 0
    c = c.value if c else 0
    res = get_time(cIsland(x1, y1), cIsland(x2, y2), d, t, c)
    tim = get_time_from_float(res)
    await interaction.response.send_message(tim)


@Khufra.tree.command(description="Przypisuje właścicieli do skarbonek")
@app_commands.describe(rg_keeper="Nazwa skarbonki, którą chcemy przypisać", owner="Właściciel")
@restrict_to_guilds(guilds)
async def assign(interaction: discord.Interaction, rg_keeper: str, owner: str):
    global rg_bots
    await interaction.response.defer()
    try:
        res, bugs = rg_bots[interaction.guild_id].load_owners(rg_keeper, owner)
        if bugs is not None:
            await interaction.followup.send(f"Nie znaleziono takiej skarbonki {bugs[0]}")
        else:
            insert_log(db, interaction, Khufra.user.name, params={"rg_keeper": rg_keeper, "owner": owner}, ika_server=guilds[interaction.guild_id]["id"])
            await interaction.followup.send(f"Pomyślnie przypisano {res[0]} do {res[1]}")
    except Exception as e:
        await error(interaction, e)


async def nick_autocomplete(interaction: discord.Interaction, current: str):
    global maps
    _map = maps.get(interaction.guild_id)
    if _map is None:
        return []

    players: List[Player] = list(_map.players.values())

    return [
        app_commands.Choice(name=f'{p.name} [{p.allyTag}]' if p.allyId != 0 else p.name, value=p.name)
        for p in players
        if current.lower() in p.name.lower()
    ][:25]


@Khufra.tree.command(description="Wypisuje znane kordy i nazwy miast dla gracza")
@app_commands.describe(nick="Gracz, którego miasta chcemy poznać")
@app_commands.autocomplete(nick=nick_autocomplete)
@restrict_to_guilds(guilds)
async def player(interaction: discord.Interaction, nick: str):
    global maps
    await interaction.response.defer()
    try:
        player = maps[interaction.guild_id].get_all_cities(nick)
        if not player:
            res = f'Nie znaleziono żadnego podobnego gracza o podanym nicku: {nick}'
            insert_log(db, interaction, Khufra.user.name, params={"nick": nick}, message=res, ika_server=guilds[interaction.guild_id]["id"])
            await interaction.followup.send(res)
        else:
            title = f"Info o graczu: {player[0]}"
            if player[1].allyId != 0:
                title += f" [{player[1].allyTag}]"
            embed = discord.Embed(
                title=title,
                color=get_color(),
                timestamp=datetime.now()
            )
            cities: Dict[Coords, List[Cityd]] = {}
            for city in player[1].cities:
                if not city.pos in cities:
                    cities[city.pos] = []
                cities[city.pos].append(city)
            
            with db._cursor() as cur:
                for pos in cities:
                    value = ''
                    wonder = db.get_wonder(cur, pos.x, pos.y)
                    for city in cities[pos]:
                        value += f"{city.name} ({city.level}), "
                    embed.add_field(name=f"[{pos.x}:{pos.y}] {wonder}", value=value[:-2], inline=False)

            insert_log(db, interaction, Khufra.user.name, params={"nick": nick}, ika_server=guilds[interaction.guild_id]["id"])
            await interaction.followup.send(embed=embed)
    except Exception as e:
        await error(interaction, e)


@Khufra.tree.command(description="Wypisuje dane miast z podanej wyspy")
@app_commands.describe(x="Kordynat x", y="Kordynat y", ally="Sojusz, z którego graczy chcemy wypisać na podanej wyspie. Domyślnie wszystkich wypisze")
@restrict_to_guilds(guilds)
async def island(interaction: discord.Interaction, x: int, y: int, ally: str=''):
    global maps
    await interaction.response.defer()
    try:
        island = maps[interaction.guild_id].get_cities_from_island(x, y, ally=ally)
        if not island:
            await interaction.followup.send(f"Nie ma wyspy o podanych kordach {x}:{y}")
            return
        cities = island.cities
        embed = discord.Embed(
            title=f"Info o wyspie {x}:{y}",
            description=f"{island.name} {island.id}",
            color=get_color(),
            timestamp=datetime.now()
        )
        for i, city in enumerate(cities):
            name = f"{i+1}: {city.name}"
            aly = city.AllyTag
            description = f"{city.ownerName}"
            if aly:
                description += f" [{aly}]"
            embed.add_field(name=name, value=description, inline=True)
        params = {"x": x, "y": y}
        if ally:
            params["ally"] = ally

        insert_log(db, interaction, Khufra.user.name, params=params, ika_server=guilds[interaction.guild_id]["id"])

        await interaction.followup.send(embed=embed)
    except Exception as e:
        await error(interaction, e)


@Khufra.tree.command()
@app_commands.describe(tag="Sojusz, z którego nazwy graczy chcemy wyświetlić")
@restrict_to_guilds(guilds)
async def ally(interaction: discord.Interaction, tag: str):
    global maps
    await interaction.response.defer()
    try:
        players = maps[interaction.guild_id].get_players_for_ally(tag=tag)
        pages = PlayersView(interaction, players, tag)
        msg = await pages.send()
        insert_log(db, interaction, Khufra.user.name, params={"tag": tag}, ika_server=guilds[interaction.guild_id]["id"])
        await register_view(interaction.guild_id, pages, msg)
    except Exception as e:
        await error(interaction, e)


async def check_generals():
    await Khufra.wait_until_ready()
    global rg_bots
    loop = asyncio.get_running_loop()
    channels = {id: Khufra.get_channel(guilds[id]["rg_bot"]["rg_channel"]) for id in guilds}
    i = {id: 0 for id in guilds}
    while not Khufra.is_closed():
        try:
            for id in guilds:
                rg_keepers = await loop.run_in_executor(None, rg_bots[id].analize_rg, 50 * i[id])
                for rg_keeper in rg_keepers:
                    if rg_keeper.palm:
                        mes = f"{rg_keeper.name} poszedł pod :palm_tree:"

                        if rg_keeper.old_name and rg_keeper.name != rg_keeper.old_name:
                            mes += f" Stary nick: {rg_keeper.old_name}"

                        insert_static_log(db,
                                          Khufra.user.name,
                                          "check_generals",
                                          id,
                                          channels[id].guild.name,
                                          channels[id].id,
                                          channels[id].name,
                                          params={"i": i[id]},
                                          message=mes,
                                          ika_server=guilds[id]["id"]
                                        )

                        await channels[id].send(mes)
                    else:
                        mes = f"{rg_keeper.name} zszedł z urlopu. Rg: {rg_keeper.rg}."
                        if rg_keeper.whose:
                            mes += f" Czyje: {rg_keeper.whose}"
                        
                        if rg_keeper.old_name and rg_keeper.name != rg_keeper.old_name:
                            mes += f" Stary nick: {rg_keeper.old_name}"
                        
                        insert_static_log(db,
                                          Khufra.user.name,
                                          "check_generals",
                                          id,
                                          channels[id].guild.name,
                                          channels[id].id,
                                          channels[id].name,
                                          params={"i": i[id]},
                                          message=mes,
                                          ika_server=guilds[id]["id"]
                                        )

                        await channels[id].send(mes)
                i[id] += 1
                i[id] = i[id] % (guilds[id]["rg_bot"]["top"] // 50)
        except ExpiredSession:
            await channels[id].send(f"<@{ME}> potrzebna nowa sesja.")
            break
        except Exception as e:
            with open("error.txt", 'w') as f:
                f.write(str(e))
        finally:
            await asyncio.sleep(random.randint(8, 12))


async def analyze_history(channel: discord.TextChannel, id: int, date: datetime=None):
    global rg_bots

    async def find_from_message(message: discord.Message):
        owner, rg_keeper = None, None

        match = re.search(r"Pomyślnie przypisano (.+?) do (.+)", message.content)
        if match:
            owner, rg_keeper = match.groups()

        else:
            match_keeper = re.search(r'^"?(.+?)"?\s+zszedł z urlopu', message.content)
            if match_keeper:
                rg_keeper = match_keeper.group(1).strip()

            match_owner = re.search(r'Czyje:\s*(.+)', message.content)
            if match_owner:
                owner = match_owner.group(1).strip()

        if owner and rg_keeper:
            rg_bots[id].write_owner(rg_keeper, owner)

    async for message in channel.history(limit=None, oldest_first=False, after=date):
        if not message.author.bot:
            continue
        await find_from_message(message)
