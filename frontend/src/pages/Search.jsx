import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { classes, reviewsLabel } from '../api/index.js';
import { Button, ScoreRuler, Tag } from '../components/rmc/index.jsx';
import FavoriteButton, { useFavoriteIds } from '../components/FavoriteButton.jsx';
import { Empty, ErrorState, Loading } from '../components/States.jsx';
import { upcomingTerm } from '../lib/format.js';
import { useApi, useTitle } from '../lib/useApi.js';

// Sorting happens here, on the results the backend sends back.
const SORTS = [
  ['score', 'Score', (a, b) => (b.score ?? -1) - (a.score ?? -1) || a.code.localeCompare(b.code)],
  ['code', 'Course code', (a, b) => a.code.localeCompare(b.code, 'en', { numeric: true })],
];

/** GET /classes?code&university — the backend matches any part of the course code. */
export default function Search() {
  useTitle('Find a class');
  const [params, setParams] = useSearchParams();
  const q = params.get('q') || '';
  const university = params.get('university') || '';
  const sort = params.get('sort') || 'score';

  const [form, setForm] = useState({ q, university });
  useEffect(() => { setForm({ q, university }); }, [q, university]);

  const res = useApi(() => (q ? classes.search({ code: q, university: university || undefined }) : null), [q, university]);
  const favIds = useFavoriteIds();
  const list = useMemo(() => [...(res.data || [])].sort(SORTS.find(([k]) => k === sort)?.[2] || SORTS[0][2]), [res.data, sort]);

  const update = (changes) => {
    const next = { q, university, sort, ...changes };
    Object.keys(next).forEach((k) => { if (!next[k] || (k === 'sort' && next[k] === 'score')) delete next[k]; });
    setParams(next);
  };
  const submit = (e) => { e.preventDefault(); update({ q: form.q.trim(), university: form.university.trim() }); };

  return (
    <main id="main" className="page rmc-fade">
      <div className="rmc-label eyebrow">Search · {upcomingTerm()}</div>
      <h1 className="h-xl">Find a class</h1>

      <form role="search" onSubmit={submit} className="panel rmc-guides search-panel">
        <div className="search-main">
          <label className="field search-q"><span className="rmc-label">Course code or name</span>
            <input value={form.q} autoFocus={!q} autoComplete="off" onChange={(e) => setForm({ ...form, q: e.target.value })}
              placeholder="Try IT326, Calculus, Software…" /></label>
          <Button size="lg" type="submit">Search</Button>
        </div>
        <div style={{ marginTop: 14 }}>
          <label className="field"><span className="rmc-label">University (optional)</span>
            <input value={form.university} onChange={(e) => setForm({ ...form, university: e.target.value })} placeholder="Any university — type the full name to narrow it down" /></label>
        </div>
      </form>

      {!q ? (
        <div className="search-start">
          <p className="hint" style={{ fontSize: 16, margin: 0 }}>Type all or part of a course code or name, like <b>IT326</b>, <b>ENG</b> or <b>Calculus</b>. Add a university to narrow it down.</p>
          <Link to="/classes/new" style={{ font: '700 12px var(--font-mono)', letterSpacing: '0.1em', textTransform: 'uppercase' }}>Can't find it? Add a class →</Link>
        </div>
      ) : (
        <section aria-labelledby="results-title" aria-live="polite" style={{ marginTop: 32 }}>
          <div className="between" style={{ alignItems: 'end', marginBottom: 16 }}>
            <h2 id="results-title" className="h-section" style={{ fontSize: 36 }}>
              {res.data ? `${list.length} ${list.length === 1 ? 'class' : 'classes'} for “${q}”${university ? ` at ${university}` : ''}` : 'Searching…'}
            </h2>
            <div className="row-wrap">
              <span className="rmc-label" style={{ marginRight: 4 }}>Sort</span>
              {SORTS.map(([k, l]) => <Tag key={k} selected={sort === k} onToggle={() => update({ sort: k })}>{l}</Tag>)}
            </div>
          </div>

          {res.error ? <ErrorState error={res.error} onRetry={res.reload} /> : !res.data ? <Loading rows={4} /> : list.length === 0 ? (
            <Empty title="No classes match" action={<Button variant="outline" size="sm" to="/classes/new">Add a class</Button>}>Check the code{university ? ' and the university name' : ''}, or add the class so others can score it.</Empty>
          ) : (
            <div className="stack" style={{ opacity: res.loading ? 0.6 : 1 }}>
              {list.map((c) => (
                <div key={c.id} className="rowcard">
                  <div style={{ minWidth: 0 }}>
                    <div className="rmc-label">{c.university} · {reviewsLabel(c.reviewCount)}</div>
                    <Link to={`/classes/${c.id}`} className="rowcard-code">{c.code}</Link>
                    <div className="rowcard-title">{c.name}</div>
                  </div>
                  <ScoreRuler score={c.score} size="sm" />
                  <FavoriteButton classId={c.id} code={c.code} initial={favIds.has(c.id)} />
                </div>
              ))}
              <Link to="/classes/new" style={{ font: '700 12px var(--font-mono)', letterSpacing: '0.1em', textTransform: 'uppercase' }}>Can't find it? Add a class →</Link>
            </div>
          )}
        </section>
      )}
    </main>
  );
}
