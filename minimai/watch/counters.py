from sonolus.script.archetype import EntityRef, WatchArchetype, entity_memory
from sonolus.script.containers import sort_linked_entities
from sonolus.script.runtime import is_replay, time

from minimai.lib import archetype_names
from minimai.lib.counter import (
    FAST_ROW,
    LATE_ROW,
    CategoryCounts,
    JudgmentCounts,
    draw_achievement_display,
    draw_center_counter,
    draw_dx_rank,
    draw_grade_combo_display,
    draw_judgment_rows,
    draw_note_counts,
    get_judgment_row,
)
from minimai.lib.game import ArcadeJudgment
from minimai.lib.layout import CounterLayout
from minimai.lib.options import Options
from minimai.lib.scoring import (
    Grade,
    NoteCategory,
    ScoreMemory,
    ScoreSnapshot,
    get_achievement_from_101,
    get_dx,
    get_dx_rank,
    get_break_base,
    get_break_bonus,
    get_dx_rank_margin,
    get_fast_late,
    get_normal_base,
    get_note_weight,
    set_score_snapshot,
)
from minimai.lib.streams import STREAM_START_TIME, Streams
from minimai.watch.base import ScoreTimeline, WatchScoredBase


class WatchCounters(WatchArchetype):
    """The center counter and the judgment counter, each by its own options. The score is the replay's score
    stream, or without a replay the score timeline's (every note a critical perfect); the counts are the timeline's."""

    name = archetype_names.COUNTERS

    # The last note judged by now on the score timeline (0: none yet), and the notes up to it.
    cursor: EntityRef[WatchScoredBase] = entity_memory()
    count: int = entity_memory()
    base: float = entity_memory()
    bonus: float = entity_memory()
    # By WATCH_JUDGES, and by NoteCategory.
    judgments: JudgmentCounts = entity_memory()
    judged: CategoryCounts = entity_memory()

    def spawn_time(self) -> float:
        return -1e8

    def despawn_time(self) -> float:
        return 1e8

    def update_sequential(self):
        self.move_cursor()
        if is_replay():
            set_score_snapshot(Streams.score.get_previous_inclusive(time()))
        else:
            set_score_snapshot(self.get_timeline_snapshot())

    def update_parallel(self):
        draw_center_counter()
        if CounterLayout.scale > 0:
            draw_dx_rank(CounterLayout.dx, get_dx_rank(), get_dx_rank_margin())
            draw_judgment_rows(self.judgments)
            draw_achievement_display(get_achievement_from_101())
            draw_grade_combo_display(ScoreMemory.combo, ScoreMemory.grade)
            draw_note_counts(self.judged, ScoreTimeline.totals)

    def move_cursor(self):
        """A note a step: back while the cursor's note is after now, then on while the next one isn't. A seek walks
        from where it was."""
        stepping = True
        while stepping:
            note_index = 0
            sign = 1
            if self.cursor.index > 0 and self.cursor.get().judged_time > time():
                note_index = self.cursor.index
                sign = -1
                self.cursor.index = self.cursor.get().score_prev.index
            else:
                next_index = ScoreTimeline.head.index
                if self.cursor.index > 0:
                    next_index = self.cursor.get().score_next.index
                if next_index > 0 and WatchScoredBase.at(next_index).judged_time <= time():
                    note_index = next_index
                    self.cursor.index = next_index
            stepping = note_index > 0
            if stepping:
                note = WatchScoredBase.at(note_index)
                self.count_judgment(note.note_category, note.arcade_judgment, note.accuracy, sign)

    def count_judgment(self, category: NoteCategory, judgment: ArcadeJudgment, error: float, sign: int):
        """Adds a judged note (``sign`` 1), or takes it off (-1)."""
        self.count += sign
        # A critical perfect's score (read without a replay).
        if category == NoteCategory.BREAK:
            self.base += sign * get_break_base()
            self.bonus += sign * get_break_bonus()
        else:
            self.base += sign * get_normal_base() * get_note_weight(category)
        self.judgments[get_judgment_row(judgment)] += sign
        fast_late = get_fast_late(judgment, error)
        if fast_late < 0:
            self.judgments[FAST_ROW] += sign
        elif fast_late > 0:
            self.judgments[LATE_ROW] += sign
        self.judged[category] += sign

    def get_timeline_snapshot(self) -> ScoreSnapshot:
        life = 0
        if Options.life_challenge > 0:
            life = max(Options.life_challenge - Options.critical_perfect_loss * self.count, 0)
        return ScoreSnapshot(
            base_earned=self.base,
            base_lost=0,
            bonus_earned=self.bonus,
            bonus_lost=0,
            dx_earned=get_dx() * self.count,
            dx_lost=0,
            combo=self.count,
            grade=Grade.AP_PLUS,
            life=life,
        )


def build_score_timeline():
    """Preprocess, after every note's: sorts the score timeline, and finds when a replay's Life Challenge ended."""
    ScoreTimeline.challenge_end_time = 1e8
    if is_replay() and Options.life_challenge > 0 and Options.end_at_zero_life:
        for at, snapshot in Streams.score.iter_items_from(STREAM_START_TIME):
            if snapshot.life <= 0:
                ScoreTimeline.challenge_end_time = at
                break
    if ScoreTimeline.head.index == 0:
        return
    ScoreTimeline.head.index = sort_linked_entities(
        ScoreTimeline.head,
        get_value=lambda note: note.judged_time,
        get_next_ref=lambda note: note.score_next,
        get_prev_ref=lambda note: note.score_prev,
    ).index
