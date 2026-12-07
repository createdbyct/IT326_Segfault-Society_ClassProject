import { useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { classes, reviews as reviewsApi } from '../api/index.js';
import { Button, ReviewCard, ScoreRuler, Tag } from '../components/rmc/index.jsx';
import FavoriteButton, { useFavoriteIds } from '../components/FavoriteButton.jsx';
import { Empty, ErrorState, Loading } from '../components/States.jsx';
import { useAuth } from '../auth/AuthContext.jsx';
import { useToast } from '../lib/toast.jsx';
import { useApi, useTitle } from '../lib/useApi.js';
import { GRADES, reviewTags, SEMESTERS } from '../lib/reviewFields.js';

const SORTS = [['all', 'All reviews'], ['likes', 'Most liked']];
const NO_FILTERS = { semester: '', year: '', grade: '', professor: '', textbook: '', attendance: '', rating: '' };

export default function ClassPage() {
  const { id } = useParams();
  const cls = useApi(() => classes.get(id), [id]);
  useTitle(cls.data ? [cls.data.code, cls.data.name].filter(Boolean).join(' ') : 'Class');

  if (cls.loading && !cls.data) return <main id="main" className="page rmc-fade"><Loading rows={3} height={180} /></main>;
  if (cls.error) return <main id="main" className="page rmc-fade"><ErrorState error={cls.error} onRetry={cls.reload} /></main>;
  return <ClassView c={cls.data} reloadClass={cls.reload} />;
}

function ClassView({ c, reloadClass }) {
  const { user } = useAuth();
  const toast = useToast();
  const nav = useNavigate();
  const favIds = useFavoriteIds();
  const isOwner = !!user && c.createdBy === user.id;   // only the account that added the class can edit / delete it
  const [filters, setFilters] = useState(NO_FILTERS);
  const [sort, setSort] = useState('all');
  const filtering = Object.values(filters).some(Boolean);

  // Every review (for the count and to find yours), then the list shown with the filters / sort applied.
  const all = useApi(() => classes.reviews(c.id), [c.id]);
  const shown = useApi(async () => {
    const params = {
      semester: filters.semester, year: filters.year, grade: filters.grade, professor: filters.professor.trim(),
      textbook: filters.textbook, attendance: filters.attendance, rating: filters.rating,
    };
    if (sort !== 'likes') return classes.reviews(c.id, filtering ? params : undefined);
    // The most-liked route takes no filters, so keep its order and drop the reviews the filtered list leaves out.
    const [byLikes, filtered] = await Promise.all([classes.reviewsByLikes(c.id), filtering ? classes.reviews(c.id, params) : null]);
    if (!filtered) return byLikes;
    const keep = new Set(filtered.map((r) => r.id));
    return byLikes.filter((r) => keep.has(r.id));
  }, [c.id, sort, JSON.stringify(filters)]);

  const mine = useMemo(() => (user && all.data ? all.data.find((r) => r.accountId === user.id) : null), [all.data, user]);
  const years = useMemo(() => [...new Set((all.data || []).map((r) => r.year).filter(Boolean))].sort().reverse(), [all.data]);
  const count = all.data ? all.data.length : null;
  const setFilter = (k, v) => setFilters((f) => ({ ...f, [k]: v }));

  // Like / Dislike: pressing a highlighted button again takes your vote back. Liking replaces a dislike and vice versa.
  const vote = async (r, kind) => {
    if (!user) { toast('Sign in to like or dislike reviews'); return; }
    const like = kind === 'like';
    const undo = like ? r.likedByMe : r.dislikedByMe;
    try {
      if (like) await (undo ? reviewsApi.unlike(r.id) : reviewsApi.like(r.id));
      else await (undo ? reviewsApi.undislike(r.id) : reviewsApi.dislike(r.id));
      shown.setData((list) => list.map((x) => (x.id === r.id ? afterVote(x, kind, undo) : x)));
      if (sort === 'likes') shown.reload();   // the order may change
    } catch (e) { toast(e.message); }
  };
  const deleteClass = async () => {
    const count = all.data ? all.data.length : 0;
    if (!window.confirm(`Delete ${c.code}${count ? ` and its ${count} review${count === 1 ? '' : 's'}` : ''}? This can't be undone.`)) return;
    try { await classes.remove(c.id); toast(`${c.code} deleted`); nav('/search'); } catch (e) { toast(e.message); }
  };
  const remove = async (r) => {
    if (!window.confirm(`Delete your review of ${c.code}? This can't be undone.`)) return;
    try { await reviewsApi.remove(r.id); toast('Review deleted'); all.reload(); shown.reload(); reloadClass(); } catch (e) { toast(e.message); }
  };

  return (
    <main id="main" className="page rmc-fade" style={{ paddingTop: 32 }}>
      <div className="rmc-label crumbs"><Link to={`/search?q=${encodeURIComponent(c.code)}&university=${encodeURIComponent(c.university || '')}`}>{c.university || 'Classes'}</Link> / <span className="here">{c.code}</span></div>
      <div className="split-aside" style={{ marginTop: 24, gridTemplateColumns: 'minmax(0, 1fr) minmax(0, 500px)', gap: 48, alignItems: 'end' }}>
        <div>
          <div className="rmc-label eyebrow">Course · {c.university}</div>
          <h1 className="h-code">{c.code}</h1>
          {c.name ? <p style={{ margin: '14px 0 0', fontSize: 28, fontWeight: 500, color: 'var(--text-2)' }}>{c.name}</p> : null}
          <div className="row-wrap" style={{ gap: 12, marginTop: 24 }}>
            {mine ? <Button to={`/classes/${c.id}/review?edit=${mine.id}`}>Edit your review</Button> : <Button to={`/classes/${c.id}/review`}>Rate this class</Button>}
            <FavoriteButton classId={c.id} code={c.code} initial={favIds.has(c.id)} variant="button" />
            {isOwner ? <Button variant="outline" to={`/classes/${c.id}/edit`}>Edit class</Button> : null}
          </div>
        </div>
        <div className="panel rmc-guides">
          <ScoreRuler score={count ? c.rating : null} size="lg" caption={count == null ? '' : `${count} review${count === 1 ? '' : 's'}`} />
          {count === 0 ? <p className="hint" style={{ margin: '12px 0 0' }}>No reviews yet. Be the first to score it.</p> : null}
        </div>
      </div>

      <div className="split-aside" style={{ marginTop: 48, gap: 48 }}>
        <section aria-labelledby="rev-title">
          <div className="between" style={{ alignItems: 'end', marginBottom: 16 }}>
            <h2 id="rev-title" className="h-section">{shown.data ? shown.data.length : count ?? ''} reviews{filtering ? ' (filtered)' : ''}</h2>
            <div className="row-wrap">
              {SORTS.map(([k, l]) => <Tag key={k} selected={sort === k} onToggle={() => setSort(k)}>{l}</Tag>)}
            </div>
          </div>

          {shown.error ? <ErrorState error={shown.error} onRetry={shown.reload} /> : !shown.data ? <Loading rows={3} height={160} /> : shown.data.length === 0 ? (
            <Empty title={filtering ? 'No reviews match' : 'No reviews yet'} action={filtering ? <Button variant="outline" size="sm" onClick={() => setFilters(NO_FILTERS)}>Clear filters</Button> : <Button size="sm" to={`/classes/${c.id}/review`}>Be the first</Button>}>
              {filtering ? 'Try fewer filters.' : 'Nobody has scored this class yet.'}
            </Empty>
          ) : (
            <div className="stack" style={{ opacity: shown.loading ? 0.6 : 1 }}>
              {shown.data.map((r) => {
                const isMine = user && r.accountId === user.id;
                return (
                  <ReviewCard key={r.id} score={r.score} term={r.term} year={isMine ? 'YOUR REVIEW' : null} text={r.text} tags={reviewTags(r)}
                    className={isMine ? 'rmc-guides' : undefined}
                    actions={<>
                      <Button variant="text" size="sm" aria-pressed={!!r.likedByMe} onClick={() => vote(r, 'like')}
                        aria-label={`${r.likedByMe ? 'Remove your like' : 'Like'} (${r.likes} like${r.likes === 1 ? '' : 's'})`}>Like · {r.likes}</Button>
                      <Button variant="text" size="sm" aria-pressed={!!r.dislikedByMe} onClick={() => vote(r, 'dislike')}
                        aria-label={`${r.dislikedByMe ? 'Remove your dislike' : 'Dislike'} (${r.dislikes} dislike${r.dislikes === 1 ? '' : 's'})`}>Dislike · {r.dislikes}</Button>
                      {isMine ? <Button variant="text" size="sm" to={`/classes/${c.id}/review?edit=${r.id}`}>Edit</Button> : null}
                      {isMine ? <Button variant="text" size="sm" onClick={() => remove(r)}>Delete</Button> : null}
                    </>} />
                );
              })}
            </div>
          )}
        </section>

        <aside className="stack">
          <div className="panel panel-tight stack-sm">
            <div className="between"><span className="rmc-label">Filter reviews</span>
              {filtering ? <Button variant="text" size="sm" onClick={() => setFilters(NO_FILTERS)}>Clear</Button> : null}</div>
            <div className="grid cols-2" style={{ gap: 12 }}>
              <Select label="Semester" value={filters.semester} onChange={(v) => setFilter('semester', v)} options={SEMESTERS} />
              <Select label="Year" value={filters.year} onChange={(v) => setFilter('year', v)} options={years} />
              <Select label="Grade" value={filters.grade} onChange={(v) => setFilter('grade', v)} options={GRADES} />
              <Select label="Rating at least" value={filters.rating} onChange={(v) => setFilter('rating', v)} options={['1', '2', '3', '4', '5']} />
              <Select label="Textbook" value={filters.textbook} onChange={(v) => setFilter('textbook', v)} options={[['true', 'Required'], ['false', 'Not required']]} />
              <Select label="Attendance" value={filters.attendance} onChange={(v) => setFilter('attendance', v)} options={[['true', 'Required'], ['false', 'Optional']]} />
            </div>
            <label className="field compact"><span className="rmc-label">Professor (full name)</span>
              <input value={filters.professor} onChange={(e) => setFilter('professor', e.target.value)} placeholder="Any professor" /></label>
          </div>
          {!mine ? (
            <div className="callout">
              <div style={{ fontWeight: 700, fontSize: 26, letterSpacing: '-0.02em' }}>TOOK {c.code}?</div>
              <p style={{ margin: '6px 0 16px', fontSize: 15, lineHeight: '22px' }}>Score it in about two minutes. Anonymous.</p>
              <Link to={`/classes/${c.id}/review`} className="callout-btn center">Rate this class</Link>
            </div>
          ) : null}
        </aside>
      </div>

      {isOwner ? (
        <section className="danger-zone" style={{ marginTop: 48 }}>
          <div>
            <h2 style={{ margin: 0, fontSize: 22, fontWeight: 700, color: 'var(--blade-text)' }}>Delete this class</h2>
            <p className="hint" style={{ margin: '6px 0 0', maxWidth: 520 }}>You added {c.code}, so you can delete it. Its reviews are deleted too. This can't be undone.</p>
          </div>
          <button type="button" className="btn-danger" onClick={deleteClass}>Delete class</button>
        </section>
      ) : null}
    </main>
  );
}

/** A filter dropdown. options: ['A', 'B'] or [['true', 'Required'], ...]. Empty value = any. */
function Select({ label, value, onChange, options }) {
  return (
    <label className="field compact"><span className="rmc-label">{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">Any</option>
        {options.map((o) => (Array.isArray(o) ? <option key={o[0]} value={o[0]}>{o[1]}</option> : <option key={o}>{o}</option>))}
      </select></label>
  );
}

/** A review's counts after you vote, so the buttons update without reloading the list. */
function afterVote(r, kind, undo) {
  const x = { ...r };
  if (kind === 'like') {
    if (undo) { x.likedByMe = false; x.likes -= 1; return x; }
    x.likedByMe = true; x.likes += 1;
    if (x.dislikedByMe) { x.dislikedByMe = false; x.dislikes -= 1; }
  } else {
    if (undo) { x.dislikedByMe = false; x.dislikes -= 1; return x; }
    x.dislikedByMe = true; x.dislikes += 1;
    if (x.likedByMe) { x.likedByMe = false; x.likes -= 1; }
  }
  return x;
}
