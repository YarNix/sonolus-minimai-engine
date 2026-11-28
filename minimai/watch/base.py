from __future__ import annotations

from sonolus.script.archetype import EntityRef, StandardImport, WatchArchetype, entity_data, imported
from sonolus.script.globals import level_memory

from minimai.lib.counter import CategoryCounts
from minimai.lib.game import ArcadeJudgment, Button
from minimai.lib.scoring import NoteCategory

class WatchScoredBase(WatchArchetype):
    """Scored notes. The judged ones are linked in judgment order: the score timeline (watch/counters.py)."""
    # From the replay. Without one, set in preprocess: a critical perfect when the note is due.
    judged_time: float = imported(name="judgedTime")
    arcade_judgment: ArcadeJudgment = imported(name="arcadeJudgment")
    accuracy: StandardImport.ACCURACY
    standard_judgment: StandardImport.JUDGMENT

    score_next: EntityRef[WatchScoredBase] = entity_data()
    score_prev: EntityRef[WatchScoredBase] = entity_data()

    @property
    def note_category(self) -> NoteCategory:
        return NoteCategory.TAP  # Stub for override

    def add_to_score_timeline(self):
        """Preprocess, for a scored note: added to its category's total, and linked if judged."""
        ScoreTimeline.totals[self.note_category] += 1
        if self.arcade_judgment == ArcadeJudgment.NONE:
            return
        self.score_next.index = ScoreTimeline.head.index
        ScoreTimeline.head.index = self.index


@level_memory
class ScoreTimeline:
    # The first judged note (sorted by build_score_timeline).
    head: EntityRef[WatchScoredBase]
    # When End at 0 Life drops the notes left (1e8: never).
    challenge_end_time: float
    # Scored notes by NoteCategory.
    totals: CategoryCounts


def get_challenge_end_time() -> float:
    return ScoreTimeline.challenge_end_time


class WatchButtonBase(WatchScoredBase):
    """Taps, stars and holds: what an each line needs from its notes."""
    button: Button = imported(default=1)
    firework: bool = imported(default=False)

    target_time: float = entity_data()
    # When the note appears (each lines appear with it).
    start_time: float = entity_data()
    # Holds stop at the ring; taps and stars keep going when late.
    is_hold: bool = entity_data()
    # When the note despawns.
    exit_time: float = entity_data()
