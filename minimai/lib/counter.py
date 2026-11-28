from enum import IntEnum, auto
from math import floor

from sonolus.script.array import Array, Dim
from sonolus.script.quad import Quad
from sonolus.script.sprite import Sprite

from minimai.lib.game import ArcadeJudgment
from minimai.lib.layer import LAYER_COUNTER, get_z
from minimai.lib.layout import (
    COUNTER_GLYPH_WIDTHS,
    COUNTER_LIFE_SIZE,
    COUNTER_PERCENT_SIZE,
    COUNTER_SMALL_SIZE,
    COUNTER_SMALL_TRACKING,
    COUNTER_STAR_SIZE,
    COUNTER_STAR_TRACKING,
    GROUP_ROWS,
    JUDGMENT_COUNTER_RULE_ALPHA,
    JUDGMENT_ROWS,
    CounterFrame,
    CounterLayout,
    layout_counter_backdrop,
    layout_counter_glyph,
    layout_counter_header_glyph,
)
from minimai.lib.options import Options
from minimai.lib.scoring import (
    Grade,
    NoteCategory,
    ScoreMemory,
    get_achievement,
    get_achievement_from_100,
    get_achievement_from_101,
    get_dx_rank,
    get_dx_rank_margin,
)
from minimai.lib.skin import COUNTER_COLOURS, COUNTER_GLYPHS, COUNTER_STYLES, WATCH_JUDGES, ActiveSkin, BaseSkin


class CenterDisplay(IntEnum):
    OFF = 0
    COMBO = auto()
    GRADE_COMBO = auto()
    ACHIEVEMENT = auto()
    ACHIEVEMENT_FROM_100 = auto()
    ACHIEVEMENT_FROM_101 = auto()
    DX_SCORE = auto()
    DX_SCORE_FROM_MAX = auto()
    DX_SCORE_RANK = auto()
    S_BORDER = auto()
    SS_BORDER = auto()
    SSS_BORDER = auto()
    SONOLUS_COMBO = auto()


class CounterGlyph(IntEnum):
    ZERO = 0
    ONE = 1
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    DOT = auto()
    PERCENT = auto()
    PLUS = auto()
    MINUS = auto()
    STAR = auto()


class CounterStyle(IntEnum):
    """What a display draws with (COUNTER_STYLES); ActiveSkin.counter_glyphs has each style's fallbacks."""

    COMBO = 0
    # By Grade.
    AP_PLUS_COMBO = auto()
    AP_COMBO = auto()
    FC_PLUS_COMBO = auto()
    FC_COMBO = auto()
    MISS_COMBO = auto()
    TRIPLE_S = auto()
    PASS_S = auto()
    PASS = auto()
    FAIL = auto()
    BORDER_SSS = auto()
    BORDER_SS = auto()
    BORDER_S = auto()
    DX = auto()
    DX_HIGH = auto()
    DX_MID = auto()
    DX_LOW = auto()
    # By ActiveSkin.counter_lives.
    HIGH_LIFE = auto()
    MID_LIFE = auto()
    LOW_LIFE = auto()
    ENDED_LIFE = auto()


assert len(CounterGlyph) == len(COUNTER_GLYPHS)
assert [style.name for style in CounterStyle] == [name.upper().replace(" ", "_") for name in COUNTER_STYLES]
assert CounterStyle.MISS_COMBO - CounterStyle.AP_PLUS_COMBO == Grade.NONE - Grade.AP_PLUS

DIGIT_WIDTH = COUNTER_GLYPH_WIDTHS[CounterGlyph.ZERO]
DOT_WIDTH = COUNTER_GLYPH_WIDTHS[CounterGlyph.DOT]
PERCENT_WIDTH = COUNTER_GLYPH_WIDTHS[CounterGlyph.PERCENT]
PLUS_WIDTH = COUNTER_GLYPH_WIDTHS[CounterGlyph.PLUS]
MINUS_WIDTH = COUNTER_GLYPH_WIDTHS[CounterGlyph.MINUS]
STAR_WIDTH = COUNTER_GLYPH_WIDTHS[CounterGlyph.STAR]

ACHIEVEMENT_DECIMALS = 4
ACHIEVEMENT_STEPS = 10**ACHIEVEMENT_DECIMALS
# Added before flooring, so a division landing just under a step (99.99999999) still shows 100.
ACHIEVEMENT_EPSILON = 1e-3

S_BORDER = 97
SS_BORDER = 99
SSS_BORDER = 100


def get_glyph_sprite(style: CounterStyle, glyph: int) -> Sprite:
    return ActiveSkin.counter_glyphs[style * len(COUNTER_GLYPHS) + glyph]


def get_grade_style(grade: Grade) -> CounterStyle:
    return CounterStyle.AP_PLUS_COMBO + grade


