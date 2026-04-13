import json
import numpy as np
from typing import List, Optional, Dict, Tuple
import copy
from Ikariam.dataStructure import Coords, Player, Island, Cityd
import os


def read_file(filename):
    if not os.path.exists(filename):
        return None
    with open(filename, 'r') as f:
        res = json.load(f)
    return res


def podciąg(s1: str, s2: str):
    s1 = s1.lower()
    s2 = s2.lower()
    m = len(s1)
    n = len(s2)
    L = np.zeros((m+1, n+1))
    for i in range(m):
        for j in range(n):
            if s1[i] == s2[j]:
                L[i+1, j+1] = 1 + L[i, j]
            else:
                L[i+1, j+1] = max(L[i+1, j], L[i, j+1])
    return L[m, n]


class Map:
    def __init__(self, file) -> None:
        self.filename = file
        self.players: Dict[str|List[Coords]] = {}
        self.map: Dict[Coords|Island] = {}
        self.cities: Dict[int, Coords] = {}
        self.different_letters = {
            'с': 'c',
            'і': 'i'
        }

    def scan_map(self):
        self.players: Dict[str, Player] = {}
        map = read_file(self.filename)
        if not map:
            return
        for x in map:
            for y in map[x]:
                pos = Coords(int(x), int(y))
                island = Island(map[x][y]["id"], map[x][y]["name"], None, pos)
                cities = []
                for city_data in map[x][y]["cities"]:
                    if city_data["ownerName"] not in self.players:
                        self.players[city_data["ownerName"]] = Player(
                            city_data["ownerName"],
                            city_data["ownerId"], 
                            [],
                            city_data["ownerAllyId"],
                            city_data.get("ownerAllyTag", '')
                        )
                    city = Cityd(
                        city_data["id"],
                        city_data["name"],
                        pos,
                        city_data["level"],
                        city_data["ownerId"],
                        city_data["ownerName"],
                        city_data["ownerAllyId"],
                        AllyTag=city_data.get("ownerAllyTag", ''),
                        state=city_data.get("state", '')
                    )
                    self.players[city_data["ownerName"]].cities.append(city)
                    cities.append(city)
                island.cities = cities
                self.map[pos] = island

    def scan_all_cities(self):
        map = read_file(self.filename)
        if not map:
            return
        for x in map:
            for y in map[x]:
                pos = Coords(int(x), int(y))
                for city_data in map[x][y]["cities"]:
                    self.cities[city_data["id"]] = pos

    def get_coords(self, nick) -> List[Tuple[str|List[Coords]]]:
        respond = []
        nick = self.get_mapped(nick)
        for player in self.players:
            score = podciąg(player, nick) / max(len(player), len(nick))
            if score > 0.85:
                respond.append((player, list(set(["{}:{}".format(city.pos.x, city.pos.y) for city in self.players[player].cities])), score))
        respond.sort(key=lambda x: x[2], reverse=True)
        return respond

    def get_cities_from_island(self, x, y, *, ally='') -> Optional[Island]:
        island: Island = copy.deepcopy(self.map.get(Coords(x, y), None))
        if ally != '':
            cities = [city for city in island.cities if city.AllyTag is not None and ally.lower() in self.get_mapped(city.AllyTag)]
            island.cities = cities
        return island

    def get_mapped(self, string: str):
        copy = ''
        for letter in string.lower():
            copy += self.different_letters.get(letter, letter)
        return copy.lower()

    def get_players_for_ally(self, tag: str) -> Optional[List[Player]]:
        ally_players = []
        for player in self.players.values():
            if player.allyTag is not None and player.allyTag == tag:
                ally_players.append(player)
        return ally_players
