import fs from 'node:fs'
import path from 'node:path'
import {
  decodeEntities,
  extractHeadmatterDurationSeconds,
  parseDurationSeconds,
  parseSlides,
} from './slide_utils.mjs'

const ROOT = process.cwd()

function printUsage() {
  console.log(
    'Usage: node scripts/lint_deck.mjs [--slides <path>] [--script <path>] [--config <path>] [--duration <val>] [--ban <term>] [--strict-media] [--require-notes]'
  )
}

function parseArgs(argv) {
  const opts = {
    slidesPath: path.join(ROOT, 'slides.md'),
    scriptPath: path.join(ROOT, 'SPEAKER_SCRIPT.md'),
    configPath: null,
    duration: null,
    bans: [],
    strictMedia: false,
    requireNotes: false,
  }

  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i]
    if (arg === '--slides') {
      const val = argv[++i]
      if (!val) return failArg('--slides requires a path')
      opts.slidesPath = path.resolve(val)
    } else if (arg === '--script') {
      const val = argv[++i]
      if (!val) return failArg('--script requires a path')
      opts.scriptPath = path.resolve(val)
    } else if (arg === '--config') {
      const val = argv[++i]
      if (!val) return failArg('--config requires a path')
      opts.configPath = path.resolve(val)
    } else if (arg === '--duration') {
      const val = argv[++i]
      if (!val) return failArg('--duration requires a value')
      opts.duration = val
    } else if (arg === '--ban') {
      const val = argv[++i]
      if (!val) return failArg('--ban requires a term')
      opts.bans.push(val)
    } else if (arg === '--strict-media') {
      opts.strictMedia = true
    } else if (arg === '--require-notes') {
      opts.requireNotes = true
    } else if (arg === '--help' || arg === '-h') {
      printUsage()
      process.exit(0)
    } else {
      return failArg(`Unknown argument: ${arg}`)
    }
  }
  return opts
}

function failArg(msg) {
  console.error(`Error: ${msg}`)
  process.exit(2)
}

function loadConfig(explicitPath) {
  const target = explicitPath || path.join(ROOT, 'deck-lint.config.json')
  if (!fs.existsSync(target)) {
    if (explicitPath) failArg(`Config file not found: ${explicitPath}`)
    return {}
  }
  try {
    return JSON.parse(fs.readFileSync(target, 'utf8'))
  } catch (err) {
    failArg(`Invalid JSON config (${target}): ${err.message}`)
  }
}

