import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { classes, me } from '../api/index.js';
import { Button, CourseCard, Tag } from '../components/rmc/index.jsx';
import { Empty, ErrorState, Loading } from '../components/States.jsx';
import { useToast } from '../lib/toast.jsx';
import { useApi, useDebounced, useTitle } from '../lib/useApi.js';

const SORTS = [
  ['score', 'Highest score', (a, b) => (b.score ?? -1) - (a.score ?? -1)],
  ['code', 'Course code', (a, b) => a.code.localeCompare(b.code, 'en', { numeric: true })],
];

export default function Favorites() {
  useTitle('Favorites');
  const toast = useToast();
  const favs = useApi(() => me.favorites(), []);
  const [sort, setSort] = useState('score');
  const [swapping, setSwapping] = useState(null);   // the favorite being swapped for another class
  const list = useMemo(() => [...(favs.data || [])].sort(SORTS.find(([k]) => k === sort)[2]), [favs.data, sort]);

  const remove = async (c) => {
    try {
      await me.removeFavorite(c.id);
      favs.setData((d) => d.filter((x) => x.id !== c.id));
      toast(`${c.code} removed`);
    } catch (e) { toast(e.message); }
  };

  // Use case 21: swap one favorite for another class. The whole list is sent with the new class in its place.
  const swap = async (oldClass, newClass) => {
    try {
      await me.setFavorites((favs.data || []).map((x) => (x.id === oldClass.id ? newClass.id : x.id)));
      setSwapping(null);
      favs.reload();
      toast(`Swapped ${oldClass.code} for ${newClass.code}`);
    } catch (e) { toast(e.message); }
  };

  return (
    <main id="main" className="page rmc-fade">
      <div>
        <div className="rmc-label eyebrow">Saved classes · {favs.data ? favs.data.length : '…'}</div>
        <h1 className="h-xl">Favorites</h1>
        <p className="lede" style={{ maxWidth: 600 }}>Classes you're eyeing for next semester.</p>
      </div>

      <div className="panel between" style={{ marginTop: 28, padding: '12px 16px' }}>
        <div className="row-wrap">
          <span className="rmc-label" style={{ marginRight: 6 }}>Sort</span>
          {SORTS.map(([k, l]) => <Tag key={k} selected={sort === k} onToggle={() => setSort(k)}>{l}</Tag>)}
        </div>
      </div>

      <div style={{ marginTop: 20 }}>
        {favs.error ? <ErrorState error={favs.error} onRetry={favs.reload} /> : !favs.data ? <Loading rows={2} height={280} /> : list.length === 0 ? (
          <Empty title="No favorites yet" action={<Button size="sm" to="/search">Find a class</Button>}>Tap the bookmark on any class to save it here.</Empty>
        ) : (
          <div className="favgrid">
            {list.map((c) => (
              <div key={c.id} className="fav">
                <CourseCard code={c.code} title={c.name} department={c.university} score={c.score} reviewCount={c.reviewCount} to={`/classes/${c.id}`} />
                <div className="fav-bar">
                  <span />
                  <div className="row-wrap" style={{ gap: 4 }}>
                    <Button variant="text" size="sm" aria-expanded={swapping === c.id} onClick={() => setSwapping(swapping === c.id ? null : c.id)}>{swapping === c.id ? 'Cancel swap' : 'Swap'}</Button>
                    <Button variant="text" size="sm" onClick={() => remove(c)}>Remove</Button>
                  </div>
                </div>
                {swapping === c.id ? <SwapPicker current={c} saved={list} onPick={(n) => swap(c, n)} /> : null}
              </div>
            ))}
            <Link to="/search" className="add-tile">
              <span style={{ font: '700 48px var(--font-display)', lineHeight: 1, color: 'var(--ruler)' }}>+</span>
              <span style={{ fontWeight: 700, fontSize: 22 }}>Find more classes</span>
              <span style={{ fontSize: 15, color: 'var(--text-2)' }}>Tap the bookmark on any class page to save it here.</span>
            </Link>
          </div>
        )}
      </div>
    </main>
  );
}

/** Search for the class to put in place of `current` (classes already saved are left out). */
function SwapPicker({ current, saved, onPick }) {
  const [q, setQ] = useState('');
  const typed = useDebounced(q.trim(), 220);
  const res = useApi(() => (typed ? classes.search({ code: typed }) : null), [typed]);
  const savedIds = new Set(saved.map((c) => c.id));
  const options = (res.data || []).filter((c) => !savedIds.has(c.id)).slice(0, 6);
  return (
    <div className="panel panel-tight stack-sm" style={{ marginTop: 8 }}>
      <label className="field"><span className="rmc-label">Swap {current.code} for…</span>
        <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder="Course code or name" /></label>
      {options.map((c) => (
        <button key={c.id} type="button" className="divider-top" onClick={() => onPick(c)}
          style={{ all: 'unset', boxSizing: 'border-box', cursor: 'pointer', display: 'flex', justifyContent: 'space-between', gap: 12, padding: '10px 0', borderTop: '1px solid var(--grid-major)' }}>
          <span><b>{c.code}</b> {c.name}</span><span className="mono-meta">{c.university}</span>
        </button>
      ))}
      {res.data && options.length === 0 ? <p className="hint" style={{ margin: 0 }}>No other classes match.</p> : null}
    </div>
  );
}
