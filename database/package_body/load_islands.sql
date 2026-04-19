CREATE OR REPLACE PACKAGE BODY LOAD_ISLANDS AS

    PROCEDURE LOAD_FILE (p_filename VARCHAR2)
    IS
        l_bfile BFILE;
        l_clob  CLOB;

        l_dest_offset INTEGER := 1;
        l_src_offset  INTEGER := 1;
        l_lang_ctx    INTEGER := DBMS_LOB.DEFAULT_LANG_CTX;
        l_warning     INTEGER;
    BEGIN
        l_bfile := BFILENAME(JSONDIR, p_filename);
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

        DELETE FROM ISLANDS_JSON;

        INSERT INTO ISLANDS_JSON VALUES (l_clob);
        COMMIT;
    END LOAD_FILE;

    PROCEDURE INSERT_ISLANDS
    IS
        l_clob  CLOB;

        l_root JSON_OBJECT_T;
        l_keys1 JSON_KEY_LIST;
        l_keys2 JSON_KEY_LIST;

        l_key1 VARCHAR2(10);
        l_key2 VARCHAR2(10);

        l_obj1 JSON_OBJECT_T;
        l_obj2 JSON_OBJECT_T;

        v_id            NUMBER;
        v_name          VARCHAR2(50);
        v_resource_id   NUMBER;
        v_resource      VARCHAR2(10);
        v_wonder_id     NUMBER;
        v_wonder        VARCHAR2(20);
    BEGIN
        SELECT data INTO l_clob FROM ISLANDS_JSON;

        l_root := JSON_OBJECT_T.parse(l_clob);

        l_keys1 := l_root.get_keys;

        FOR i IN l_keys1.FIRST..l_keys1.LAST LOOP
            l_key1 := l_keys1(i);

            l_obj1 := l_root.get_object(l_key1);

            l_keys2 := l_obj1.get_keys;

            FOR j IN l_keys2.FIRST..l_keys2.LAST LOOP
                l_key2 := l_keys2(j);

                l_obj2 := l_obj1.get_object(l_key2);

                v_id := l_obj2.get_number('id');
                v_name := l_obj2.get_string('name');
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
                                    )
                                    VALUES
                                    ( v_id
                                    , TO_NUMBER(l_key1)
                                    , TO_NUMBER(l_key2)
                                    , v_name
                                    , v_resource_id
                                    , v_resource
                                    , v_wonder_id
                                    , v_wonder
                                    );
            END LOOP;

            COMMIT;
        END LOOP;

    END INSERT_ISLANDS;

END LOAD_ISLANDS;
/
