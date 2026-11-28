"""Achievement, DX score, combo and grade."""

from enum import IntEnum, auto
from math import floor
from typing import Protocol, ClassVar

from sonolus.script.globals import level_memory
from sonolus.script.record import Record
from sonolus.script.runtime import level_score, level_life
from sonolus.script.archetype import LifeInfo

from minimai.lib.game import ArcadeJudgment
from minimai.lib.options import Options

class JudgmentMultiplier:
    PERFECT = 1.0
    GREAT = 0.8
    GOOD = 0.5
    MISS = 0.0

class NoteCategory(IntEnum):
    """What a note scores as (get_note_weight). Touch holds are holds; every break is a break."""
    TAP = 0
    HOLD = 1
    SLIDE = 2
    TOUCH = 3
    BREAK = 4

class Grade(IntEnum):
    """The best result still reachable."""
    AP_PLUS = 0
    AP = auto()
    FC_PLUS = auto()
    FC = auto()
    NONE = auto()

class WeightedArchetype(Protocol):
    is_scored: ClassVar[bool]
    archetype_score_multiplier: ClassVar[float]
    archetype_life: ClassVar[LifeInfo]
    key: int | float

    @classmethod
    def score_weight(cls) -> float: ...


@level_memory
class ScoreMemory:
    total_base: float
    total_bonus: float
    total_dx: float
    base_earned: float
    base_lost: float
    bonus_earned: float
    bonus_lost: float
    dx_earned: float
    dx_lost: float
    combo: int
    grade: Grade
    # Life Challenge lives left.
    life: int


class ScoreSnapshot(Record):
    """The running values of ``ScoreMemory`` for watch mode."""
    base_earned: float
    base_lost: float
    bonus_earned: float
    bonus_lost: float
    dx_earned: float
    dx_lost: float
    combo: int
    grade: Grade
    life: int


def get_score_snapshot() -> ScoreSnapshot:
    return ScoreSnapshot(
        base_earned=ScoreMemory.base_earned,
        base_lost=ScoreMemory.base_lost,
        bonus_earned=ScoreMemory.bonus_earned,
        bonus_lost=ScoreMemory.bonus_lost,
        dx_earned=ScoreMemory.dx_earned,
        dx_lost=ScoreMemory.dx_lost,
        combo=ScoreMemory.combo,
        grade=ScoreMemory.grade,
        life=ScoreMemory.life,
    )


def set_score_snapshot(snapshot: ScoreSnapshot):
    """Watch: the running values to show (sequential callbacks only)."""
    ScoreMemory.base_earned = snapshot.base_earned
    ScoreMemory.base_lost = snapshot.base_lost
    ScoreMemory.bonus_earned = snapshot.bonus_earned
    ScoreMemory.bonus_lost = snapshot.bonus_lost
    ScoreMemory.dx_earned = snapshot.dx_earned
    ScoreMemory.dx_lost = snapshot.dx_lost
    ScoreMemory.combo = snapshot.combo
    ScoreMemory.grade = snapshot.grade
    ScoreMemory.life = snapshot.life


def add_note_to_total(category: NoteCategory):
    """For a scored note (preprocess)."""
    if category == NoteCategory.BREAK:
        ScoreMemory.total_base += get_break_base()
        ScoreMemory.total_bonus += get_break_bonus()
    else:
        ScoreMemory.total_base += get_normal_base() * get_note_weight(category)
    ScoreMemory.total_dx += get_dx()
    update_life()


def get_base_rate(judgment: ArcadeJudgment) -> float:
    """Part of a non-break note's base score."""
    result = 0.0
    if judgment <= ArcadeJudgment.LOW_PERFECT:
        result = 1.0
    elif judgment <= ArcadeJudgment.LOW_GREAT:
        result = 0.8
    elif judgment == ArcadeJudgment.GOOD:
        result = 0.5
    return result

def get_fast_late(judgment: ArcadeJudgment, error: float) -> int:
    """-1 fast, 1 late, 0 neither: every hit but a critical perfect, with an error (hit minus target time)."""
    result = 0
    if ArcadeJudgment.CRITICAL_PERFECT < judgment < ArcadeJudgment.MISS and error != 0:
        result = -1 if error < 0 else 1
    return result

