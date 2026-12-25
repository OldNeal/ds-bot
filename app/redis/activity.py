from uuid import uuid4

from app.redis.base import BaseStore
from app.redis.keys import RedisKeys


class ActivityStore(BaseStore):
    _CHECK_AND_UPDATE_SCRIPT = """
-- _CHECK_AND_UPDATE_SCRIPT
local cooldown_sec  = tonumber(ARGV[2])
local history_size  = tonumber(ARGV[3])
local dedup_ttl_sec = tonumber(ARGV[4])
local jaccard       = tonumber(ARGV[5])

if redis.call('EXISTS', KEYS[1]) == 1 then
    return 1
end

local ok, candidate = pcall(cjson.decode, ARGV[1])
if not ok or type(candidate) ~= 'table' or #candidate == 0 then
    return redis.error_reply('ARGV[1] must be a non-empty JSON array')
end

local candidate_set, candidate_len = {}, 0
for _, gram in ipairs(candidate) do
    if not candidate_set[gram] then
        candidate_set[gram] = true
        candidate_len = candidate_len + 1
    end
end

if jaccard and jaccard > 0 and history_size and history_size > 0 then
    local history = redis.call('LRANGE', KEYS[2], 0, history_size - 1)
    for _, encoded in ipairs(history) do
        local decoded, previous = pcall(cjson.decode, encoded)
        if decoded and type(previous) == 'table' then
            local previous_set, previous_len = {}, 0
            for _, gram in ipairs(previous) do
                if not previous_set[gram] then
                    previous_set[gram] = true
                    previous_len = previous_len + 1
                end
            end

            local intersection = 0
            for gram in pairs(candidate_set) do
                if previous_set[gram] then
                    intersection = intersection + 1
                end
            end

            local union = candidate_len + previous_len - intersection
            if union > 0 and intersection / union >= jaccard then
                return 2
            end
        end
    end
end

redis.call('LPUSH', KEYS[2], ARGV[1])
if history_size and history_size > 0 then
    redis.call('LTRIM', KEYS[2], 0, history_size - 1)
end
if dedup_ttl_sec and dedup_ttl_sec > 0 then
    redis.call('EXPIRE', KEYS[2], dedup_ttl_sec)
end
if cooldown_sec and cooldown_sec > 0 then
    redis.call('SET', KEYS[1], '1', 'EX', cooldown_sec)
end
return 0
"""

    _VOICE_MINUTES_SCRIPT = """
local total = redis.call('INCRBY', KEYS[1], ARGV[1])
local limit = tonumber(ARGV[2])
local ready = total - total % limit
if ARGV[3] == '1' then
    ready = total
end
if ready > 0 then
    redis.call('DECRBY', KEYS[1], ready)
    redis.call('INCRBY', KEYS[2], ready)
end
return ready
"""

    async def check_and_update(
        self,
        ds_id: int,
        units: str,
        cooldown_sec: int,
        history_size: int,
        dedup_ttl_sec: int,
        dedup_jaccard: float,
    ) -> int:
        return await self.client.eval(
            self._CHECK_AND_UPDATE_SCRIPT,
            2,
            RedisKeys.ACTIVITY_COOLDOWN.format(ds_id=ds_id),
            RedisKeys.ACTIVITY_NGRAM_HISTORY.format(ds_id=ds_id),
            units,
            cooldown_sec,
            history_size,
            dedup_ttl_sec,
            dedup_jaccard,
        )

    _RESERVE_SCRIPT = """
local id = redis.call('HGET', KEYS[2], 'id')
if id then
    return {id, redis.call('HGET', KEYS[2], 'amount')}
end
local count = tonumber(redis.call('GET', KEYS[1]) or '0')
local minimum = tonumber(ARGV[1])
if count < minimum then
    return nil
end
local amount = count
if ARGV[2] == 'message' then
    amount = minimum
end
redis.call('HSET', KEYS[2], 'id', ARGV[3], 'amount', amount)
return {ARGV[3], tostring(amount)}
"""

    _ACK_SCRIPT = """
if redis.call('HGET', KEYS[2], 'id') ~= ARGV[1] then
    return 0
end
local amount = tonumber(redis.call('HGET', KEYS[2], 'amount'))
redis.call('DECRBY', KEYS[1], amount)
redis.call('DEL', KEYS[2])
return 1
"""

    async def message_incr(self, ds_id: int) -> int:
        return int(await self.client.incr(RedisKeys.ACTIVITY_MESSAGE_COUNT.format(ds_id=ds_id)))

    async def voice_minutes_incr(
        self, ds_id: int, minutes: int, limit: int, *, flush: bool = False,
    ) -> None:
        await self.client.eval(
            self._VOICE_MINUTES_SCRIPT, 2,
            RedisKeys.ACTIVITY_VOICE_MINUTES.format(ds_id=ds_id),
            self._ready_key(ds_id, 'voice'), minutes, limit, int(flush),
        )

    def _ready_key(self, ds_id: int, kind: str) -> str:
        if kind == 'message':
            return RedisKeys.ACTIVITY_MESSAGE_COUNT.format(ds_id=ds_id)
        return f'act:discord:voice:ready:{ds_id}'

    def _reservation_key(self, ds_id: int, kind: str) -> str:
        return f'act:discord:reward:pending:{kind}:{ds_id}'

    async def reserve(self, ds_id: int, kind: str, minimum: int) -> tuple[str, int] | None:
        result = await self.client.eval(
            self._RESERVE_SCRIPT, 2, self._ready_key(ds_id, kind),
            self._reservation_key(ds_id, kind), minimum, kind, uuid4().hex,
        )
        return (result[0], int(result[1])) if result else None

    async def acknowledge(self, ds_id: int, kind: str, reward_id: str) -> bool:
        return bool(await self.client.eval(
            self._ACK_SCRIPT, 2, self._ready_key(ds_id, kind),
            self._reservation_key(ds_id, kind), reward_id,
        ))