def get_achievement_style(achievement: float) -> CounterStyle:
    result = CounterStyle.FAIL
    if achievement >= 100:
        result = CounterStyle.TRIPLE_S
    elif achievement >= 97:
        result = CounterStyle.PASS_S
    elif achievement >= 80:
        result = CounterStyle.PASS
    return result


def get_dx_rank_style(rank: int) -> CounterStyle:
    result = CounterStyle.DX_HIGH
    if rank < 3:
        result = CounterStyle.DX_LOW
    elif rank < 5:
        result = CounterStyle.DX_MID
    return result


def get_digit_count(value: int) -> int:
    count = 1
    divisor = 10
    while divisor <= value:
        divisor *= 10
        count += 1
    return count


def draw_counter_sprite(frame: CounterFrame, sprite: Sprite, left: float, width: float, size: float) -> float:
    """Draws a glyph sprite at ``size`` of the big digits, on their baseline. Returns its right edge."""
    layout = layout_counter_glyph(frame.origin, frame.unit, left, width, size)
    sprite.draw(layout, get_z(LAYER_COUNTER).tuple, frame.alpha)
    return left + width * size


def draw_glyph(frame: CounterFrame, style: CounterStyle, glyph: int, left: float, width: float, size: float) -> float:
    return draw_counter_sprite(frame, get_glyph_sprite(style, glyph), left, width, size)


def draw_digits(
    frame: CounterFrame, value: int, count: int, style: CounterStyle, left: float, size: float, tracking: float
) -> float:
    """``value`` as ``count`` digits, with leading zeros. Returns the right edge."""
    divisor = 1
    for _ in range(count - 1):
        divisor *= 10
    while divisor >= 1:
        left = draw_glyph(frame, style, floor(value / divisor) % 10, left, DIGIT_WIDTH, size) + tracking
        divisor /= 10
    return left


def draw_integer(frame: CounterFrame, value: int, style: CounterStyle):
    """A whole number in big digits, centered."""
    count = get_digit_count(value)
    draw_digits(frame, value, count, style, -count * DIGIT_WIDTH / 2, 1, 0)


def get_percent_units(percent: float) -> int:
    """Floored to 4 decimals, in steps of 0.0001%."""
    return floor(percent * ACHIEVEMENT_STEPS + ACHIEVEMENT_EPSILON)


def draw_percent(frame: CounterFrame, units: int, style: CounterStyle):
    """As "101.0000%" (``units`` of 0.0001%): the whole part big, the decimals and % small, centered."""
    whole = floor(units / ACHIEVEMENT_STEPS)
    count = get_digit_count(whole)
    small_run = (
        (DOT_WIDTH + ACHIEVEMENT_DECIMALS * DIGIT_WIDTH) * COUNTER_SMALL_SIZE
        + PERCENT_WIDTH * COUNTER_PERCENT_SIZE
        + (ACHIEVEMENT_DECIMALS + 1) * COUNTER_SMALL_TRACKING
    )
    left = -(count * DIGIT_WIDTH + small_run) / 2
    left = draw_digits(frame, whole, count, style, left, 1, 0)
    left = draw_glyph(frame, style, CounterGlyph.DOT, left, DOT_WIDTH, COUNTER_SMALL_SIZE) + COUNTER_SMALL_TRACKING
    left = draw_digits(
        frame,
        units - whole * ACHIEVEMENT_STEPS,
        ACHIEVEMENT_DECIMALS,
        style,
        left,
        COUNTER_SMALL_SIZE,
        COUNTER_SMALL_TRACKING,
    )
    draw_glyph(frame, style, CounterGlyph.PERCENT, left, PERCENT_WIDTH, COUNTER_PERCENT_SIZE)


def draw_achievement(frame: CounterFrame, achievement: float):
    units = get_percent_units(achievement)
    draw_percent(frame, units, get_achievement_style(units / ACHIEVEMENT_STEPS))


def draw_border(frame: CounterFrame, border: float, style: CounterStyle):
    units = get_percent_units(get_achievement_from_101() - border)
    if units >= 0:
        draw_percent(frame, units, style)


def draw_signed(frame: CounterFrame, value: int, sign: int, sign_width: float, style: CounterStyle):
    """As "+0" / "-0": ``sign`` (a glyph) then ``value``, centered."""
    count = get_digit_count(value)
    left = draw_glyph(frame, style, sign, -(sign_width + count * DIGIT_WIDTH) / 2, sign_width, 1)
    draw_digits(frame, value, count, style, left, 1, 0)


