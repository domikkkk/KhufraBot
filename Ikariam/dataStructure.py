from dataclasses import dataclass, field, asdict
from typing import List, Any, Dict


HEPHAEUSTUS = "1"
HADES = "2"
DEMETER = "3"
ATHENA = "4"
HERMES = "5"
ARES = "6"
POSEIDON = "7"
COLOSSUS = "8"


WINE = "1"
MARBLE = "2"
CRISTAL = "3"
SULFUR = "4"


CITY_VIEW = "city"
CITY_VIEW_TEMPLATE = "townHall"
ISLAND_VIEW = "island"
ISLAND_VIEW_TEMPLATE = ""


TEMPLE = "temple"
WONDER = "wonder"
EMBASSY = "embassy"

MIL_VIEW = "cityMilitary"
RELATED_CITY = "relatedCities"


class Units:
    from_troops = {
        'hoplici': ('303', 3),
        'giganty': ('308', 12),
        "oszczepy": ('315', 1),
        "wojownicy": ('302', 4),
        "procarze": ('301', 2),
        "lucznicy": ('313', 4),
        "strzelcy": ('304', 3),
        "tarany": ('307', 15),
        "katapulty": ('306', 25),
        "mozdzierze": ('305', 30),
        "zyrki": ('312', 15),
        "balony": ('309', 45),
        "kucharze": ('310', 10),
        "medycy": ('311', 20),
        "spartanie": ('319', 0)
    }
    from_fleets = {
        "miotacze": ('211', 25),
        "parowy": ('216', 45),
        "taranki": ('210', 15),
        "balisty": ('213', 20),
        "katapulty": ('214', 35),
        "mozdzierze": ('215', 50),
        "rakiety": ('217', 55),
        "podwodne": ('212', 50),
        "smigi": ('218', 5),
        "balony": ('219', 100),
        "pomoce": ('220', 100)
    }



@dataclass
class Rg_Keeper:
    name: str
    rg: str
    palm: bool
    whose: str=None
    old_name: str=None


@dataclass(frozen=True)
class Coords:
    x: int
    y: int


@dataclass(frozen=True)
class Cityd:
    id: int
    name: str
    pos: Coords
    level: int
    ownerId: int
    ownerName: str
    AllyId: int
    AllyTag: str=None
    state: str=None


@dataclass()
class Player:
    name: str
    id: int
    cities: List[Cityd]
    allyId: int
    allyTag: str=None


@dataclass()
class Island:
    id: int
    name: str
    cities: List[Cityd]
    pos: Coords


@dataclass(frozen=True)
class Belligerent:
    name: str
    f: str
    cityid: int


@dataclass(frozen=True)
class Attack:
    when:str
    action: str
    units: str
    who: Belligerent
    whom: Belligerent


@dataclass(frozen=True)
class Attacks:
    occupy: List[Attack]
    open_battle: List[Attack]
    station: List[Attack]


@dataclass(frozen=True)
class ActiveBattle:
    where: Belligerent
    actions: List[Attack]


@dataclass
class Troops:
    hoplici: int
    giganty: int
    oszczepy: int
    wojownicy: int
    procarze: int
    lucznicy: int
    strzelcy: int
    tarany: int
    katapulty: int
    mozdzierze: int
    zyrki: int
    balony: int
    kucharze: int
    medycy: int
    spartanie: int

    def build_dict_for_movement(self, *, all = False, upkeep = True):
        result = {}
        troops = asdict(self)
        cargo_army = 'cargo_army_'
        for troop in troops:
            data = Units.from_troops[troop]
            if all or troops[troop] > 0:
                if upkeep:
                    result[cargo_army+data[0]+'_upkeep'] = data[1]
                result[cargo_army+data[0]] = troops[troop]
        return result


@dataclass
class Fleets:
    miotacze: int
    parowy: int
    taranki: int
    balisty: int
    katapulty: int
    mozdzierze: int
    rakiety: int
    podwodne: int
    smigi: int
    balony: int
    pomoce: int

    def build_dict_for_movement(self, *, all = False, upkeep = True):
        result = {}
        fleets = asdict(self)
        cargo_fleet = 'cargo_fleet_'
        for fleet in fleets:
            data = Units.from_fleets[fleet]
            if all or fleets[fleet] > 0:
                if upkeep:
                    result[cargo_fleet+data[0]+'_upkeep'] = data[1]
                result[cargo_fleet+data[0]] = fleets[fleet]
        return result


@dataclass
class Resource:
    name: str
    gold: int
    wood: int
    wine: int
    marble: int
    crystal: int
    sulfur: int


@dataclass
class City:
    id: int
    name: str
    coords: str
    tradegood: int
    is_own: bool
    # extra: List[Any]

    def __init__(self, kwargs: dict):
        self.id: int = kwargs.get("id")
        self.name: str = kwargs.get("name")
        self.coords: str = kwargs.get("coords")
        self.tradegood: int = kwargs.get("tradegood")
        self.is_own: bool = kwargs.get("is_own")
        # self.extra: List[Any] = List(kwargs.values())  # Wszystko``


@dataclass
class CityIsland:
    type: str
    name: str
    id: int
    level: int
    ownerId: int
    ownerName: str
    ownerAllyId: int
    ownerAllyTag: str
    state: str

    def __init__(self, kwargs: dict):
        self.type = kwargs.get("type")
        self.name = kwargs.get("name")
        self.id = kwargs.get("id")
        self.level = kwargs.get("level")
        self.ownerId = kwargs.get("ownerId")
        self.ownerName = kwargs.get("ownerName")
        self.ownerAllyId = kwargs.get("ownerAllyId")
        self.ownerAllyTag = kwargs.get("ownerAllyTag")
        self.state = kwargs.get("state")


