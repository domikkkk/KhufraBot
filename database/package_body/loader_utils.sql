create or replace PACKAGE BODY loader_utils IS

    PROCEDURE LOAD_FILE (p_filename VARCHAR2)
    IS
        l_bfile BFILE;
        l_clob  CLOB;

        l_dest_offset INTEGER := 1;
        l_src_offset  INTEGER := 1;
        l_lang_ctx    INTEGER := DBMS_LOB.DEFAULT_LANG_CTX;
        l_warning     INTEGER;

        l_server_id   NUMBER;
    BEGIN
        l_bfile := BFILENAME(JSONDIR, p_filename);
        l_server_id := TO_NUMBER(REPLACE(p_filename, '.json', ''));
        DBMS_LOB.CREATETEMPORARY(l_clob, TRUE);
        DBMS_LOB.FILEOPEN(l_bfile, DBMS_LOB.FILE_READONLY);

        DBMS_LOB.LOADCLOBFROMFILE(
            dest_lob     => l_clob,
            src_bfile    => l_bfile,
            amount       => DBMS_LOB.GETLENGTH(l_bfile),
            dest_offset  => l_dest_offset,
            src_offset   => l_src_offset,
            bfile_csid   => DBMS_LOB.DEFAULT_CSID,
            lang_context => l_lang_ctx,
            warning      => l_warning
        );

        DBMS_LOB.FILECLOSE(l_bfile);

        INSERT INTO ISLANDS_JSON VALUES (l_clob, l_server_id, SYSTIMESTAMP);
        DBMS_LOB.FREETEMPORARY(l_clob);
        COMMIT;
    END LOAD_FILE;


    procedure load_all (p_server_id NUMBER)
    IS
        l_clob  CLOB;

        l_root JSON_OBJECT_T;
        l_keys1 JSON_KEY_LIST;
        l_keys2 JSON_KEY_LIST;
        l_cities JSON_ARRAY_T;

        l_key1 VARCHAR2(10);
        l_key2 VARCHAR2(10);

        l_obj1 JSON_OBJECT_T;
        l_obj2 JSON_OBJECT_T;

        l_exists NUMBER;

        v_island_id     NUMBER;
        v_island_name   VARCHAR2(50);
        v_resource_id   NUMBER;
        v_resource      VARCHAR2(10);
        v_wonder_id     NUMBER;
        v_wonder        VARCHAR2(20);
        
        v_city JSON_OBJECT_T;

        v_city_id       NUMBER;
        v_city_name     VARCHAR2(50);
        v_city_level    NUMBER;

        v_player_id     NUMBER;
        v_player_name   VARCHAR2(50);
        v_state         VARCHAR2(20);
        v_ally_id       NUMBER;
        v_ally_tag      VARCHAR2(10);
    BEGIN
        SELECT data
        INTO l_clob
        FROM ISLANDS_JSON
        WHERE SERVER = p_server_id
        ORDER BY UPDATE_DATE DESC
        FETCH FIRST 1 ROW ONLY;
        --
        l_root := JSON_OBJECT_T.parse(l_clob);

        l_keys1 := l_root.get_keys;

        -- execute immediate 'truncate table cities';
        -- execute immediate 'truncate table players';
        -- execute immediate 'truncate table islands';

        UPDATE CITIES
            SET ISVALID = FALSE
        WHERE SERVER_ID = p_server_id;

        FOR i IN l_keys1.FIRST..l_keys1.LAST LOOP
            l_key1 := l_keys1(i);

            l_obj1 := l_root.get_object(l_key1);

            l_keys2 := l_obj1.get_keys;

            FOR j IN l_keys2.FIRST..l_keys2.LAST LOOP
                l_key2 := l_keys2(j);

                l_obj2 := l_obj1.get_object(l_key2);
                v_island_id := l_obj2.get_number('id');
                --
                SELECT COUNT(1)
                INTO l_exists
                FROM ISLANDS
                WHERE ID = v_island_id
                  AND SERVER_ID = p_server_id;
                --
                IF l_exists = 0 THEN
                    v_island_name := l_obj2.get_string('name');
                    v_resource_id := TO_NUMBER(l_obj2.get_string('resource'));
                    v_resource := CASE WHEN l_obj2.get_string('resource') = '1' THEN 'WINE'
                                        WHEN l_obj2.get_string('resource') = '2' THEN 'MARBLE'
                                        WHEN l_obj2.get_string('resource') = '3' THEN 'CRISTAL'
                                        WHEN l_obj2.get_string('resource') = '4' THEN 'SULFUR'
                                    END;
                    v_wonder_id := TO_NUMBER(l_obj2.get_string('wonder'));
                    v_wonder := CASE WHEN l_obj2.get_string('wonder') = '1' THEN 'HEPHAEUSTUS'
                                    WHEN l_obj2.get_string('wonder') = '2' THEN 'HADES'
                                    WHEN l_obj2.get_string('wonder') = '3' THEN 'DEMETER'
                                    WHEN l_obj2.get_string('wonder') = '4' THEN 'ATHENA'
                                    WHEN l_obj2.get_string('wonder') = '5' THEN 'HERMES'
                                    WHEN l_obj2.get_string('wonder') = '6' THEN 'ARES'
                                    WHEN l_obj2.get_string('wonder') = '7' THEN 'POSEIDON'
                                    WHEN l_obj2.get_string('wonder') = '8' THEN 'COLOSSUS'
                                END;
                    INSERT INTO ISLANDS ( ID
                                        , X
                                        , Y
                                        , NAME
                                        , LUXURY_RESOURCE_ID
                                        , LUXURY_RESOURCE
                                        , WONDER_ID
                                        , WONDER
                                        , SERVER_ID
                                        )
                                        VALUES
                                        ( v_island_id
                                        , TO_NUMBER(l_key1)
                                        , TO_NUMBER(l_key2)
                                        , v_island_name
                                        , v_resource_id
                                        , v_resource
                                        , v_wonder_id
                                        , v_wonder
                                        , p_server_id
                                        );
                END IF;
                
                l_cities := l_obj2.get_array('cities');

                IF l_cities.get_size > 0 THEN
                    FOR k IN 0..l_cities.get_size - 1 loop
                        v_city := TREAT(l_cities.get(k) AS JSON_OBJECT_T);
                        --
                        v_player_id := v_city.get_number('ownerId');
                        v_state := v_city.get_string('state');
                        v_player_name := v_city.get_string('ownerName');
                        v_ally_id := v_city.get_number('ownerAllyId');
                        v_ally_tag := v_city.get_string('ownerAllyTag');
                        --
                        MERGE INTO PLAYERS p
                        USING (
                            SELECT v_player_id AS ID,
                                v_player_name AS NAME,
                                v_ally_id AS ALLY_ID,
                                v_ally_tag AS ALLY_TAG,
                                v_state AS STATE,
                                p_server_id AS SERVER_ID
                            FROM DUAL
                        ) src
                        ON (
                            p.ID = src.ID
                            AND p.SERVER_ID = src.SERVER_ID
                        )
                        WHEN MATCHED THEN
                            UPDATE SET
                                p.NAME = src.NAME,
                                p.ALLY_ID = src.ALLY_ID,
                                p.ALLY_TAG = src.ALLY_TAG,
                                p.STATE = src.STATE,
                                p.UPDATE_DATE = SYSTIMESTAMP
                        WHEN NOT MATCHED THEN
                            INSERT (
                                ID,
                                NAME,
                                ALLY_ID,
                                ALLY_TAG,
                                STATE,
                                SERVER_ID
                            )
                            VALUES (
                                src.ID,
                                src.NAME,
                                src.ALLY_ID,
                                src.ALLY_TAG,
                                src.STATE,
                                src.SERVER_ID
                            );
                        --
                        v_city_id := v_city.get_string('id');
                        v_city_name := v_city.get_string('name');
                        v_city_level := v_city.get_number('level');
                        --
                        MERGE INTO CITIES ci
                        USING (
                            SELECT v_city_id AS ID,
                                v_city_name AS NAME,
                                v_city_level AS CITY_LEVEL,
                                p_server_id AS SERVER_ID
                            FROM DUAL
                        ) src
                        ON (
                            ci.ID = src.ID
                            AND ci.SERVER_ID = src.SERVER_ID
                        )
                        WHEN MATCHED THEN
                            UPDATE SET
                                ci.NAME = src.NAME,
                                ci.CITY_LEVEL = src.CITY_LEVEL,
                                ci.ISVALID = TRUE,
                                ci.UPDATE_DATE = SYSTIMESTAMP
                        WHEN NOT MATCHED THEN
                            INSERT (
                                ID,
                                NAME,
                                CITY_LEVEL,
                                ISLAND_ID,
                                PLAYER_ID,
                                SERVER_ID,
                                ISVALID
                            )
                            VALUES (
                                src.ID,
                                src.NAME,
                                src.CITY_LEVEL,
                                v_island_id,
                                v_player_id,
                                p_server_id,
                                TRUE
                            );
                    END LOOP;
                END IF;

            END LOOP;

            COMMIT;
        END LOOP;

    END load_all;

END loader_utils;
/
