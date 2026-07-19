create or replace PACKAGE loader_utils is

    JSONDIR CONSTANT VARCHAR2(30) := 'IKA_MAP_DIR';

    PROCEDURE LOAD_FILE (p_filename VARCHAR2);

    PROCEDURE load_all (p_server_id NUMBER);

END loader_utils;
/
