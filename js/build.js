// Copies the engine files from `sonolus-py build` into dist/; --clean empties dist/ instead.
import { copyFileSync, existsSync, rmSync } from 'node:fs'

const engine = '../build/dist/engine'
const files = ['EngineConfiguration', 'EnginePlayData', 'EngineWatchData', 'EnginePreviewData', 'EngineTutorialData', 'EngineRom']

const missing = files.filter((file) => !existsSync(`${engine}/${file}`))
if (missing.length) throw new Error(`${engine} has no ${missing.join(', ')}: run \`uv run sonolus-py build minimai.project\` first`)

if (process.argv.includes('--clean')) {
    rmSync('./dist', { recursive: true, force: true })
} else {
    for (const file of files) copyFileSync(`${engine}/${file}`, `./dist/${file}`)
    copyFileSync('./res/thumbnail.png', './dist/thumbnail.png')
}
