from Ikariam import IkaBot
import time
import random
import json
from database.db import db
from database.database import select_from
from pathlib import Path


class Scanner:
    def __init__(self, bot: IkaBot, path: str) -> None:
        self.bot = bot
        self.path = Path(path)
        self.different_letters = {
            'с': 'c',
            'і': 'i'
        }

    def get_islands_from_db(self):
        with db._cursor() as cur:
            select_from(cur, 'ISLANDS', where_clause=f'server_id = {self.bot.server["number"]}')
            rows = cur.fetchall()
            islands = {x: [row for row in rows if row[1] == x] for x in set([row[1] for row in rows])}
            return {x: {row[2]: [row[0], row[3], row[4], row[6]] for row in islands[x]} for x in islands}

    def run(self, again=False):
        if again:
            with open(self.path, 'r') as f:
                islands = json.load(f)
        else:
            islands = self.get_islands_from_db()
        bugs = []
        for x in islands:
            for y in islands[x]:
                if again and isinstance(islands[x][y], dict):
                    if islands[x][y]["cities"]:
                        continue
                    id = int(islands[x][y]["id"])
                else:
                    id = int(islands[x][y][0])
                    name = islands[x][y][1]
                    wonder = islands[x][y][3]
                    resource = islands[x][y][2]
                    islands[x][y] = {
                        "id": id,
                        "name": name,
                        "resource": resource,
                        "wonder": wonder,
                        "cities": []
                    }
                try:
                    print(f"Checking {x} {y}")
                    time.sleep(random.randint(8, 12))
                    cities = self.bot.get_island_info(id)
                    cities = [city for city in cities if city.id != -1]
                    islands[x][y]["cities"] = [vars(city) for city in cities]
                except Exception as e:
                    bugs.append((x, y))
                    print(x, y, e)
                    continue
            with open(self.path, "w") as f:
                json.dump(islands, f, indent=4)
        return bugs

    def correct(self, bugs):
        with open(self.path, 'r') as f:
            islands = json.load(f)
        for bug in bugs:
            x, y = bug
            id = int(islands[str(x)][str(y)]["id"])
            try:
                time.sleep(random.randint(8, 12))
                cities = self.bot.get_island_info(id)
                cities = [city for city in cities if city.id != -1]
                islands[x][y]["cities"] = [vars(city) for city in cities]
            except Exception as e:
                print(x, y, e)
                with open(self.path, 'w') as f:
                    json.dump(islands, f, indent=4)
                continue
        with open(self.path, 'w') as f:
            json.dump(islands, f, indent=4)
        
        with db._cursor() as cur:
            cur.callproc("loader_utils.load_file", [self.path.name])
            cur.callproc("loader_utils.load_all", [self.bot.server["number"]])

    def get_mapped(self, string: str):
        copy = ''
        for letter in string.lower():
            copy += self.different_letters.get(letter, letter)
        return copy.lower()
