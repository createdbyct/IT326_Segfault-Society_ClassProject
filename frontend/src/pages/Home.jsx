import { Link, useSearchParams } from 'react-router-dom';
import { me, rankings } from '../api/index.js';
import { HERO_DEFAULT, HEROES } from '../components/heroes/index.js';
import { useAuth } from '../auth/AuthContext.jsx';
import { fmt1, pad2 } from '../lib/format.js';
import { useApi, useTitle } from '../lib/useApi.js';

export default function Home() {
  useTitle(null);
  const { user } = useAuth();
  const top = useApi(() => rankings.top(), []);
  const bottom = useApi(() => rankings.bottom(), []);
  // Pick the hero in components/heroes/index.js (HERO_DEFAULT), or preview another with ?hero=<name>
  const [params] = useSearchParams();
  const Hero = HEROES[params.get('hero')] || HEROES[HERO_DEFAULT];

  return (
    <main id="main" className="home">
      <Hero />

      {/* Below the hero: full-width bands on grid paper, alternating deep green and plain green, ending in yellow. */}
      {user ? (
        <section className="band band-yellow" aria-label="Your favorites">
          <div className="band-inner"><YourFavorites name={user.username} /></div>
        </section>
      ) : null}

      <section className="band band-deep" aria-labelledby="ranks-title">
        <div className="band-inner">
          <div className="band-head">
            <h2 id="ranks-title" className="h-section">The rankings</h2>
            <span className="rmc-label">Classes with at least one review</span>
          </div>
          <div className="home-ranks">
            <RankTeaser title="Top rated" to="/top" rows={top.data} error={top.error} tone="top" note="Highest scored" />
            <RankTeaser title="Lowest rated" to="/bottom" rows={bottom.data} error={bottom.error} tone="bottom" note="Lowest scored" />
          </div>
        </div>
      </section>

      <section className="band band-ruler">
        <div className="band-inner home-cta">
          <div>
            <div className="rmc-label" style={{ color: 'var(--on-ruler)' }}>Pay it forward</div>
            <h2>Took a class last term?</h2>
            <p>Score it in about two minutes. Anonymous. The next student will thank you.</p>
          </div>
          <div className="row-wrap" style={{ gap: 12 }}>
            <Link to="/review" className="home-cta-btn">Rate a class</Link>
            {!user ? <Link to="/signup" className="home-cta-link">or create an account →</Link> : null}
          </div>
        </div>
      </section>
    </main>
  );
}

/* ---------------- Top / bottom teaser ---------------- */

function RankTeaser({ title, to, rows, error, tone, note }) {
  const shown = rows ? rows.slice(0, 3) : null;
  return (
    <div className="panel">
      <div className="between" style={{ alignItems: 'baseline', marginBottom: 6 }}>
        <h2 className="h-panel">{title}</h2>
        <Link to={to} style={{ font: '700 12px var(--font-mono)', letterSpacing: '0.08em' }}>SEE ALL 10 →</Link>
      </div>
      <div className="rmc-label" style={{ marginBottom: 8 }}>{note}</div>
      {error ? <p className="hint">{error.message}</p> : !shown ? [0, 1, 2].map((i) => <div key={i} className="skeleton" style={{ minHeight: 56, marginTop: 8 }} />) : shown.length === 0 ? (
        <p className="hint">No classes have been reviewed yet. <Link to="/review">Be the first →</Link></p>
      ) : shown.map((r, i) => (
        <Link key={r.id} to={`/classes/${r.id}`} className="teaser-row">
          <span className="teaser-rank" style={{ color: tone === 'top' ? 'var(--ruler)' : 'var(--text-2)' }}>{pad2(i + 1)}</span>
          <span className="teaser-name"><b>{r.code}</b><span>{[r.name, r.university].filter(Boolean).join(' · ')}</span></span>
          <span className="score-chip">{fmt1(r.rating)}</span>
        </Link>
      ))}
    </div>
  );
}

/* ---------------- Signed in: your favorites ---------------- */

function YourFavorites({ name }) {
  const favs = useApi(() => me.favorites(), []);
  const list = favs.data || [];
  return (
    <section className="panel rmc-guides home-favs" aria-labelledby="your-favs">
      <div className="between" style={{ alignItems: 'baseline', marginBottom: 14 }}>
        <div>
          <div className="rmc-label eyebrow">Welcome back, {name}</div>
          <h2 id="your-favs" className="h-panel" style={{ marginTop: 6 }}>Your favorites</h2>
        </div>
        <Link to="/favorites" style={{ font: '700 12px var(--font-mono)', letterSpacing: '0.08em' }}>{list.length ? `SEE ALL ${list.length} →` : 'FAVORITES →'}</Link>
      </div>
      {!favs.data ? <div className="skeleton" style={{ minHeight: 84 }} /> : list.length === 0 ? (
        <p className="hint" style={{ margin: 0, fontSize: 15 }}>Nothing saved yet. Tap the bookmark on any class to keep it here. <Link to="/search">Find a class →</Link></p>
      ) : (
        <div className="home-favs-row">
          {list.slice(0, 4).map((c) => (
            <Link key={c.id} to={`/classes/${c.id}`} className="home-fav">
              <span className="home-fav-code">{c.code}</span>
              <span className="home-fav-title">{c.name || c.university}</span>
              <span className="home-fav-score">{c.score != null ? <><b>{fmt1(c.score)}</b> / 5.0</> : 'Not enough scores yet'}</span>
            </Link>
          ))}
        </div>
      )}
    </section>
  );
}
