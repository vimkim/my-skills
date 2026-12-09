import fs from 'node:fs'
import path from 'node:path'
import { parseSlides } from './slide_utils.mjs'

function printUsage() {
  console.log('Usage: node scripts/export_text.mjs [--with-notes] [--out <path>] [--slides <path>]')
}

function parseArgs(argv) {
  let withNotes = false
  let outPath = null
  let slidesPath = path.join(process.cwd(), 'slides.md')

  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i]
    if (arg === '--with-notes') {
      withNotes = true
    } else if (arg === '--out') {
      const val = argv[++i]
      if (!val) {
        console.error('Error: --out requires a file path')
        process.exit(2)
      }
      outPath = val
    } else if (arg === '--slides') {
      const val = argv[++i]
      if (!val) {
        console.error('Error: --slides requires a file path')
        process.exit(2)
      }
      slidesPath = path.resolve(val)
    } else if (arg === '--help' || arg === '-h') {
      printUsage()
      process.exit(0)
    } else {
      console.error(`Unknown argument: ${arg}`)
      process.exit(2)
    }
  }

  return { withNotes, outPath, slidesPath }
}

const { withNotes, outPath, slidesPath } = parseArgs(process.argv.slice(2))
const raw = fs.readFileSync(slidesPath, 'utf8')
const slides = parseSlides(raw)

const noCommentsLen = raw.replace(/<!--[\s\S]*?-->/g, '').length
let visibleChars = 0

const chunks = [`# Plain-Text Slide Export (${slides.length} slides)\n`]
for (const s of slides) {
  visibleChars += s.visibleText.length
  chunks.push(`## Slide ${s.index}: ${s.title}`)
  if (s.visibleText) {
    chunks.push(s.visibleText)
  }
  if (withNotes && s.speakerNote) {
    const quoted = s.speakerNote
      .split('\n')
      .map(line => (line ? `> ${line}` : '>'))
      .join('\n')
    chunks.push(`\n**Speaker Note:**\n${quoted}`)
  }
  chunks.push('')
}

const output = chunks.join('\n')
if (outPath) {
  fs.writeFileSync(path.resolve(outPath), output, 'utf8')
} else {
  process.stdout.write(output)
}

const noisePct = noCommentsLen > 0 ? (((noCommentsLen - visibleChars) / noCommentsLen) * 100).toFixed(1) : '0.0'
console.error(
  `[export_text] slides=${slides.length}, raw_no_notes=${noCommentsLen} chars, visible_plain=${visibleChars} chars, markup_overhead=${noisePct}%`
)
