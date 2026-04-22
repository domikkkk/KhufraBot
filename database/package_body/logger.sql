CREATE OR REPLACE PACKAGE BODY LOGGER AS

    PROCEDURE LOG_DC (p_payload CLOB) IS
        v_bot          VARCHAR2(50);
        v_function     VARCHAR2(50);
        v_guild_id     NUMBER;
        v_guild_name   VARCHAR2(100);
        v_channel_id   NUMBER;
        v_channel_name VARCHAR2(100);
        v_user_id      NUMBER;
        v_user_name    VARCHAR2(100);
        v_status       VARCHAR2(40);
        v_action       VARCHAR2(50);
        v_params       CLOB;
        v_message      CLOB;
        v_ika_server   NUMBER;
    BEGIN
        v_bot          := JSON_VALUE(p_payload, '$.bot');
        v_function     := JSON_VALUE(p_payload, '$.function');
        v_guild_id     := JSON_VALUE(p_payload, '$.guild_id' RETURNING NUMBER);
        v_guild_name   := JSON_VALUE(p_payload, '$.guild_name');
        v_channel_id   := JSON_VALUE(p_payload, '$.channel_id' RETURNING NUMBER);
        v_channel_name := JSON_VALUE(p_payload, '$.channel_name');
        v_user_id      := JSON_VALUE(p_payload, '$.user_id' RETURNING NUMBER);
        v_user_name    := JSON_VALUE(p_payload, '$.user_name');
        v_status       := NVL(JSON_VALUE(p_payload, '$.status'), OK_STATUS);
        v_action       := JSON_VALUE(p_payload, '$.action');
        v_params       := JSON_VALUE(p_payload, '$.params' RETURNING CLOB);
        v_message      := JSON_VALUE(p_payload, '$.message' RETURNING CLOB);
        v_ika_server   := JSON_VALUE(p_payload, '$.ika_server' RETURNING NUMBER);

        INSERT INTO discord_logs(
            bot, function, guild_id, guild_name,
            channel_id, channel_name,
            user_id, user_name, status,
            action, params, message, ika_server
        )
        VALUES (
            v_bot, v_function, v_guild_id, v_guild_name,
            v_channel_id, v_channel_name,
            v_user_id, v_user_name, v_status,
            v_action, v_params, v_message, v_ika_server
        );
        COMMIT;
    END LOG_DC;

END LOGGER;
/