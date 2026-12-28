import asyncio
from datetime import datetime, timezone
from time import monotonic

from discord import Bot, Cog, Guild, Member, VoiceChannel, VoiceState
from apscheduler.jobstores.base import JobLookupError

from app.ds.cogs.base import BaseCog
from app.service.activity import ActivityService
from config import scheduler, settings


SECONDS_PER_MINUTE = 60


class VoiceActivityCog(BaseCog):
    service_cls = ActivityService
    job_id = 'discord_voice_activity'

    def __init__(self, bot: Bot):
        super().__init__(bot)
        self.sessions: dict[VoiceChannel, dict[Member, float]] = {}
        self.pay_task = None

    def cog_unload(self):
        try:
            scheduler.remove_job(self.job_id)
        except JobLookupError:
            pass
        if self.pay_task is not None:
            self.pay_task.cancel()

    def sync_channel(
        self, channel: VoiceChannel, now: float, *, pay_active: bool = False,
    ) -> list[tuple[Member, int]]:
        previous = self.sessions.pop(channel, {})
        if channel.guild.unavailable or channel == channel.guild.afk_channel:
            return []

        members = {member for member in channel.members if not member.bot}
        min_members = 1 if channel.guild.id == settings.test_server_id else 2
        if len(members) < min_members:
            members.clear()

        active = {member: previous.get(member, now) for member in members}
        rewards = []
        for member, started in previous.items():
            if member in active and not pay_active:
                continue
            minutes = int((now - started) // SECONDS_PER_MINUTE)
            if minutes > 0:
                rewards.append((member, minutes))
                if member in active:
                    active[member] = started + minutes * SECONDS_PER_MINUTE

        if active:
            self.sessions[channel] = active
        return rewards

    async def pay_rewards(self, rewards: list[tuple[Member, int]]) -> None:
        for member, minutes in rewards:
            service = self.service_cls(member, member.guild)
            await service.record_voice(minutes)

    @Cog.listener()
    async def on_voice_state_update(self, member: Member, before: VoiceState, after: VoiceState):
        if member.bot or before.channel == after.channel:
            return

        now = monotonic()
        rewards = []
        for channel in (before.channel, after.channel):
            if isinstance(channel, VoiceChannel):
                rewards.extend(self.sync_channel(channel, now))

        if after.channel is None:
            minutes = sum(minutes for recipient, minutes in rewards if recipient == member)
            rewards = [(recipient, minutes) for recipient, minutes in rewards if recipient != member]
            service = self.service_cls(member, member.guild)
            await service.record_voice(minutes, flush=True)

        await self.pay_rewards(rewards)

    @Cog.listener()
    async def on_ready(self):
        self.start_sessions()

    @Cog.listener()
    async def on_resumed(self):
        self.start_sessions()

    def start_sessions(self):
        now = monotonic()
        for guild in self.bot.guilds:
            self.sync_guild(guild, now)
        if scheduler.get_job(self.job_id) is None:
            scheduler.add_job(
                self.pay_active_sessions, trigger='interval', seconds=SECONDS_PER_MINUTE,
                next_run_time=datetime.now(timezone.utc), id=self.job_id,
                replace_existing=True, max_instances=1, coalesce=True, misfire_grace_time=None,
            )

    def sync_guild(self, guild: Guild, now: float) -> None:
        for channel in guild.voice_channels:
            self.sync_channel(channel, now)

    @Cog.listener('on_guild_join')
    @Cog.listener('on_guild_available')
    async def on_guild_voice_available(self, guild: Guild):
        self.sync_guild(guild, monotonic())

    @Cog.listener('on_guild_remove')
    @Cog.listener('on_guild_unavailable')
    async def on_guild_voice_unavailable(self, guild: Guild):
        for channel in tuple(self.sessions):
            if channel.guild.id == guild.id:
                self.sessions.pop(channel)

    @Cog.listener()
    async def on_disconnect(self):
        self.sessions.clear()

    async def pay_active_sessions(self):
        self.pay_task = asyncio.current_task()
        try:
            if not self.bot.is_ready():
                return

            now = monotonic()
            rewards = []
            for channel in tuple(self.sessions):
                if self.bot.get_channel(channel.id) is None:
                    self.sessions.pop(channel)
                    continue
                rewards.extend(self.sync_channel(channel, now, pay_active=True))
            await self.pay_rewards(rewards)
        finally:
            self.pay_task = None
