from Ikariam.api.session import IkaBot, ensure_action_request
from Ikariam.dataStructure import Troops, Fleets, CITY_VIEW, UpdateData


class Hydra(IkaBot):
    def __init__(self, gf_token, nick):
        super().__init__(gf_token, nick)
        self.ships = []
        self.units = []
        self.best_damage = []

    @ensure_action_request
    def get_abyssal_stats(self, ships=False):
        data = {
            "view": "abyssalAmbushParticipate",
            "activeTab": "participateShips" if ships else "participateUnits",
            "backgroundView": "workmap_iso",
            "templateView": "abyssalAmbushParticipate",
            "actionRequest": self.actionrequest,
            "ajax": 1
        }
        if self._send_request(data, get_html=True):
            return self.updateTemplateData

    def get_info(self):
        unitsdata = self.get_abyssal_stats()
        shipsdata = self.get_abyssal_stats(True)

        self.best_damage = sorted(unitsdata['militaryIcons'] + shipsdata['militaryIcons'], key=lambda x: float(x['strength']), reverse=True)

        return self.best_damage

    @ensure_action_request
    def view_ambush(self):
        data = {
            "view": "abyssalAmbushParticipate",
            "activeTab": "participateUnits",
            "islandX": 101,
            "islandY": 36,
            "oldBackgroundView": CITY_VIEW,
            "cityWorldviewScale": 1,
            "backgroundView": "worldmap_iso",
            "templateView": "abyssalAmbush",
            "actionRequest": self.actionrequest,
            "ajax": 1
        }
        if self._send_request(data):
            return self.data

    @ensure_action_request
    def send_attack(self, units: Troops | Fleets) -> UpdateData:
        data = units.build_dict_for_movement(all=True, upkeep=False)
        data['action'] = "abyssalAmbushParticipate"
        data['actionRequest'] = self.actionrequest
        data['unitType'] = "army" if isinstance(units, Troops) else "fleet"
        data['jetPropulsion'] = 0
        data['activeTab'] = "participateUnits" if isinstance(units, Troops) else "participateShips"
        data['backgroundView'] = "worldmap_iso"
        data['templateView'] = "abyssalAmbushParticipate"
        data['ajax'] = 1
        del data['cargo_army_310']
        del data['cargo_army_311']
        # print(data)
        if self._send_request(data, index=True):
            return self.data