def draw_dx_rank(frame: CounterFrame, rank: int, margin: int):
    if rank == 0:
        return
    style = get_dx_rank_style(rank)
    z = get_z(LAYER_COUNTER).tuple
    pitch = STAR_WIDTH * COUNTER_STAR_SIZE + COUNTER_STAR_TRACKING
    left = -(rank * pitch - COUNTER_STAR_TRACKING) / 2
    for _ in range(rank):
        layout = layout_counter_header_glyph(frame.origin, frame.unit, left, STAR_WIDTH, COUNTER_STAR_SIZE)
        get_glyph_sprite(style, CounterGlyph.STAR).draw(layout, z, frame.alpha)
        left += pitch
    draw_signed(frame, margin, CounterGlyph.PLUS, PLUS_WIDTH, style)


def get_life_style(life: int) -> CounterStyle:
    result = CounterStyle.HIGH_LIFE
    if life <= 0:
        result = CounterStyle.ENDED_LIFE
    elif life < Options.life_challenge:
        if life < 10:
            result = CounterStyle.LOW_LIFE
        elif life < 100:
            result = CounterStyle.MID_LIFE
    return result


def draw_life_counter(frame: CounterFrame, life: int):
    style = get_life_style(life)
    layout = layout_counter_backdrop(frame.origin, frame.unit, COUNTER_LIFE_SIZE)
    ring = ActiveSkin.counter_lives[style - CounterStyle.HIGH_LIFE]
    ring.draw(layout, get_z(LAYER_COUNTER, offset=-1).tuple, frame.alpha)
    draw_integer(frame, life, style)


def draw_center_counter():
    display = Options.center_display
    frame = CounterLayout.center
    if Options.life_challenge > 0:
        draw_life_counter(frame, ScoreMemory.life)
    elif display == CenterDisplay.COMBO or display == CenterDisplay.GRADE_COMBO:
        if ScoreMemory.combo > 0:
            style = CounterStyle.COMBO
            if display == CenterDisplay.GRADE_COMBO:
                style = get_grade_style(ScoreMemory.grade)
            draw_integer(frame, ScoreMemory.combo, style)
    elif display == CenterDisplay.ACHIEVEMENT:
        draw_achievement(frame, get_achievement())
    elif display == CenterDisplay.ACHIEVEMENT_FROM_100:
        draw_achievement(frame, get_achievement_from_100())
    elif display == CenterDisplay.ACHIEVEMENT_FROM_101:
        draw_achievement(frame, get_achievement_from_101())
    elif display == CenterDisplay.DX_SCORE:
        draw_integer(frame, ScoreMemory.dx_earned, CounterStyle.DX)
    elif display == CenterDisplay.DX_SCORE_FROM_MAX:
        draw_signed(frame, ScoreMemory.dx_lost, CounterGlyph.MINUS, MINUS_WIDTH, CounterStyle.DX)
    elif display == CenterDisplay.DX_SCORE_RANK:
        draw_dx_rank(frame, get_dx_rank(), get_dx_rank_margin())
    elif display == CenterDisplay.S_BORDER:
        draw_border(frame, S_BORDER, CounterStyle.BORDER_S)
    elif display == CenterDisplay.SS_BORDER:
        draw_border(frame, SS_BORDER, CounterStyle.BORDER_SS)
    elif display == CenterDisplay.SSS_BORDER:
        draw_border(frame, SSS_BORDER, CounterStyle.BORDER_SSS)


# ==== Judgment counter ============================================================================


JudgmentCounts = Array[int, Dim[7]]
CategoryCounts = Array[int, Dim[5]]
assert len(WATCH_JUDGES) == JUDGMENT_ROWS == JudgmentCounts.size()
assert len(NoteCategory) == CategoryCounts.size()

FAST_ROW = GROUP_ROWS
LATE_ROW = GROUP_ROWS + 1
NOTE_CATEGORIES = tuple(NoteCategory)
# Count colours: by WATCH_JUDGES, and by NoteCategory then the total.
JUDGMENT_COLOURS = tuple(
    COUNTER_COLOURS.index(colour) for colour in ("Gold", "Yellow", "Pink", "Green", "Silver", "Blue", "Red")
)
CATEGORY_COLOURS = tuple(
    COUNTER_COLOURS.index(colour) for colour in ("Pink", "Pink", "Blue", "Blue", "Red", "Silver")
)


def get_judgment_row(judgment: ArcadeJudgment) -> int:
    """By WATCH_JUDGES: perfect is both perfects, great all three greats."""
    result = 4
    if judgment == ArcadeJudgment.CRITICAL_PERFECT:
        result = 0
    elif judgment <= ArcadeJudgment.LOW_PERFECT:
        result = 1
    elif judgment <= ArcadeJudgment.LOW_GREAT:
        result = 2
    elif judgment == ArcadeJudgment.GOOD:
        result = 3
    return result


