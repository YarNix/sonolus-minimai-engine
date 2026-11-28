from math import pi

from sonolus.script.runtime import HorizontalAlign, runtime_ui
from sonolus.script.ui import (
    EaseType,
    UiAnimation,
    UiAnimationTween,
    UiConfig,
    UiJudgmentErrorPlacement,
    UiJudgmentErrorStyle,
    UiMetric,
    UiVisibility,
)
from sonolus.script.vec import Vec2

from minimai.lib.counter import CenterDisplay
from minimai.lib.layout import (
    SONOLUS_COMBO_HEIGHT,
    TUTORIAL_INSTRUCTION_CENTER,
    TUTORIAL_INSTRUCTION_SIZE,
    UI_BAR_HEIGHT,
    UI_GAP,
    UI_PROGRESS_GRAPH_HEIGHT,
    Layout,
    get_sonolus_judgment_anchor,
    get_sonolus_judgment_height,
    get_ui_box,
    layout_px_size,
    layout_ring_point,
    to_screen,
)
from minimai.lib.options import Options

ui_config = UiConfig(
    scope="Sekai",
    primary_metric=UiMetric.ARCADE,
    secondary_metric=UiMetric.LIFE,
    menu_visibility=UiVisibility(scale=1, alpha=1),
    judgment_visibility=UiVisibility(scale=1, alpha=1),
    combo_visibility=UiVisibility(scale=1, alpha=1),
    progress_visibility=UiVisibility(scale=1, alpha=1),
    primary_metric_visibility=UiVisibility(scale=1, alpha=1),
    secondary_metric_visibility=UiVisibility(scale=1, alpha=1),
    tutorial_navigation_visibility=UiVisibility(scale=1, alpha=1),
    tutorial_instruction_visibility=UiVisibility(scale=1, alpha=1),
    judgment_animation=UiAnimation(
        scale=UiAnimationTween(
            start=0,
            end=1,
            duration=0.075,
            ease=EaseType.LINEAR,
        ),
        alpha=UiAnimationTween(
            start=1,
            end=0,
            duration=0.3,
            ease=EaseType.NONE,
        ),
    ),
    combo_animation=UiAnimation(
        scale=UiAnimationTween(
            start=0.6,
            end=1,
            duration=0.15,
            ease=EaseType.LINEAR,
        ),
        alpha=UiAnimationTween(
            start=1,
            end=1,
            duration=0,
            ease=EaseType.LINEAR,
        ),
    ),
    judgment_error_style=UiJudgmentErrorStyle.LATE,
    judgment_error_placement=UiJudgmentErrorPlacement.TOP,
    judgment_error_min=20,
)


