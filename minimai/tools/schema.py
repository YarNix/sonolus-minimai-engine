"""The JSON objects the pack tools read and write: the packs' ``item.json`` / ``data.json``, and the
``pack.toml`` configs (docs/packs.md)."""

from typing import Literal, NotRequired, Required, TypedDict

# A plain string, or one per language code ({"en": "Deluxe", "ja": "デラックス"}).
type LocalizableText = str | dict[str, str]

# item.json keys whose values are LocalizableText (as Sonolus' build reads them).
LOCALIZED_KEYS = {"title", "subtitle", "author", "description", "artists"}


# ==== Pack files ==================================================================================


class Tag(TypedDict):
    title: LocalizableText


class ItemJson(TypedDict):
    """``item.json`` of a skin, effect or particle pack."""

    name: NotRequired[str]
    version: int
    title: LocalizableText
    subtitle: LocalizableText
    author: LocalizableText
    tags: list[Tag]
    description: LocalizableText


# A Sonolus sprite transform: each output corner coordinate ("x1".."y4") as a weighted sum of the
# quad's corner coordinates. Missing weights are 0.
type Transform = dict[str, dict[str, float]]


class SpriteFit(TypedDict, total=False):
    """A skin sprite's ``fit``: the transform that draws a part of the image across the height of a box."""

    # The box the engine draws the sprite in, skin px.
    box: list[float]
    # [x, y, w, h] of the image, canvas px; default the image's opaque area.
    rect: list[float]


class SkinSprite(TypedDict):
    name: str
    x: int
    y: int
    w: int
    h: int
    transform: Transform


class SkinData(TypedDict):
    """A skin's ``data.json``."""

    width: int
    height: int
    interpolation: bool
    sprites: list[SkinSprite]


class EffectClip(TypedDict):
    name: str
    filename: str


class EffectData(TypedDict):
    """An effect pack's ``data.json``."""

    clips: list[EffectClip]


# ==== pack.toml ===================================================================================


class ItemConfig(TypedDict, total=False):
    """``[item]``, shared by every pack."""

    title: LocalizableText
    subtitle: LocalizableText
    author: LocalizableText
    description: LocalizableText
    tags: list[LocalizableText]
    # A path in the source.
    thumbnail: str


class TextureConfig(TypedDict, total=False):
    max_size: int
    padding: int
    interpolation: bool


class Levels(TypedDict, total=False):
    multiply: float
    add: float


class CrossSection(TypedDict, total=False):
    # 1-4, clockwise from the top-right side.
    side: int
    width: int
    length: int
    radius: float | Literal["auto"]


type Size = list[int]
type Point = list[float]
# [x, y, w, h]: a negative x / y counts from the far edge, a w / h of 0 or less reaches the far edge.
type Rect = list[int]
type Color = str | list[float]


class Repeat(TypedDict, total=False):
    """Copies of a shape, each turned about ``center`` (default the image's center) from the one before."""

    count: Required[int]
    # Degrees clockwise; default an even share of a turn.
    rotate: float
    center: Point


class Shape(TypedDict, total=False):
    """A shape ``paint`` draws."""

    shape: Required[Literal["line", "rect", "circle", "arc", "polygon", "star", "regular"]]
    color: Color
    fill: bool
    width: float
    # Outlines inside the edge (default) or centered on it; lines are always centered.
    align: Literal["inside", "center"]
    # line, polygon
    points: list[Point]
    # line, arc
    cap: Literal["flat", "round"]
    # line: joined back to its first point
    closed: bool
    # rect; default the whole image
    rect: Rect
    # rect: its corners' radius; circle, arc, star, regular: the (outer) radius
    radius: float
    # circle, arc, star, regular; default the image's center
    center: Point
    # arc: degrees clockwise from the top
    start: float
    end: float
    # star
    tips: int
    inner: float
    # regular
    sides: int
    # star, regular: degrees clockwise from the top of the first corner
    rotate: float
    repeat: Repeat
    # px, Gaussian
    blur: float
    # Clears what it covers instead of drawing.
    erase: bool
    # Shapes are drawn by order (default 0), then as listed; a canvas shape with a negative order goes under
    # the fitted image.
    order: float


class Operations(TypedDict, total=False):
    """Run in this order, in the stage's px."""

    crop: Rect
    paint: list[Shape]
    flip: Literal["x", "y"]
    rotate: float


class SourceStage(Operations, total=False):
    path: str | list[str]


class CanvasStage(Operations, total=False):
    # A 0 keeps the source's size on that axis.
    size: Size
    stretch: bool