################################################################################
#                           DANE ZWRACANE Z INNYMI                             #
################################################################################

@dataclass
class Position:
    building: str  # name ale po ang
    name: str  # zależy od ustawionego języka
    buildingId: int
    canUpgrade: bool
    level: int
    groundId: int

    def __init__(self, kwargs: dict):
        if not kwargs:
            return
        self.building = kwargs.get("building")  # nazwa po ang
        self.name = kwargs.get("name")  # nazwa w języku
        self.buildingId = kwargs.get("buildingId")  # id budynku
        self.canUpgrade = kwargs.get("canUpgrade")  # czy można ulepszyć
        self.level = kwargs.get("level")  # lv budynku
        self.groundId = kwargs.get("groundId") # useless


@dataclass
class backGroundData:
    position: List[Position]  # lista budynków, a raczej pól
    id: int  # id miasta, wyspy?
    isCapital: bool
    islandId: int  # id wyspy
    islandName: str  # nazwa wyspy
    islandXCoord: int  # x
    islandYCoord: int  # y
    name: str  # nazwa miasta albo wyspy, zależy od poglądu
    underContruction: int  # index pola gdzie się coś ulepsza
    startUpgradeTime: int  # kiedy zaczęto

    # Dane z wyspy
    cities: List[CityIsland]  # miasta na wyspie
    island: int  # id wyspy
    tradegood: int
    type: int  # typ wyspy?
    wonder: str  # rodzaj cudu
    wonderLevel: int  # lv cudu
    wonderName: str  # nazwa po chuj?



    def __init__(self, kwargs: dict):
        self.id = kwargs.get("id", -1)
        self.isCapital = kwargs.get("isCapital")
        self.islandId = kwargs.get("islandId")
        self.islandName = kwargs.get("islandName")
        self.islandXCoord = kwargs.get("islandXCoord")
        self.islandYCoord = kwargs.get("islandYCoord")
        self.name = kwargs.get("name")
        self.underContruction = kwargs.get("underConstruction", -1)
        self.startUpgradeTime = kwargs.get("startUpgradeTime", -1)
        self.position = [Position(pos) for pos in kwargs.get("position", [])]

        self.cities = [CityIsland(city) for city in kwargs.get("cities", [])]
        self.island = kwargs.get("island", -1)
        self.tradegood = kwargs.get("tradegood")
        self.type = kwargs.get("type")
        self.wonder = kwargs.get("wonder")
        self.wonderLevel = int(kwargs.get("wonderLevel", -1))
        self.wonderName = kwargs.get("wonderName")


@dataclass
class curResources:
    citizens: float  # citizens < population ludzie nie w kopalniach itp
    population: float  # ludzie
    wood: int  # resource
    wine: int  # 1
    marble: int   # 2
    cristal: int  # 3
    sulfur: int  # 4

    def __init__(self, kwargs: dict):
        if not kwargs:
            return
        self.citizens = kwargs.get("citizens")
        self.population = kwargs.get("population")
        self.wood = kwargs.get("resource")
        self.wine = kwargs.get(WINE)
        self.marble = kwargs.get(MARBLE)
        self.cristal = kwargs.get(CRISTAL)
        self.sulfur = kwargs.get(SULFUR)


@dataclass
class HeaderData:
    freeFreighters: int  # transportowce
    freeTransporters: int  # handlowe
    gold: float
    godGoldResult: float
    income: float
    maxActionPoints: int
    currentResources: curResources
    producedTradegood: int
    wineSpendings: int
    maxResources: int
    upkeep: float

    def __init__(self, kwargs: dict):
        self.freeFreighters = kwargs.get("freeFreighters")
        self.freeTransporters = kwargs.get("freeTransporters")
        self.gold = float(kwargs.get("gold", "0"))
        self.godGoldResult = kwargs.get("godGoldResult")
        self.income = kwargs.get("income")
        self.maxActionPoints = kwargs.get("maxActionPoints")
        self.producedTradegood = kwargs.get("producedTradegood")
        self.wineSpendings = kwargs.get("wineSpendings")
        self.maxResources = kwargs.get("maxResources", {"0":0})["0"]
        self.upkeep = kwargs.get("upkeep")
        self.currentResources = curResources(kwargs.get("currentResources"))


@dataclass
class UpdateData:
    actionRequest: str
    backgroundData: backGroundData
    headerdata: HeaderData

    def __init__(self, kwargs: dict):
        if isinstance(kwargs, list):
            return
        backgrounddata = kwargs.get("backgroundData")
        self.actionRequest = kwargs.get("actionRequest")
        self.backgroundData = backGroundData(backgrounddata) if backgrounddata else None
        self.headerdata = HeaderData(kwargs.get("headerData"))
    

    # Dorobić w backgrounddate dane jak mamy widok wyspy

@dataclass
class SendResources:
    destCityId: int | None = None
    destIslandId: int | None = None
    transporters: int = 0
    freighters: int = 0
    capacity: int = 5  # od 1 do 5 jako ładowność
    wood: int = 0
    wine: int = 0
    marble: int = 0
    cristal: int = 0
    sulfur: int = 0

    def __post_init__(self):
        assert self.wood + self.wine + self.marble + self.cristal + self.sulfur <= (
            self.transporters * 500 + self.freighters * 50000
        ) * self.capacity / 5, "Can't send"


@dataclass
class PlantColony(SendResources):
    desiredPosition: int = field(default=0)
        