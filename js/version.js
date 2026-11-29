import { readFileSync, writeFileSync } from 'node:fs'

const tag = process.argv[2]
if (!tag || !/^v\d+\.\d+\.\d+(-[\w.]+)?$/.test(tag)) throw new Error(`Please provide version tag, e.g. v1.2.3 (got ${tag})`)
const version = tag.slice(1)

const setVersion = (path) => {
    const text = readFileSync(path, 'utf8')
    if (!/(["'])0\.0\.0\1/.test(text)) throw new Error(`${path} has no 0.0.0`)
    writeFileSync(path, text.replace(/(["'])0\.0\.0\1/, `$1${version}$1`))
}

setVersion('./package.json')
setVersion('./src/index.ts')
