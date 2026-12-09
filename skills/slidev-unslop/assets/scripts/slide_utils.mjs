const ENTITY_MAP = {
  nbsp: ' ',
  amp: '&',
  lt: '<',
  gt: '>',
  quot: '"',
  '#39': "'",
}

export function decodeEntities(text) {
  return text.replace(/&(nbsp|amp|lt|gt|quot|#39);/g, (_, key) => ENTITY_MAP[key])
}

export function stripHtmlToPlainText(raw) {
  let out = raw.replace(/<!--[\s\S]*?-->/g, '')
  out = out.replace(/<br\s*\/?>/gi, '\n')
  out = out.replace(/<\/(?:p|div|li|tr|h[1-6]|pre|blockquote|thead|tbody)>/gi, '\n')
  out = out.replace(/<\/(?:td|th)>/gi, ' | ')
  out = out.replace(/<[^>]+>/g, ' ')
  out = decodeEntities(out)
  return out
    .split('\n')
    .map(line =>
      line
        .replace(/[ \t]+/g, ' ')
        .replace(/\s+\|\s+/g, ' | ')
        .replace(/\|\s*$/, '')
        .trim()
    )
    .filter(Boolean)
    .join('\n')
}

export function extractSpeakerNote(rawBody) {
  const matches = [...rawBody.matchAll(/<!--([\s\S]*?)-->/g)]
  if (matches.length === 0) return ''
  return matches.map(m => m[1].trim()).join('\n\n')
}

export function extractSlideTitle(visibleRaw, visibleText, index) {
  const hMatch = visibleRaw.match(/^#\s+(.+)$/m)
  if (hMatch) {
    return decodeEntities(hMatch[1].replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim())
  }
  const firstLine = visibleText.split('\n').find(Boolean)
  return firstLine || `Slide ${index}`
}

export function parseDurationSeconds(value) {
  if (value == null) return null
  const raw = String(value).trim()
  if (!raw) return null

  const hhmmss = raw.match(/^(\d+):(\d{2}):(\d{2})$/)
  if (hhmmss) {
    return Number(hhmmss[1]) * 3600 + Number(hhmmss[2]) * 60 + Number(hhmmss[3])
  }

  const mmss = raw.match(/^(\d+):(\d{2})$/)
  if (mmss) {
    return Number(mmss[1]) * 60 + Number(mmss[2])
  }

  const unitMatch = raw.match(/^(\d+(?:\.\d+)?)\s*(min|m|sec|s)?$/i)
  if (unitMatch) {
    const num = Number(unitMatch[1])
    const unit = (unitMatch[2] || 'm').toLowerCase()
    return unit === 's' || unit === 'sec' ? Math.round(num) : Math.round(num * 60)
  }

  return null
}

export function extractHeadmatterDurationSeconds(frontmatter) {
  if (!frontmatter) return null
  const match = frontmatter.match(/^duration\s*:\s*['"]?([^'"\n#]+?)['"]?\s*(?:#.*)?$/m)
  return match ? parseDurationSeconds(match[1]) : null
}

function isFrontmatterStart(lines, idx) {
  if (lines[idx].trim() !== '---') return -1
  if (idx + 1 >= lines.length || !/^[a-zA-Z0-9_-]+\s*:/.test(lines[idx + 1])) return -1

  for (let j = idx + 1; j < Math.min(idx + 60, lines.length); j++) {
    const raw = lines[j]
    const trimmed = raw.trim()
    if (trimmed === '---') return j
    if (trimmed === '' || trimmed.startsWith('#') || /^\s+/.test(raw) || /^[a-zA-Z0-9_-]+\s*:/.test(trimmed)) {
      continue
    }
    return -1
  }
  return -1
}

function pushSlide(slides, frontmatter, rawBody, startLine, endLine) {
  const index = slides.length + 1
  const visibleRaw = rawBody.replace(/<!--[\s\S]*?-->/g, '').trim()
  const visibleText = stripHtmlToPlainText(rawBody)
  const speakerNote = extractSpeakerNote(rawBody)
  const title = extractSlideTitle(visibleRaw, visibleText, index)
  slides.push({
    index,
    startLine,
    endLine,
    frontmatter,
    rawBody,
    visibleRaw,
    visibleText,
    speakerNote,
    title,
  })
}

export function parseSlides(markdownText) {
  const lines = markdownText.split(/\r?\n/)
  const slides = []
  let i = 0
  let inCodeFence = false
  let currentStart = 0
  let currentFm = ''
  let hasFirst = false

  while (i < lines.length) {
    const trimmed = lines[i].trim()
    if (trimmed.startsWith('```')) {
      if (!hasFirst) {
        hasFirst = true
        currentStart = i
      }
      inCodeFence = !inCodeFence
      i++
      continue
    }
    if (!inCodeFence && trimmed === '---') {
      const fmEnd = isFrontmatterStart(lines, i)
      if (hasFirst) {
        const bodyLines = lines.slice(currentStart, i)
        pushSlide(slides, currentFm, bodyLines.join('\n'), currentStart + 1, i)
      }
      if (fmEnd !== -1) {
        currentFm = lines.slice(i + 1, fmEnd).join('\n')
        currentStart = fmEnd + 1
        i = fmEnd + 1
      } else {
        currentFm = ''
        currentStart = i + 1
        i = i + 1
      }
      hasFirst = true
      continue
    }
    if (!hasFirst && trimmed !== '') {
      hasFirst = true
      currentStart = i
    }
    i++
  }

  if (hasFirst && currentStart <= lines.length) {
    const bodyLines = lines.slice(currentStart)
    pushSlide(slides, currentFm, bodyLines.join('\n'), currentStart + 1, lines.length)
  }

  return slides
}
