class RedisKeys:
    ACCOUNT_LINK_REQUEST = 'account-link:request:{request_id}'
    DISCORD_USERS = 'discord_id'
    DISCORD_SERVERS = 'discord_server_id'
    GENERAL_USERS = 'general_id'
    DISCORD_USER_FIELD = 'discord:{user_id}'

    ACTIVITY_COOLDOWN = 'act:discord:cd:{ds_id}'
    ACTIVITY_NGRAM_HISTORY = 'act:discord:hist:{ds_id}'
    ACTIVITY_MESSAGE_COUNT = 'act:discord:count:{ds_id}'
    ACTIVITY_VOICE_MINUTES = 'act:discord:voice:minutes:{ds_id}'
