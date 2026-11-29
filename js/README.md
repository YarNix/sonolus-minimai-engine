# Minimai Sonolus Engine

A maimai-style engine for [Sonolus](https://sonolus.com), with charts written in simai.

## Installation

```
npm install sonolus-minimai-engine
```

## Documentation

### `version`

Package version.

### `databaseEngineItem`

Partial database engine item compatible with [sonolus-express](https://github.com/Sonolus/sonolus-express).

### `buildLevelData(maidata, chart, bpm?)`

Converts a simai chart to Level Data.

- `maidata`: maidata.txt content.
- `chart`: chart number (`&inote_<chart>`).
- `bpm`: BPM when the chart sets none.

### `levelBody(levelData)`

Gzipped Level Data.

### `levelHash(levelData)`

SHA-1 of Level Data.

### `notesHash(levelData)`

SHA-1 of the notes alone, ignoring cosmetic fields.

### `countNotes(entities)`

Note counts: `tap`, `hold`, `slide`, `touch`, `break`.

### `scoreTotals(counts)`

Maximum base, bonus and DX scores.

### `SCORE_RULES_VERSION`

Hash of the scoring rules.

### Assets

The following assets are exposed as package entry points:

- `EngineConfiguration`
- `EnginePlayData`
- `EngineWatchData`
- `EnginePreviewData`
- `EngineTutorialData`
- `EngineRom`
- `EngineThumbnail`

In Node.js, you can obtain path to assets `import.meta.resolve('sonolus-minimai-engine/EngineConfiguration')`.