def get_colour_glyph(colour: int, glyph: int) -> Sprite:
    return BaseSkin.counter_glyphs[colour * len(COUNTER_GLYPHS) + glyph]


def draw_count(frame: CounterFrame, value: int, colour: int, left: float):
    """``value`` in a colour group's digits from ``left``."""
    divisor = 1
    for _ in range(get_digit_count(value) - 1):
        divisor *= 10
    while divisor >= 1:
        left = draw_counter_sprite(frame, get_colour_glyph(colour, floor(value / divisor) % 10), left, DIGIT_WIDTH, 1)
        divisor /= 10


def draw_count_right(frame: CounterFrame, value: int, colour: int):
    draw_count(frame, value, colour, -get_digit_count(value) * DIGIT_WIDTH)


def draw_judgment_header(quad: Quad, sprite: Sprite):
    if sprite.is_available:
        sprite.draw(quad, get_z(LAYER_COUNTER).tuple, CounterLayout.alpha)


def draw_achievement_display(achievement: float):
    """The achievement, its header word above it."""
    draw_achievement(CounterLayout.achievement, achievement)
    if CounterLayout.has_achievement_header:
        style = get_achievement_style(get_percent_units(achievement) / ACHIEVEMENT_STEPS)
        header = BaseSkin.counter_achievement_headers[style - CounterStyle.TRIPLE_S]
        draw_judgment_header(CounterLayout.achievement_header, header)


def draw_grade_combo_display(combo: int, grade: Grade):
    """The combo in its grade's style, its header word above it."""
    draw_integer(CounterLayout.combo, combo, get_grade_style(grade))
    if CounterLayout.has_combo_header:
        draw_judgment_header(CounterLayout.combo_header, BaseSkin.counter_grade_combo_headers[grade])


def draw_judgment_rows(counts: JudgmentCounts):
    """A label and a count per WATCH_JUDGES."""
    z = get_z(LAYER_COUNTER).tuple
    fallbacks = (
        ActiveSkin.judge_critical_perfect,
        ActiveSkin.judge_perfect,
        ActiveSkin.judge_great,
        ActiveSkin.judge_good,
        ActiveSkin.judge_miss,
        ActiveSkin.judge_fast,
        ActiveSkin.judge_late,
    )
    for row, fallback in enumerate(fallbacks):
        layout = CounterLayout.judgment_rows[row]
        label = BaseSkin.watch_judges[row]
        if label.is_available:
            label.draw(layout.label, z, CounterLayout.alpha)
        else:
            fallback.draw(layout.fallback, z, CounterLayout.alpha)
        draw_count_right(layout.count, counts[row], JUDGMENT_COLOURS[row])


def draw_note_icons():
    z = get_z(LAYER_COUNTER).tuple
    alpha = CounterLayout.alpha
    BaseSkin.normal_note.draw(CounterLayout.tap_icon, z, alpha)
    BaseSkin.normal_star.draw(CounterLayout.slide_icon, z, alpha)
    BaseSkin.break_note.draw(CounterLayout.break_icon, z, alpha)
    BaseSkin.hold_note_body.draw(CounterLayout.hold_icon[0], z, alpha)
    BaseSkin.hold_note_tail.draw(CounterLayout.hold_icon[1], z, alpha)
    BaseSkin.hold_note_head.draw(CounterLayout.hold_icon[2], z, alpha)
    # The bottom fan on top, as in game.
    for index in range(4):
        BaseSkin.normal_touch_fan.draw(CounterLayout.touch_fans[index], z, alpha)
    BaseSkin.normal_touch_point.draw(CounterLayout.touch_point, z, alpha)


def draw_judged_total(row: int, judged: int, total: int):
    layout = CounterLayout.note_rows[row]
    colour = CATEGORY_COLOURS[row]
    BaseSkin.white_square.draw(layout.slash, get_z(LAYER_COUNTER).tuple, CounterLayout.alpha)
    draw_count_right(layout.judged, judged, colour)
    draw_count(layout.total, total, colour, 0)


def draw_note_counts(judged: CategoryCounts, totals: CategoryCounts):
    """An icon and ``judged/total`` per NoteCategory, then the totals."""
    draw_note_icons()
    judged_sum = 0
    total_sum = 0
    for category in NOTE_CATEGORIES:
        draw_judged_total(category, judged[category], totals[category])
        judged_sum += judged[category]
        total_sum += totals[category]
    alpha = CounterLayout.alpha * JUDGMENT_COUNTER_RULE_ALPHA
    BaseSkin.white_square.draw(CounterLayout.total_rule, get_z(LAYER_COUNTER).tuple, alpha)
    draw_judged_total(len(NOTE_CATEGORIES), judged_sum, total_sum)
