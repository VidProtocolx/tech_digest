import { useEffect, useState } from 'react'

const DATA = './data/'

function prettyDate(iso) {
  return new Date(iso + 'T00:00:00').toLocaleDateString('en-IN', {
    weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
  })
}

function readingMinutes(d) {
  const all = [d.overview, ...d.top_stories.map(s => s.summary + s.why_it_matters),
    ...d.sections.flatMap(s => s.stories.map(x => x.title + x.summary))].join(' ')
  return Math.max(1, Math.round(all.split(/\s+/).length / 220))
}

function Sources({ links }) {
  if (!links?.length) return null
  return (
    <div className="sources">
      {links.map(l => (
        <a key={l.link} href={l.link} target="_blank" rel="noreferrer">{l.source} ↗</a>
      ))}
    </div>
  )
}

export default function App() {
  const [dates, setDates] = useState([])
  const [day, setDay] = useState(null)
  const [digest, setDigest] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    fetch(DATA + 'index.json', { cache: 'no-store' })
      .then(r => r.json())
      .then(j => { setDates(j.dates); setDay(j.dates[0]) })
      .catch(() => setError('No digest yet. It appears after the first morning run.'))
  }, [])

  useEffect(() => {
    if (!day) return
    setDigest(null)
    fetch(`${DATA}${day}.json`, { cache: 'no-store' })
      .then(r => r.json()).then(setDigest)
      .catch(() => setError('Could not load this day.'))
    window.scrollTo(0, 0)
  }, [day])

  if (error) return <main className="page"><p className="empty">{error}</p></main>
  if (!digest) return <main className="page"><p className="empty">Loading…</p></main>

  const sections = digest.sections.filter(s => s.stories.length)
  const idx = dates.indexOf(day)

  return (
    <main className="page">
      <header className="masthead">
        <div className="brand">Morning Byte</div>
        <h1>{prettyDate(digest.date)}</h1>
        <div className="meta">
          <span>{readingMinutes(digest)} min read</span>
          <span>·</span>
          <span>{digest.story_count} stories scanned</span>
          {digest.mode === 'simple' && <span className="pill">headlines only</span>}
        </div>
        {dates.length > 1 && (
          <nav className="daynav">
            <button disabled={idx >= dates.length - 1} onClick={() => setDay(dates[idx + 1])}>← Older</button>
            <select value={day} onChange={e => setDay(e.target.value)}>
              {dates.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
            <button disabled={idx <= 0} onClick={() => setDay(dates[idx - 1])}>Newer →</button>
          </nav>
        )}
      </header>

      {digest.overview && (
        <section className="overview">
          <h2 className="label">Today in 30 seconds</h2>
          <p>{digest.overview}</p>
        </section>
      )}

      {digest.top_stories.length > 0 && (
        <section>
          <h2 className="label">Must know</h2>
          <ol className="top">
            {digest.top_stories.map((s, i) => (
              <li key={i} className="card">
                <h3>{s.title}</h3>
                <p>{s.summary}</p>
                {s.why_it_matters && <p className="why"><strong>Why it matters:</strong> {s.why_it_matters}</p>}
                <Sources links={s.links} />
              </li>
            ))}
          </ol>
        </section>
      )}

      {sections.map(sec => (
        <section key={sec.name}>
          <h2 className="label">{sec.name}</h2>
          <ul className="list">
            {sec.stories.map((s, i) => (
              <li key={i}>
                <h3>{s.title}</h3>
                {s.summary && <p>{s.summary}</p>}
                <Sources links={s.links} />
              </li>
            ))}
          </ul>
        </section>
      ))}

      {digest.jobs?.length > 0 && (
        <section>
          <h2 className="label">Remote tech jobs</h2>
          <ul className="jobs">
            {digest.jobs.map((j, i) => (
              <li key={i}>
                <a href={j.link} target="_blank" rel="noreferrer">
                  <span className="job-title">{j.title}</span>
                  <span className="job-meta">{j.company} · {j.location}</span>
                </a>
              </li>
            ))}
          </ul>
          <p className="credit">Jobs via <a href="https://remoteok.com" target="_blank" rel="noreferrer">Remote OK</a></p>
        </section>
      )}

      <footer>That's everything for today. ☕</footer>
    </main>
  )
}