def get_normal_base(judgment: ArcadeJudgment = ArcadeJudgment.CRITICAL_PERFECT) -> float:
    return 500 * get_base_rate(judgment)

def get_break_base(judgment: ArcadeJudgment = ArcadeJudgment.CRITICAL_PERFECT) -> float:
    result = 0.0
    if judgment <= ArcadeJudgment.LOW_PERFECT:
        result = 2500.0
    elif judgment == ArcadeJudgment.CRITICAL_GREAT:
        result = 2000.0
    elif judgment == ArcadeJudgment.HIGH_GREAT:
        result = 1500.0
    elif judgment == ArcadeJudgment.LOW_GREAT:
        result = 1250.0
    elif judgment == ArcadeJudgment.GOOD:
        result = 1000.0
    return result


def get_break_bonus(judgment: ArcadeJudgment = ArcadeJudgment.CRITICAL_PERFECT) -> float:
    result = 0.0
    if judgment == ArcadeJudgment.CRITICAL_PERFECT:
        result = 100.0
    elif judgment == ArcadeJudgment.HIGH_PERFECT:
        result = 75.0
    elif judgment == ArcadeJudgment.LOW_PERFECT:
        result = 50.0
    elif judgment <= ArcadeJudgment.LOW_GREAT:
        result = 40.0
    elif judgment == ArcadeJudgment.GOOD:
        result = 30.0
    return result


def get_dx(judgment: ArcadeJudgment = ArcadeJudgment.CRITICAL_PERFECT) -> float:
    result = 0.0
    if judgment == ArcadeJudgment.CRITICAL_PERFECT:
        result = 3.0
    elif judgment <= ArcadeJudgment.LOW_PERFECT:
        result = 2.0
    elif judgment <= ArcadeJudgment.LOW_GREAT:
        result = 1.0
    return result


def get_grade(judgment: ArcadeJudgment, is_break: bool) -> Grade:
    """The best grade a chart with this judgment in it can still get."""
    result = Grade.NONE
    if judgment == ArcadeJudgment.CRITICAL_PERFECT or (not is_break and judgment <= ArcadeJudgment.LOW_PERFECT):
        result = Grade.AP_PLUS
    elif judgment <= ArcadeJudgment.LOW_PERFECT:
        result = Grade.AP
    elif judgment <= ArcadeJudgment.LOW_GREAT:
        result = Grade.FC_PLUS
    elif judgment == ArcadeJudgment.GOOD:
        result = Grade.FC
    return result


def init_life_challenge():
    """Preprocess."""
    ScoreMemory.life = Options.life_challenge


def get_challenge_loss(judgment: ArcadeJudgment) -> int:
    """Lives a Life Challenge loses on ``judgment``."""
    result = Options.critical_perfect_loss
    if judgment == ArcadeJudgment.MISS:
        result = Options.miss_loss
    elif judgment == ArcadeJudgment.GOOD:
        result = Options.good_loss
    elif judgment > ArcadeJudgment.LOW_PERFECT:
        result = Options.great_loss
    elif judgment > ArcadeJudgment.CRITICAL_PERFECT:
        result = Options.perfect_loss
    return result


def is_challenge_over() -> bool:
    """No lives left, and End at 0 Life: every note drops out."""
    return Options.life_challenge > 0 and Options.end_at_zero_life and ScoreMemory.life <= 0


def report_score(category: NoteCategory, judgment: ArcadeJudgment):
    """A scored note's final judgment (sequential callbacks only)."""
    if judgment == ArcadeJudgment.NONE:
        return
    is_break = category == NoteCategory.BREAK
    if is_break:
        earned = get_break_base(judgment)
        ScoreMemory.base_earned += earned
        ScoreMemory.base_lost += get_break_base() - earned
        bonus = get_break_bonus(judgment)
        ScoreMemory.bonus_earned += bonus
        ScoreMemory.bonus_lost += get_break_bonus() - bonus
    else:
        weight = get_note_weight(category)
        earned = get_normal_base(judgment) * weight
        ScoreMemory.base_earned += earned
        ScoreMemory.base_lost += get_normal_base() * weight - earned
    ScoreMemory.dx_earned += get_dx(judgment)
    ScoreMemory.dx_lost += get_dx() - get_dx(judgment)
    if judgment == ArcadeJudgment.MISS:
        ScoreMemory.combo = 0
    else:
        ScoreMemory.combo += 1
    ScoreMemory.grade = max(ScoreMemory.grade, get_grade(judgment, is_break))
    if Options.life_challenge > 0:
        ScoreMemory.life = max(ScoreMemory.life - get_challenge_loss(judgment), 0)


