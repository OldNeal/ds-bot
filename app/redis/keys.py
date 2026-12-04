class RedisKeys:
    ACCOUNT_LINK_REQUEST = 'account-link:request:{request_id}'
    DISCORD_USERS = 'discord_id'
    DISCORD_SERVERS = 'discord_server_id'
    GENERAL_USERS = 'general_id'
    DISCORD_USER_FIELD = 'discord:{user_id}'

    ACTIVITY_COOLDOWN = 'act:cd:{tg_id}'
    ACTIVITY_NGRAM_HISTORY = 'act:hist:{tg_id}'
    ACTIVITY_MESSAGE_COUNT = 'act:count:{tg_id}'
