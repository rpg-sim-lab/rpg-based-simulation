"""Day, dawn and night world_times for tests: derived from the production night definition, never a bare number."""
from src.core.calendar import NIGHT_END_TICK, NIGHT_START_TICK, TICKS_PER_DAY, is_night

DAY_WORLD_TIME = (NIGHT_END_TICK + NIGHT_START_TICK) // 2  # the middle of the day: tick 1200 of 600..1799

assert not is_night(DAY_WORLD_TIME), "DAY_WORLD_TIME must be day under the production is_night"
assert not is_night(DAY_WORLD_TIME + TICKS_PER_DAY)  # the same time on the next day is day too

DAWN_WORLD_TIME = NIGHT_END_TICK  # the first tick of day (tod 600): a scene staged here has the whole of its window ticks 600..1799 in daylight (S2a, owner #1045 7539283229: world_time 0 is midnight, an accident of compile_world's default)

assert not is_night(DAWN_WORLD_TIME) and is_night(DAWN_WORLD_TIME - 1), "DAWN_WORLD_TIME must be the first day tick under the production is_night"

NIGHT_WORLD_TIME = NIGHT_START_TICK  # the first tick of night, as DAWN_WORLD_TIME is the first tick of day

assert is_night(NIGHT_WORLD_TIME) and not is_night(NIGHT_WORLD_TIME - 1), "NIGHT_WORLD_TIME must be the first night tick under the production is_night"
assert is_night(NIGHT_WORLD_TIME + TICKS_PER_DAY)  # the same time on the next day is night too
