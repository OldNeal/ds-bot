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

    _MESSAGE_INCR_UNTIL_SCRIPT = """
local limit = tonumber(ARGV[1])

local count = redis.call('INCR', KEYS[1])

if count < limit then
    return {count, 0}
end

redis.call('DEL', KEYS[1])
return {count, 1}
"""

    _VOICE_MINUTES_SCRIPT = """
local total = redis.call('INCRBY', KEYS[1], ARGV[1])
if ARGV[3] == '1' then
    redis.call('DEL', KEYS[1])
    return total
end

local limit = tonumber(ARGV[2])
if total < limit then
    return 0
end

local remainder = total % limit
if remainder == 0 then
    redis.call('DEL', KEYS[1])
else
    redis.call('SET', KEYS[1], remainder)
end
return total - remainder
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

    async def message_incr_until(self, ds_id: int, limit: int) -> tuple[int, bool]:
        result = await self.client.eval(
            self._MESSAGE_INCR_UNTIL_SCRIPT,
            1,
            RedisKeys.ACTIVITY_MESSAGE_COUNT.format(ds_id=ds_id),
            limit,
        )
        return int(result[0]), bool(result[1])

    async def voice_minutes_incr(
        self, ds_id: int, minutes: int, limit: int, *, flush: bool = False,
    ) -> int:
        return int(await self.client.eval(
            self._VOICE_MINUTES_SCRIPT,
            1,
            RedisKeys.ACTIVITY_VOICE_MINUTES.format(ds_id=ds_id),
            minutes,
            limit,
            int(flush),
        ))