def init_ui():
    ui = runtime_ui()

    gap = UI_GAP
    # Laid out in the view, then turned onto the screen with it.
    rotation = Layout.view_angle * 180 / pi
    box = get_ui_box()
    # show_ui = not Options.hide_ui
    show_ui = True
    # The center counter shows it, unless Center Display asks for Sonolus' (the life counter takes the center first).
    show_combo = Options.center_display == CenterDisplay.SONOLUS_COMBO and Options.life_challenge == 0
    # The judge text at each note shows instead, unless the option asks for Sonolus'.
    show_judgment = Options.sonolus_judgment

    ui.menu.update(
        anchor=to_screen(box.tr),
        pivot=Vec2(1, 1),
        rotation=rotation,
        dimensions=Vec2(UI_BAR_HEIGHT, UI_BAR_HEIGHT) * ui.menu_config.scale,
        alpha=ui.menu_config.alpha * show_ui,
        horizontal_align=HorizontalAlign.CENTER,
        background=True,
    )
    ui.primary_metric_bar.update(
        anchor=to_screen(box.tl),
        pivot=Vec2(0, 1),
        rotation=rotation,
        dimensions=Vec2(0.75, UI_BAR_HEIGHT) * ui.primary_metric_config.scale,
        alpha=ui.primary_metric_config.alpha * show_ui,
        horizontal_align=HorizontalAlign.LEFT,
        background=True,
    )
    ui.primary_metric_value.update(
        anchor=to_screen(box.tl + Vec2(0.715, -0.035) * ui.primary_metric_config.scale),
        pivot=Vec2(1, 1),
        rotation=rotation,
        dimensions=Vec2(0, 0.08) * ui.primary_metric_config.scale,
        alpha=ui.primary_metric_config.alpha * show_ui,
        horizontal_align=HorizontalAlign.RIGHT,
        background=False,
    )
    ui.secondary_metric_bar.update(
        anchor=to_screen(box.tr - Vec2(gap, 0) - Vec2(UI_BAR_HEIGHT, 0) * ui.menu_config.scale),
        pivot=Vec2(1, 1),
        rotation=rotation,
        dimensions=Vec2(0.55, UI_BAR_HEIGHT) * ui.secondary_metric_config.scale,
        alpha=ui.secondary_metric_config.alpha * show_ui,
        horizontal_align=HorizontalAlign.LEFT,
        background=True,
    )
    ui.secondary_metric_value.update(
        anchor=to_screen(
            box.tr
            - Vec2(gap, 0)
            - Vec2(UI_BAR_HEIGHT, 0) * ui.menu_config.scale
            - Vec2(0.035, 0.035) * ui.secondary_metric_config.scale
        ),
        pivot=Vec2(1, 1),
        rotation=rotation,
        dimensions=Vec2(0, 0.08) * ui.secondary_metric_config.scale,
        alpha=ui.secondary_metric_config.alpha * show_ui,
        horizontal_align=HorizontalAlign.RIGHT,
        background=False,
    )
    # At the ring center, in place of the center counter, with its opacity.
    combo_anchor = to_screen(layout_ring_point(Vec2(0, 0)))
    combo_height = layout_px_size(SONOLUS_COMBO_HEIGHT)
    combo_alpha = ui.combo_config.alpha * Options.center_display_opacity * show_ui * show_combo
    ui.combo_value.update(
        anchor=combo_anchor,
        pivot=Vec2(0.5, 0.5),
        rotation=rotation,
        dimensions=Vec2(0, combo_height) * ui.combo_config.scale,
        alpha=combo_alpha,
        horizontal_align=HorizontalAlign.CENTER,
        background=False,
    )
    ui.combo_text.update(
        anchor=combo_anchor,
        pivot=Vec2(0.5, -2.25),
        rotation=rotation,
        dimensions=Vec2(0, combo_height * 0.25) * ui.combo_config.scale,
        alpha=combo_alpha,
        horizontal_align=HorizontalAlign.CENTER,
        background=False,
    )
    judgment_height = get_sonolus_judgment_height()
    ui.judgment.update(
        anchor=to_screen(get_sonolus_judgment_anchor(judgment_height)),
        pivot=Vec2(0.5, 0.5),
        rotation=rotation,
        dimensions=Vec2(0, judgment_height),
        alpha=ui.judgment_config.alpha * show_ui * show_judgment,
        horizontal_align=HorizontalAlign.CENTER,
        background=False,
    )
    ui.progress.update(
        anchor=to_screen(box.bl),
        pivot=Vec2(0, 0),
        rotation=rotation,
        dimensions=Vec2(box.w, UI_BAR_HEIGHT * ui.progress_config.scale),
        alpha=ui.progress_config.alpha * show_ui,
        horizontal_align=HorizontalAlign.CENTER,
        background=True,
    )
    ui.progress_graph.update(
        anchor=to_screen(box.bl + Vec2(0, gap + UI_BAR_HEIGHT * ui.progress_config.scale)),
        pivot=Vec2(0, 0),
        rotation=rotation,
        dimensions=Vec2(box.w, UI_PROGRESS_GRAPH_HEIGHT * ui.progress_config.scale),
        alpha=ui.progress_config.alpha * show_ui,
        horizontal_align=HorizontalAlign.CENTER,
        background=True,
    )
    ui.previous.update(
        anchor=to_screen(Vec2(box.l, box.center.y)),
        pivot=Vec2(0, 0.5),
        rotation=rotation,
        dimensions=Vec2(0.15, 0.15) * ui.navigation_config.scale,
        alpha=ui.navigation_config.alpha,
        background=True,
    )
    ui.next.update(
        anchor=to_screen(Vec2(box.r, box.center.y)),
        pivot=Vec2(1, 0.5),
        rotation=rotation,
        dimensions=Vec2(0.15, 0.15) * ui.navigation_config.scale,
        alpha=ui.navigation_config.alpha,
        background=True,
    )
    ui.instruction.update(
        anchor=to_screen(layout_ring_point(TUTORIAL_INSTRUCTION_CENTER)),
        pivot=Vec2(0.5, 0.5),
        rotation=rotation,
        dimensions=layout_px_size(TUTORIAL_INSTRUCTION_SIZE) * ui.instruction_config.scale,
        alpha=ui.instruction_config.alpha,
        background=True,
    )