function escapeRegex(str) {
  return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

function compileStaleTerm(entry) {
  if (typeof entry === 'string') {
    const escaped = escapeRegex(entry)
    let pattern = escaped
    if (/^[A-Za-z0-9_-]+$/.test(entry)) {
      pattern = `\\b${escaped}\\b`
    } else {
      if (/^\d/.test(entry)) pattern = `(?<![\\d.])${pattern}`
      else if (/^[A-Za-z_]/.test(entry)) pattern = `\\b${pattern}`
      if (/[A-Za-z0-9_]$/.test(entry)) pattern = `${pattern}\\b`
    }
    return { term: entry, re: new RegExp(pattern, 'gi') }
  }
  if (entry && typeof entry === 'object' && entry.pattern) {
    return {
      term: entry.term || entry.pattern,
      re: new RegExp(entry.pattern, entry.flags || 'g'),
    }
  }
  failArg(`Invalid staleTerms entry: ${JSON.stringify(entry)}`)
}

function parseNumberToken(token) {
  const cleaned = token.replace(/,/g, '').trim()
  if (!/^-?\d+(?:\.\d+)?$/.test(cleaned)) return null
  return Number(cleaned)
}

function stripCellMarkup(cell) {
  return decodeEntities(cell.replace(/<[^>]+>/g, '').replace(/[*_`]/g, '').trim())
}

function splitMarkdownRow(line) {
  const parts = line.trim().split('|')
  if (parts.length > 0 && parts[0].trim() === '') parts.shift()
  if (parts.length > 0 && parts[parts.length - 1].trim() === '') parts.pop()
  return parts.map(c => c.trim())
}

function isSeparatorRow(cells) {
  return cells.length > 0 && cells.every(c => /^:?-{2,}:?$/.test(c))
}

function toSec(mmss) {
  const [mm, ss] = mmss.split(':').map(Number)
  return mm * 60 + ss
}

function normalizeSpokenText(text) {
  return text
    .split(/\r?\n/)
    .map(l => l.replace(/^>\s?/, '').trim())
    .filter(l => l && !/^\*\(.*\)\*$/.test(l))
    .join(' ')
    .replace(/`/g, '')
    .replace(/\s+/g, ' ')
    .trim()
}

const opts = parseArgs(process.argv.slice(2))
const config = loadConfig(opts.configPath)

const strictMedia = opts.strictMedia || Boolean(config.strictMedia)
const requireNotes = opts.requireNotes || Boolean(config.requireNotes)
const staleRules = [...(config.staleTerms || []), ...opts.bans].map(compileStaleTerm)

const errors = []
const infos = []
const addError = (check, msg) => errors.push(`[ERROR][${check}] ${msg}`)

const slidesRaw = fs.readFileSync(opts.slidesPath, 'utf8')
const slides = parseSlides(slidesRaw)
const slidesDir = path.dirname(opts.slidesPath)
const publicDir = path.join(slidesDir, 'public')

function scanStale(label, content) {
  for (const { term, re } of staleRules) {
    re.lastIndex = 0
    if (re.test(content)) {
      addError('stale-term', `${label} contains banned stale term "${term}"`)
    }
  }
}

// 1. Hardcoded numeric slide cross-references
const koSlideRefRe =
  /(?:^|[^\d])[0-9]+(?:[·,~-][0-9]+)*\s*번(?:의\s*(?:문제|병목|첫|두|세)|과\s*[0-9]+번|에서|에\s*나온|\s*(?:첫|두|세)\s*번째|\s*슬라이드)|슬라이드\s*[0-9]+/g
const enSlideRefRe = /\bSlides?\s+\d+(?:\s*[-–,]\s*\d+)?\b/gi

for (const s of slides) {
  for (const m of s.visibleText.matchAll(koSlideRefRe)) {
    addError('slide-ref', `Slide ${s.index} visible text has hardcoded slide ref: "${m[0].trim()}"`)
  }
  for (const m of s.speakerNote.matchAll(koSlideRefRe)) {
    addError('slide-ref', `Slide ${s.index} speaker note has hardcoded slide ref: "${m[0].trim()}"`)
  }
  for (const m of s.visibleText.matchAll(enSlideRefRe)) {
    addError('slide-ref', `Slide ${s.index} visible text has hardcoded English slide ref: "${m[0].trim()}"`)
  }
  for (const m of s.speakerNote.matchAll(enSlideRefRe)) {
    addError('slide-ref', `Slide ${s.index} speaker note has hardcoded English slide ref: "${m[0].trim()}"`)
  }
}

// 2. Stale legacy terms across deck and configured extraDocs
if (staleRules.length > 0) {
  scanStale(path.basename(opts.slidesPath), slidesRaw)
  for (const relDoc of config.extraDocs || []) {
    const docPath = path.resolve(slidesDir, relDoc)
    if (fs.existsSync(docPath)) {
      scanStale(relDoc, fs.readFileSync(docPath, 'utf8'))
    }
  }
}

// 3. Table arithmetic check (Markdown Total/합계 tables + whitespace-aligned <pre> tables)
let tablesChecked = 0

function checkMarkdownTables(slide) {
  const cleanRaw = slide.visibleRaw
    .replace(/```[\s\S]*?```/g, '')
    .replace(/<pre[^>]*>[\s\S]*?<\/pre>/gi, '')
  const lines = cleanRaw.split(/\r?\n/)

  let i = 0
  while (i < lines.length) {
    if (!lines[i].trim().startsWith('|')) {
      i++
      continue
    }
    const block = []
    while (i < lines.length && lines[i].trim().startsWith('|')) {
      block.push(splitMarkdownRow(lines[i]))
      i++
    }
    const rows = block.filter(cells => cells.length >= 2 && !isSeparatorRow(cells))
    if (rows.length < 3) continue

    const totalIdx = rows.findIndex((r, idx) => idx > 0 && /^(?:total|합계)$/i.test(stripCellMarkup(r[0])))
    if (totalIdx === -1) continue

    const dataRows = rows.slice(1, totalIdx)
    const totalRow = rows[totalIdx]
    if (dataRows.length === 0) continue

    tablesChecked++
    const colCount = totalRow.length
    for (let c = 1; c < colCount; c++) {
      const totalNum = parseNumberToken(stripCellMarkup(totalRow[c] ?? ''))
      if (totalNum === null) continue

      const nums = dataRows.map(r => parseNumberToken(stripCellMarkup(r[c] ?? '')))
      if (nums.some(n => n === null)) continue

      const sum = nums.reduce((acc, n) => acc + n, 0)
      if (Math.abs(sum - totalNum) > 1e-6) {
        const header = stripCellMarkup(rows[0][c] ?? `col ${c + 1}`)
        addError(
          'table-math',
          `Slide ${slide.index} table column "${header}" sums to ${sum} != Total ${totalNum}`
        )
      }
    }
  }
}

function checkPreTables(slide) {
  for (const preMatch of slide.visibleRaw.matchAll(/<pre[^>]*>([\s\S]*?)<\/pre>/gi)) {
    const plain = decodeEntities(preMatch[1].replace(/<[^>]+>/g, ''))
    const lines = plain.split('\n')

    for (let tIdx = 0; tIdx < lines.length; tIdx++) {
      const totalMatch = lines[tIdx].match(/^\s*(Total|합계)\s{2,}(.+)$/i)
      if (!totalMatch) continue

      const totalTokens = totalMatch[2].trim().split(/\s+/).map(parseNumberToken)
      if (totalTokens.length < 2 || totalTokens.some(n => n === null)) continue

      const dataRows = []
      let headerLabels = null
      for (let rIdx = tIdx - 1; rIdx >= 0; rIdx--) {
        const line = lines[rIdx]
        if (/^\s*\$/.test(line)) break
        const rowMatch = line.match(/^\s*(.+?)\s{2,}(.+)$/)
        if (!rowMatch) continue
        const label = rowMatch[1].trim()
        if (/^(?:total|합계)$/i.test(label) || /^[-─═=_|+]+$/.test(label)) continue

        const parts = rowMatch[2].trim().split(/\s+/)
        if (parts.length !== totalTokens.length) continue
        const nums = parts.map(parseNumberToken)
        if (nums.every(n => n !== null)) {
          dataRows.unshift({ label, nums })
        } else if (!headerLabels) {
          headerLabels = parts.map(p => p.toLowerCase())
        }
      }

      if (dataRows.length === 0) continue
      tablesChecked++

      const colCount = totalTokens.length
      const sums = new Array(colCount).fill(0)
      for (const r of dataRows) {
        for (let c = 0; c < colCount; c++) {
          sums[c] += r.nums[c]
        }
      }

      for (let c = 0; c < colCount; c++) {
        if (Math.abs(sums[c] - totalTokens[c]) > 1e-6) {
          const colLabel = headerLabels?.[c] || `col ${c + 1}`
          addError(
            'table-math',
            `Slide ${slide.index} <pre> table "${colLabel}" sums to ${sums[c]} != Total ${totalTokens[c]}`
          )
        }
      }

      if (headerLabels) {
        const linesCol = headerLabels.indexOf('lines')
        const codeCol = headerLabels.indexOf('code')
        const commentsCol = headerLabels.indexOf('comments')
        if (linesCol !== -1 && codeCol !== -1 && commentsCol !== -1) {
          for (const r of dataRows) {
            if (r.nums[codeCol] + r.nums[commentsCol] > r.nums[linesCol]) {
              addError(
                'table-math',
                `Slide ${slide.index} row "${r.label}" has Code(${r.nums[codeCol]}) + Comments(${r.nums[commentsCol]}) > Lines(${r.nums[linesCol]})`
              )
            }
          }
        }
      }
    }
  }
}

for (const s of slides) {
  checkMarkdownTables(s)
  checkPreTables(s)
}
if (tablesChecked === 0) {
  infos.push('[INFO][table-math] No Total/합계 tables found; skipping arithmetic check')
}

// 4. Asset & media existence + stale scan on referenced SVGs
const visibleNoComments = slidesRaw.replace(/<!--[\s\S]*?-->/g, '')
const mediaSlotRe = /<MediaSlot\b(?:[^>"']|"[^"]*"|'[^']*')*(?:\/>|>[\s\S]*?<\/MediaSlot>)/g
const optionalMediaRefs = new Set()
for (const slotMatch of visibleNoComments.matchAll(mediaSlotRe)) {
  for (const m of slotMatch[0].matchAll(/src=["'](\/(?:assets|media)\/[^"']+)["']/g)) {
    optionalMediaRefs.add(m[1])
  }
}

const withoutMediaSlots = visibleNoComments.replace(mediaSlotRe, '')
const requiredAssetRefs = new Set()
for (const m of withoutMediaSlots.matchAll(/src=["'](\/(?:assets|media)\/[^"']+)["']/g)) {
  requiredAssetRefs.add(m[1])
}
for (const m of withoutMediaSlots.matchAll(/!\[[^\]]*\]\((\/(?:assets|media)\/[^)\s]+)\)/g)) {
  requiredAssetRefs.add(m[1])
}

for (const ref of [...requiredAssetRefs].sort()) {
  const fullPath = path.join(publicDir, ref.replace(/^\/+/, ''))
  if (!fs.existsSync(fullPath)) {
    addError('asset-exists', `Missing referenced file: public${ref}`)
    continue
  }
  if (fs.statSync(fullPath).size === 0) {
    addError('asset-exists', `Empty referenced file: public${ref}`)
    continue
  }
  if (ref.endsWith('.svg') && staleRules.length > 0) {
    scanStale(`public${ref}`, fs.readFileSync(fullPath, 'utf8'))
  }
}

for (const ref of [...optionalMediaRefs].sort()) {
  if (requiredAssetRefs.has(ref)) continue
  const fullPath = path.join(publicDir, ref.replace(/^\/+/, ''))
  if (!fs.existsSync(fullPath)) {
    if (strictMedia) {
      addError('asset-exists', `Missing MediaSlot file (--strict-media): public${ref}`)
    } else {
      infos.push(`[INFO][asset-exists] Pending optional MediaSlot asset: public${ref}`)
    }
    continue
  }
  if (fs.statSync(fullPath).size === 0) {
    addError('asset-exists', `Empty MediaSlot file: public${ref}`)
    continue
  }
  if (ref.endsWith('.svg') && staleRules.length > 0) {
    scanStale(`public${ref}`, fs.readFileSync(fullPath, 'utf8'))
  }
}

// 5. Speaker-note timeline contiguity
let expectedDurationSec = null
if (opts.duration != null) {
  expectedDurationSec = parseDurationSeconds(opts.duration)
  if (expectedDurationSec === null) failArg(`Invalid --duration value: ${opts.duration}`)
} else if (config.duration != null) {
  expectedDurationSec = parseDurationSeconds(config.duration)
  if (expectedDurationSec === null) failArg(`Invalid config.duration value: ${config.duration}`)
} else {
  expectedDurationSec = extractHeadmatterDurationSeconds(slides[0]?.frontmatter || '')
}

const hasAnyNotes = slides.some(s => s.speakerNote.length > 0)
const noteTimings = []
if (!requireNotes && !hasAnyNotes) {
  infos.push('[INFO][timeline] No speaker notes present; skipping timeline check')
} else {
  for (const s of slides) {
    const m = s.speakerNote.match(/^\[(\d{2}:\d{2})\s*[-–]\s*(\d{2}:\d{2})\]/)
    if (!m) {
      addError('timeline', `Slide ${s.index} speaker note missing [MM:SS - MM:SS] header`)
      noteTimings.push(null)
      continue
    }
    const start = toSec(m[1])
    const end = toSec(m[2])
    if (end <= start) {
      addError('timeline', `Slide ${s.index} end time ${m[2]} <= start time ${m[1]}`)
    }
    noteTimings.push({ startStr: m[1], endStr: m[2], start, end })
  }

  if (noteTimings.length > 0 && noteTimings.every(Boolean)) {
    if (noteTimings[0].start !== 0) {
      addError('timeline', `Slide 1 starts at ${noteTimings[0].startStr} instead of 00:00`)
    }
    for (let i = 1; i < noteTimings.length; i++) {
      if (noteTimings[i].start !== noteTimings[i - 1].end) {
        addError(
          'timeline',
          `Slide ${i + 1} starts at ${noteTimings[i].startStr}, expected ${noteTimings[i - 1].endStr} (Slide ${i} end)`
        )
      }
    }
    const last = noteTimings[noteTimings.length - 1]
    if (expectedDurationSec !== null && last.end !== expectedDurationSec) {
      const mm = String(Math.floor(expectedDurationSec / 60)).padStart(2, '0')
      const ss = String(expectedDurationSec % 60).padStart(2, '0')
      addError('timeline', `Final Slide ${noteTimings.length} ends at ${last.endStr} instead of ${mm}:${ss}`)
    }
  }
}

// 6. SPEAKER_SCRIPT.md sync check (when present)
if (!fs.existsSync(opts.scriptPath)) {
  infos.push(`[INFO][speaker-script] ${path.basename(opts.scriptPath)} not present; skipping sync check`)
} else {
  const scriptRaw = fs.readFileSync(opts.scriptPath, 'utf8')
  if (staleRules.length > 0) {
    scanStale(path.basename(opts.scriptPath), scriptRaw)
  }

  const sectionRe = /^###\s+(\d+)\.\s+.*?\(`(\d{2}:\d{2})\s*[-–]\s*(\d{2}:\d{2})`\)\s*$/gm
  const matches = [...scriptRaw.matchAll(sectionRe)]
  if (matches.length !== slides.length) {
    addError(
      'speaker-script',
      `${path.basename(opts.scriptPath)} has ${matches.length} slide sections, expected ${slides.length}`
    )
  } else {
    for (let idx = 0; idx < matches.length; idx++) {
      const m = matches[idx]
      const num = Number(m[1])
      const slideIdx = idx + 1
      if (num !== slideIdx) {
        addError('speaker-script', `Expected section ### ${slideIdx}, found ### ${num}`)
      }
      const timing = noteTimings[idx]
      if (timing && (m[2] !== timing.startStr || m[3] !== timing.endStr)) {
        addError(
          'speaker-script',
          `Slide ${slideIdx} timestamp drift: slides.md=[${timing.startStr}-${timing.endStr}] vs ${path.basename(opts.scriptPath)}=[${m[2]}-${m[3]}]`
        )
      }
      const bodyStart = m.index + m[0].length
      const nextHeaderIdx = idx + 1 < matches.length ? matches[idx + 1].index : scriptRaw.indexOf('\n---', bodyStart)
      const bodySlice = scriptRaw.slice(bodyStart, nextHeaderIdx === -1 ? scriptRaw.length : nextHeaderIdx)

      const noteBody = slides[idx].speakerNote.replace(/^\[[^\]]+\][^\n]*\n?/, '')
      const normNote = normalizeSpokenText(noteBody)
      const normScript = normalizeSpokenText(bodySlice)
      if (normNote !== normScript) {
        addError(
          'speaker-script',
          `Slide ${slideIdx} spoken text drift between ${path.basename(opts.slidesPath)} note and ${path.basename(opts.scriptPath)}`
        )
      }
    }
  }
}

for (const info of infos) {
  console.log(info)
}
if (errors.length > 0) {
  for (const err of errors) {
    console.error(err)
  }
  console.error(`\n[lint_deck] FAILED with ${errors.length} error(s) across ${slides.length} slides.`)
  process.exit(1)
}

console.log(
  `[lint_deck] PASS (${slides.length} slides, ${requiredAssetRefs.size} required assets, ${tablesChecked} total-table(s) verified, 0 errors).`
)