class ImageRecipe(TypedDict, total=False):
    """A sprite image's recipe, the same for the skin and particle packs. Any value may be ``"$param"`` or
    ``"-$param"``."""

    # A path (or list) is short for { path = ... }.
    source: str | list[str] | SourceStage
    canvas: CanvasStage
    cross_section: CrossSection
    tint: Color
    levels: Levels
    # Texture px per canvas px.
    scale: float
    skip: bool


class SpriteRecipe(ImageRecipe, total=False):
    """A skin sprite's recipe (``[sprites."<name>"]``)."""

    transform: Transform
    # Computes the transform instead.
    fit: SpriteFit


class ParticleSprite(ImageRecipe, total=False):
    """A particle pack's sprite (``[sprites.<id>]``); a path (or list) is short for { source = ... }."""

    # The sprite drawn instead when this one has no image.
    fallback: str


class ClipSource(TypedDict, total=False):
    """One source of an effect clip. Times are in seconds."""

    # A file stem or a path in the source; a list is tried in order.
    path: str | list[str]
    # Cut below / above this many Hz; on the whole file, before the trim.
    highpass: float
    lowpass: float
    # The filters' dB per octave: 12 (default), 24, 36, ...
    slope: int
    # [start, length], read like the skin's crop.
    trim: list[float]
    # Crossfade the trimmed part's end into the audio before its start, so it loops.
    loop: float
    reverse: bool
    speed: float
    # [in, out]
    fade: list[float]
    curve: Literal["linear", "power"]
    gain: float
    # -1 (left) to 1 (right).
    pan: float
    # When it starts in the clip.
    at: float


class ClipRecipe(TypedDict, total=False):
    """An effect clip's recipe (``[clips."<name>"]``). Any value may be ``"$param"`` or ``"-$param"``."""

    # A path is short for one source; in a list, each path is short for { path = ... }.
    sources: str | list[str | ClipSource]
    duration: float
    rate: int
    channels: int
    trim_silence: bool | float
    fade: list[float]
    curve: Literal["linear", "power"]
    gain: float
    normalize: float
    # "mp3", "ogg", "flac" or "wav"; "" for the pack's format.
    format: str
    skip: bool


class EffectConfig(TypedDict, total=False):
    """An effect source's ``pack.toml`` (and the defaults in ``tools/defaults/effect.toml``)."""

    item: ItemConfig
    # The clips' format, unless a clip sets its own; "" keeps a single source's format.
    format: str
    # A source path the recipes use -> the file to read instead.
    files: dict[str, str]
    params: dict[str, object]
    clips: dict[str, ClipRecipe]


class SkinConfig(TypedDict, total=False):
    """A skin source's ``pack.toml`` (and the defaults in ``tools/defaults/skin.toml``)."""

    item: ItemConfig
    texture: TextureConfig
    # A source path the recipes use -> the file to read instead.
    files: dict[str, str]
    params: dict[str, object]
    sprites: dict[str, SpriteRecipe]


class RepeatConfig(TypedDict, total=False):
    count: int
    # Degrees between copies; default a whole turn shared out.
    rot: float
    start: float
    # False turns the copies' positions but not their angles.
    orient: bool


class RigNode(TypedDict, total=False):
    """A node of a particle rig (``[rigs.<name>]`` is its root). Tracks are a constant or keys
    ``[[seconds, value], [seconds, value, ease], ...]``; a number may be ``{ random = [low, high], r = n }``."""

    pos: object
    rot: object
    scale: object
    sprite: str
    # Skin px: a number, or [width, height].
    size: object
    alpha: object
    color: object
    children: list["RigNode"]
    repeat: RepeatConfig
    # Its own particle group, spawned this many times.
    count: int
    # Draws another rig here, with these args.
    rig: str
    args: dict[str, object]
    # A rig's root only: its params and their defaults.
    params: dict[str, object]


class ParticleEffectConfig(TypedDict, total=False):
    rig: str
    args: dict[str, object]
    loop_copies: int
    skip: bool


class ParticleBuildConfig(TypedDict, total=False):
    max_segment_turn: float
    color_step: float
    ease_step: float


class ParticleConfig(TypedDict, total=False):
    """A particle source's ``pack.toml`` (and the defaults in ``tools/defaults/particle.toml``)."""

    item: ItemConfig
    texture: TextureConfig
    build: ParticleBuildConfig
    # A source path the recipes use -> the file to read instead.
    files: dict[str, str]
    sprites: dict[str, str | list[str] | ParticleSprite]
    params: dict[str, object]
    effects: dict[str, ParticleEffectConfig]
    rigs: dict[str, RigNode]
