from Ikariam.api.session import IkaBot, ensure_action_request, podciąg
import json
from typing import Dict, List, Optional, Tuple
from Ikariam.dataStructure import Rg_Keeper
from bs4 import BeautifulSoup, Tag
from urllib.parse import urlparse, parse_qs
from Ikariam.api.htmlparser import extract_brackets


class rgBot(IkaBot):
    def __init__(self, gf_token: str, nick: str) -> None:
        super().__init__(gf_token, nick)
        self.rg_keepers: Dict[int, Rg_Keeper] = {}

    @ensure_action_request
    def get_rg_highscore(self, place, user='') -> str:
        data = {
            "highscoreType": "army_score_main",  # score
            "offset": place,
            "view": "highscore",
            "sbm": "Submit",
            "searchUser": user,
            "backgroundView": "city",
            "currentCityId": '',
            "templateView": "highscore",
            "actionRequest": self.actionrequest,
            "ajax": 1
        }
        if self._send_request(data=data, index=True, get_html=True):
            return self.html[1]

    def put_match(self, row: Tag) -> Optional[Rg_Keeper]:
        title = row.get('title')
        palmtree = True if 'This player is currently on vacation' == title or 'Gracz jest obecnie na urlopie' == title else False
        name = row.find('span', class_="avatarName").get_text(strip=True)
        Id = int(parse_qs(urlparse(row.find("a")["href"]).query)["avatarId"][0])
        if Id in self.rg_keepers:
            if palmtree == self.rg_keepers[Id].palm:
                return None
        rg = row.find('td', class_="score").get('title')
        res = None
        if Id not in self.rg_keepers:
            self.rg_keepers[Id] = Rg_Keeper(name, rg, palmtree)
        else:
            self.rg_keepers[Id].rg = rg
            self.rg_keepers[Id].palm = palmtree
            self.rg_keepers[Id].old_name = self.rg_keepers[Id].name
            self.rg_keepers[Id].name = name
            res = self.rg_keepers[Id]
        return res

    def analize_page(self, html: str) -> List[Rg_Keeper]:
        soup = BeautifulSoup(html, 'html.parser')
        table = soup.find('table', class_='table01 highscore')
        every_changed = []
        trs: List[Tag] = table.find_all('tr')
        for row in trs[1:]:
            rkeeper = self.put_match(row)
            if rkeeper is not None:
                every_changed.append(rkeeper)
        return every_changed

    def analize_rg(self, place, user='') -> List[Rg_Keeper]:
        html = self.get_rg_highscore(place, user)
        if not html:
            return []
        every_changed = self.analize_page(html)
        return every_changed

    def guess_rg_holder(self, name) -> list[tuple[str, int]]:
        possibilities = []
        for Id, rg_keeper in self.rg_keepers.items():
            rg_name = rg_keeper.name
            score = podciąg(rg_name, name) / max(len(rg_name), len(name))
            if score > 0.85:
                possibilities.append((Id, rg_name, score))
        possibilities.sort(key=lambda x: x[2], reverse=True)
        return possibilities

    def load_owners(self, rg_keeper: str, owner: str) -> Tuple[Optional[Tuple], Optional[Tuple]]:
        owner = owner.strip()
        rg_names = self.guess_rg_holder(rg_keeper)
        if len(rg_names) == 0:
            return None, (rg_keeper, owner)
        rg_keeper_id = rg_names[0][0]
        self.rg_keepers[rg_keeper_id].whose = owner
        return (owner, self.rg_keepers[rg_keeper_id].name), None

    def write_owner(self, rg_name: str, owner: str) -> None:
        for Id, rg_keeper in self.rg_keepers.items():
            if not rg_keeper.whose and rg_keeper.name == rg_name:
                self.rg_keepers[Id].whose = owner
                return

    def save_as(self, id=0):
        data = {Id: vars(self.rg_keepers[Id]) for Id in self.rg_keepers }
        with open(f"rg_info_{id}.json", "w") as f:
            json.dump(data, f, indent=4)

    def get_ranking(self) -> Dict[str, int]:
        ranking: Dict[str, int] = {}
        for Id in self.rg_keepers:
            rg_keeper = self.rg_keepers[Id]
            if not rg_keeper.whose:
                continue
            whose = extract_brackets(rg_keeper.whose)
            if not whose:
                continue
            rg = int(rg_keeper.rg.replace(',', ''))
            for every in whose:
                if len(every) > 5:
                    continue
                every = every.lower()
                every = every.replace('с', 'c').replace('і', 'i')  # anty death tymczasowo
                if not every in ranking:
                    ranking[every] = 0
                ranking[every] += rg
        return dict(sorted(ranking.items(), key=lambda item: item[1], reverse=True))
