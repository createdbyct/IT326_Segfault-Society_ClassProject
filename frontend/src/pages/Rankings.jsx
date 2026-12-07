import { Link } from 'react-router-dom';
import { rankings, reviewsLabel } from '../api/index.js';
import { ScoreRuler } from '../components/rmc/index.jsx';
import { Empty, ErrorState, Loading } from '../components/States.jsx';
import { pad2, upcomingTerm } from '../lib/format.js';
import { useApi, useTitle } from '../lib/useApi.js';

/** Top 10 and Bottom 10 share this page. dir = "top" | "bottom". */
export default function Rankings({ dir }) {
  const top = dir === 'top';
  useTitle(top ? 'Top 10 classes' : 'Bottom 10 classes');
  const rows = useApi(() => (top ? rankings.top() : rankings.bottom()), [dir]);

  return (
    <main id="main" className="page rmc-fade" key={dir}>
      <div className="split-aside" style={{ gridTemplateColumns: 'minmax(0, 1fr) 420px', gap: 48, alignItems: 'end' }}>
        <div>
          <div className="rmc-label eyebrow">Rankings · {upcomingTerm()}</div>
          <h1 className="h-xxl">{top ? 'TOP 10' : 'BOTTOM 10'}</h1>
          <div style={{ marginTop: 14, font: '700 15px var(--font-mono)', letterSpacing: '0.14em', color: 'var(--ruler)' }}>
            {top ? 'THE CLASSES STUDENTS RECOMMEND' : 'PROCEED WITH CAUTION — AND A PLAN'}
          </div>
        </div>
        <div className="panel panel-tight rmc-guides">
          <div className="rmc-label eyebrow" style={{ marginBottom: 8 }}>{top ? "How it's ranked" : 'Read this first'}</div>
          <p style={{ margin: 0, fontSize: 15, lineHeight: '23px' }}>
            {top
              ? 'The ten highest-scored classes. Every class with at least one review counts, and ties go to the class that was added first.'
              : 'A low score is about the class, not a verdict on a person. It means students found it hard to get through. Read the reviews for what helped.'}
          </p>
        </div>
      </div>

      <div style={{ marginTop: 32 }} aria-live="polite">
        {rows.error ? <ErrorState error={rows.error} onRetry={rows.reload} /> : !rows.data ? <Loading rows={5} height={110} /> : rows.data.length === 0 ? (
          <Empty title="No scores yet">No classes have been reviewed yet.</Empty>
        ) : (
          <ol style={{ listStyle: 'none', margin: 0, padding: 0 }} className="stack-sm">
            {rows.data.map((r, i) => (
              <li key={r.id} className="rank">
                <span className="rank-num" style={{ color: top ? 'var(--ruler)' : 'var(--text)' }} aria-label={`Rank ${i + 1}`}>{pad2(i + 1)}</span>
                <div style={{ minWidth: 0 }}>
                  <div className="rmc-label">{r.university} · {reviewsLabel(r.reviewCount)}</div>
                  <Link to={`/classes/${r.id}`} className="rank-code">{r.code} <span>{r.name}</span></Link>
                </div>
                <ScoreRuler score={r.rating} size="sm" />
              </li>
            ))}
          </ol>
        )}
      </div>
      <p className="mono-meta" style={{ margin: '20px 0 0' }}>{top ? 'HIGHEST FIRST · TIES BROKEN BY OLDEST CLASS' : 'LOWEST FIRST · TIES BROKEN BY OLDEST CLASS'}</p>
    </main>
  );
}