def get_base_total() -> float:
    return max(ScoreMemory.total_base, 1)


def get_bonus_total() -> float:
    """A chart with no break has no bonus: it tops out at 100%."""
    return max(ScoreMemory.total_bonus, 1)


def get_achievement() -> float:
    """In percent, rising from 0."""
    return ScoreMemory.base_earned / get_base_total() * 100 + ScoreMemory.bonus_earned / get_bonus_total()


def get_achievement_from_100() -> float:
    """In percent: 100 less the lost base score, plus the break bonus earned."""
    base = (ScoreMemory.total_base - ScoreMemory.base_lost) / get_base_total() * 100
    return base + ScoreMemory.bonus_earned / get_bonus_total()


def get_achievement_from_101() -> float:
    """In percent: 101 less everything lost."""
    base = (ScoreMemory.total_base - ScoreMemory.base_lost) / get_base_total() * 100
    return base + (ScoreMemory.total_bonus - ScoreMemory.bonus_lost) / get_bonus_total()


# A DX rank (✧1 to ✧5) is held while the DX score still reachable is above this part of the max.
DX_RANK_BORDERS = (0.85, 0.90, 0.93, 0.95, 0.97)


def get_dx_remaining() -> float:
    """The DX score still reachable."""
    return ScoreMemory.total_dx - ScoreMemory.dx_lost


def get_dx_rank() -> int:
    """0 below ✧1."""
    rank = 0
    ratio = get_dx_remaining() / max(ScoreMemory.total_dx, 1)
    for border in DX_RANK_BORDERS:
        if ratio > border:
            rank += 1
    return rank


def get_dx_rank_margin() -> int:
    """DX score above the current rank's border: how much can still be lost before dropping a rank."""
    lowest = 0.0
    ratio = get_dx_remaining() / max(ScoreMemory.total_dx, 1)
    for border in DX_RANK_BORDERS:
        if ratio > border:
            lowest = floor(ScoreMemory.total_dx * border) + 1
    return get_dx_remaining() - lowest


# Break use their how weight for scoring
MAX_BREAK_WEIGHT = get_break_base() / get_normal_base()

def get_note_weight(category: NoteCategory) -> float:
    """Base score against a tap's. A break's base doesn't scale (get_break_base); this is its largest."""
    result = 1.0
    if category == NoteCategory.HOLD:
        result = 2.0
    elif category == NoteCategory.SLIDE:
        result = 3.0
    elif category == NoteCategory.BREAK:
        result = MAX_BREAK_WEIGHT
    return result

def init_score_multiplier():
    level_score().update(
        perfect_multiplier=JudgmentMultiplier.PERFECT,
        great_multiplier=JudgmentMultiplier.GREAT,
        good_multiplier=JudgmentMultiplier.GOOD,
    )

CLEAR_BORDER = 0.8
LIFE_PER_WEIGHT = 25


def get_life_loss(multiplier: float, weight: float) -> int:
    return round((JudgmentMultiplier.PERFECT - multiplier) * weight * LIFE_PER_WEIGHT)


def init_life_loss(archetype: type[WeightedArchetype], weight: float):
    archetype.archetype_life.update(
        perfect_increment=-get_life_loss(JudgmentMultiplier.PERFECT, weight),
        great_increment=-get_life_loss(JudgmentMultiplier.GREAT, weight),
        good_increment=-get_life_loss(JudgmentMultiplier.GOOD, weight),
        miss_increment=-get_life_loss(JudgmentMultiplier.MISS, weight),
    )


def update_life():
    """Update initial life when score total change."""
    # Every note's base score at a perfect is its score weight in normal bases.
    total_weight = ScoreMemory.total_base / get_normal_base()
    min_lost = LIFE_PER_WEIGHT // 10
    # Life 0 needs more lost than the margin: below the border, not on it.
    initial = round(total_weight * LIFE_PER_WEIGHT * (1 - CLEAR_BORDER)) + min_lost
    level_life().update(initial=initial, maximum=initial)
