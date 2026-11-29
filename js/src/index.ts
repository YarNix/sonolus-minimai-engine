import { createHash } from 'node:crypto'
import { gzipSync } from 'node:zlib'

import type { DatabaseEngineItem } from '@sonolus/core'

import type { LevelData } from './level.js'

export * from './archetypes.js'
export { ARCHETYPES } from './archetypes.generated.js'
export * from './level.js'
export * from './notes.js'
export * from './notesHash.js'
export * from './scoring.generated.js'
export * from './simai.js'

export const version = '0.0.0'

export const databaseEngineItem = {
    name: 'minimai',
    version: 13,
    title: { en: 'Minimai' },
    subtitle: { en: 'A simai Engine' },
    author: 'MD#365748',
    description: {
        en: `Version: ${version}`,
    },
} as const satisfies Partial<DatabaseEngineItem>

export const levelBody = (level: LevelData): Buffer => gzipSync(JSON.stringify(level))
export const levelHash = (level: LevelData): string => createHash('sha1').update(JSON.stringify(level)).digest('hex')
