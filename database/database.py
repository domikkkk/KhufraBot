import oracledb
import json
import discord


class SelectContext:
    def __init__(self, pool):
        self.pool = pool
        self.conn = None
        self.cur = None

    def __enter__(self):
        self.conn = self.pool.acquire()
        self.cur = self.conn.cursor()
        return self.cur

    def __exit__(self, exc_type, exc, tb):
        try:
            if self.cur:
                self.cur.close()
        finally:
            if self.conn:
                self.conn.close()


class DB:
    def __init__(self, user, password, dsn):
        self.user = user
        self.password = password
        self.dsn = dsn
        self._create_pool()
    
    def _create_pool(self):
        self.pool = oracledb.SessionPool(
            user=self.user,
            password=self.password,
            dsn=self.dsn,
            min=1,
            max=5,
            increment=1,
            threaded=True,
            getmode=oracledb.SPOOL_ATTRVAL_WAIT
        )

    def _execute_with_retry(self, func, *args, **kwargs):
        try:
            return func(*args, **kwargs)

        except oracledb.DatabaseError:
            try:
                self.pool.close()
            except:
                pass

            self._create_pool()

            return func(*args, **kwargs)

    def insert_log(self, payload: dict):
        def _run():
            with self.pool.acquire() as conn:
                with conn.cursor() as cur:
                    cur.callproc("logger.log_dc", [json.dumps(payload)])

        return self._execute_with_retry(_run)

    def _cursor(self) -> oracledb.Cursor:
        return SelectContext(self.pool)

    def get_wonder(self, cur: oracledb.Cursor, x: int, y: int) -> str:
        select_from(cur, 'ISLANDS', ['WONDER'], where_clause=f'X = {x} AND Y = {y}')
        wonder = cur.fetchone()
        if wonder is None:
            return None
        return wonder[0]

    def get_wonder_by_id(self, cur: oracledb.Cursor, id: int) -> str:
        select_from(cur, 'ISLANDS', ['WONDER'], where_clause=f'ID = {id}')
        wonder = cur.fetchone()
        if wonder is None:
            return None
        return wonder[0]


def select_from(cur: oracledb.Cursor, table: str, columns: list[str]=None, *, where_clause: str=None):
    if columns:
        cols = ','.join(columns)
    else:
        cols = '*'
    where = f' WHERE {where_clause}' if where_clause else ''
    cur.execute(f"SELECT {cols} FROM {table}{where}")


def insert_log(
        db: DB,
        interaction: discord.Interaction,
        bot: str,
        params: dict={},
        status: str= None,
        action: str= None,
        message: str=None,
        ika_server: int=None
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
    
    if ika_server:
        payload["ika_server"] = ika_server

    db.insert_log(payload)


def insert_static_log(
        db: DB,
        bot: str,
        function: str,
        guild_id: int,
        guild_name: str,
        channel_id: int,
        channel_name: str,
        params: dict={},
        status: str= None,
        action: str= None,
        message: str=None,
        ika_server: int=None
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
    
    if ika_server:
        payload["ika_server"] = ika_server
    
    db.insert_log(payload)
