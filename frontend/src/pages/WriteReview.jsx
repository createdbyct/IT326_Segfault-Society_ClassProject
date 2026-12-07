import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { classes, professors, reviews, universities } from '../api/index.js';
import { Button, ScoreRuler, Tag } from '../components/rmc/index.jsx';
import { ErrorState, Loading } from '../components/States.jsx';
import { useAuth } from '../auth/AuthContext.jsx';
import { useToast } from '../lib/toast.jsx';
import { useApi, useDebounced, useTitle } from '../lib/useApi.js';
import { COMMENT_MAX } from '../lib/rules.js';
import { GRADES, reviewTags, SEMESTERS } from '../lib/reviewFields.js';

const THIS_YEAR = new Date().getFullYear();
const YEARS = Array.from({ length: 8 }, (_, i) => String(THIS_YEAR - i));

/** /review (pick a class first), /classes/:id/review (new), /classes/:id/review?edit=<reviewId> (edit). */
export default function WriteReview() {
  const { id } = useParams();
  if (!id) return <PickClass />;
  return <ReviewForm classId={id} />;
}

function PickClass() {
  useTitle('Rate a class');
  const nav = useNavigate();
  const [q, setQ] = useState('');
  const typed = useDebounced(q.trim(), 220);
  const res = useApi(() => (typed ? classes.search({ code: typed }) : null), [typed]);
  return (
    <main id="main" className="page page-narrow rmc-fade">
      <div className="rmc-label eyebrow">Rate a class · anonymous · about 2 minutes</div>
      <h1 className="h-xl">Which class?</h1>
      <label className="field on-mat" style={{ marginTop: 28 }}><span className="rmc-label">Course code or name</span>
        <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder="IT326, Calculus…" /></label>
      <div className="stack-sm" style={{ marginTop: 20 }}>
        {(res.data || []).map((c) => (
          <button key={c.id} type="button" className="rowcard" onClick={() => nav(`/classes/${c.id}/review`)}
            style={{ gridTemplateColumns: 'minmax(0,1fr) auto', cursor: 'pointer', textAlign: 'left', color: 'var(--text)', font: 'inherit' }}>
            <span><span className="rowcard-code" style={{ marginTop: 0, fontSize: 26 }}>{c.code}</span><span className="rowcard-title">{[c.name, c.university].filter(Boolean).join(' · ')}</span></span>
            <span className="rmc-label eyebrow">Score it →</span>
          </button>
        ))}
        {res.data && res.data.length === 0 ? <p className="hint">No match. <Link to="/classes/new">Add the class</Link> first, then score it.</p> : null}
      </div>
    </main>
  );
}

function ReviewForm({ classId }) {
  const [params] = useSearchParams();
  const editId = params.get('edit');
  const nav = useNavigate();
  const toast = useToast();
  const { user } = useAuth();
  const cls = useApi(() => classes.get(classId), [classId]);
  // There's no "get one review" route, so the class's reviews are loaded and searched (yours, or the one being edited).
  const all = useApi(() => classes.reviews(classId), [classId]);
  const existing = editId && all.data ? all.data.find((r) => String(r.id) === editId) : null;
  const mine = user && all.data ? all.data.find((r) => r.accountId === user.id) : null;
  useTitle(cls.data ? `Score ${cls.data.code}` : 'Rate a class');

  // Already scored this class? Edit that review instead of starting a duplicate.
  useEffect(() => { if (!editId && mine) nav(`/classes/${classId}/review?edit=${mine.id}`, { replace: true }); }, [editId, mine, classId, nav]);

  const [f, setF] = useState(null);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);

  // Initial form: the review being edited, or blanks.
  useEffect(() => {
    if (!cls.data || !all.data) return;
    const blank = { score: null, text: '', grade: '', semester: SEMESTERS[0], year: YEARS[0], textbookRequired: null, attendanceRequired: null, professor: null };
    if (existing) { setF({ ...blank, ...existing }); return; }
    setF(blank);
  }, [cls.data, all.data, existing, classId]);

  const set = (k, v) => { setF((x) => ({ ...x, [k]: v })); setErrors((e) => ({ ...e, [k]: undefined })); };

  if (cls.error) return <main id="main" className="page page-narrow rmc-fade"><ErrorState error={cls.error} onRetry={cls.reload} /></main>;
  if (all.error) return <main id="main" className="page page-narrow rmc-fade"><ErrorState error={all.error} onRetry={all.reload} /></main>;
  if (!cls.data || !all.data || !f) return <main id="main" className="page page-narrow rmc-fade"><Loading rows={4} height={160} /></main>;
  if (editId && (!existing || existing.accountId !== user?.id)) {
    return <main id="main" className="page page-narrow rmc-fade"><ErrorState error={{ message: "That review doesn't exist, or it isn't yours to edit." }} /></main>;
  }
  const c = cls.data;

  const validate = () => {
    const e = {};
    if (!f.score) e.score = 'Pick a score from 1 to 5.';
    if (!f.text.trim()) e.text = 'Write a sentence or two.';
    if (f.text.length > COMMENT_MAX) e.text = `Keep it to ${COMMENT_MAX} characters.`;
    if (!editId) {
      if (!f.professor) e.professor = 'Find and pick the professor you had.';
      if (!f.grade) e.grade = 'Pick the grade you got.';
      if (f.textbookRequired == null) e.textbookRequired = 'Pick one.';
      if (f.attendanceRequired == null) e.attendanceRequired = 'Pick one.';
    }
    return e;
  };

  const submit = async (ev) => {
    ev.preventDefault();
    const e = validate();
    setErrors(e);
    if (Object.keys(e).length) { setTimeout(() => document.querySelector('[data-error="true"]')?.scrollIntoView({ behavior: 'smooth', block: 'center' })); return; }
    setBusy(true);
    try {
      if (editId) {
        await reviews.update(editId, { rating: f.score, comment: f.text.trim() });
      } else {
        await reviews.create(classId, {
          grade_received: f.grade, semester_taken: f.semester, year_taken: f.year,
          textbook_required: f.textbookRequired, attendance_required: f.attendanceRequired,
          professor_id: f.professor.id, rating: f.score, comment: f.text.trim(),
        });
      }
      toast(editId ? 'Review updated' : `Thanks — your score for ${c.code} is in.`);
      nav(`/classes/${classId}`);
    } catch (err) {
      toast(err.message);
    } finally { setBusy(false); }
  };


  const Err = ({ k }) => (errors[k] ? <p className="err" role="alert" data-error="true" style={{ margin: '10px 0 0' }}>{errors[k]}</p> : null);
  const YesNo = ({ k, yes, no }) => (
    <div className="row-wrap" style={{ gap: 8 }} role="radiogroup">
      <Tag selected={f[k] === true} onToggle={() => set(k, true)}>{yes}</Tag>
      <Tag selected={f[k] === false} onToggle={() => set(k, false)}>{no}</Tag>
    </div>
  );

  return (
    <main id="main" className="page page-narrow rmc-fade">
      <div className="rmc-label eyebrow">{editId ? 'Edit your review' : 'Rate a class · anonymous · about 2 minutes'}</div>
      <h1 className="h-xl">Score {c.code}</h1>
      <p style={{ margin: '12px 0 0', fontSize: 20, color: 'var(--text-2)' }}>{c.name ? `${c.name} · ` : ''}<Link to={`/classes/${classId}`}>Back to {c.code}</Link>{!editId ? <> · <Link to="/review">Change class</Link></> : null}</p>

      <form className="rmc-guides" onSubmit={submit} noValidate style={{ marginTop: 32, background: 'var(--panel)', border: '1.5px solid var(--line)' }}>
        {editId ? (
          <div style={{ padding: 24, borderBottom: '1.5px solid var(--line)' }}>
            <div className="rmc-label" style={{ marginBottom: 10 }}>{f.term} · these can't be changed</div>
            <div className="rmc-tags">{reviewTags(f).map((t) => <Tag key={t}>{t}</Tag>)}</div>
          </div>
        ) : (
          <>
            <div className="q">
              <span className="q-num">01</span>
              <div>
                <h2>Who taught it?</h2>
                <ProfessorPicker value={f.professor} onChange={(p) => set('professor', p)} />
                <Err k="professor" />
              </div>
            </div>
            <div className="grid cols-3" style={{ padding: 24, borderBottom: '1.5px solid var(--line)' }}>
              <label className="field"><span className="rmc-label">Semester</span>
                <select value={f.semester} onChange={(e) => set('semester', e.target.value)}>{SEMESTERS.map((t) => <option key={t}>{t}</option>)}</select></label>
              <label className="field"><span className="rmc-label">Year</span>
                <select value={f.year} onChange={(e) => set('year', e.target.value)}>{YEARS.map((y) => <option key={y}>{y}</option>)}</select></label>
              <label className="field"><span className="rmc-label">Your final grade</span>
                <select value={f.grade} onChange={(e) => set('grade', e.target.value)} aria-invalid={!!errors.grade}><option value="">Choose…</option>{GRADES.map((g) => <option key={g}>{g}</option>)}</select>
                {errors.grade ? <span className="err" data-error="true">{errors.grade}</span> : null}</label>
            </div>
            <div className="q">
              <span className="q-num">02</span>
              <div className="stack-sm" style={{ gap: 14 }}>
                <h2 style={{ margin: 0 }}>Textbook required?</h2>
                <YesNo k="textbookRequired" yes="Yes, required" no="No" />
                <Err k="textbookRequired" />
                <h2 style={{ margin: '10px 0 0' }}>Attendance required?</h2>
                <YesNo k="attendanceRequired" yes="Yes, required" no="No, optional" />
                <Err k="attendanceRequired" />
              </div>
            </div>
          </>
        )}

        <div className="q">
          <span className="q-num">{editId ? '01' : '03'}</span>
          <div>
            <h2>Overall, how would you score this class?</h2>
            <p className="q-help">Score the class, not the person teaching it. 1 = avoid it, 5 = take it.</p>
            <ScoreRuler score={f.score} onChange={(v) => set('score', v)} label={`Your score for ${c.code}`} />
            <Err k="score" />
          </div>
        </div>

        <div className="q" style={{ borderBottom: '1.5px solid var(--line)' }}>
          <span className="q-num">{editId ? '02' : '04'}</span>
          <div className="stack-sm" style={{ gap: 14 }}>
            <label className="field">
              <span style={{ fontSize: 24, fontWeight: 700, letterSpacing: '-0.02em' }}>Write your review</span>
              <span style={{ color: 'var(--text-2)', fontSize: 15 }}>What do you wish you'd known in week one? No names of students, no personal attacks.</span>
              <textarea value={f.text} maxLength={COMMENT_MAX} onChange={(e) => set('text', e.target.value)} aria-invalid={!!errors.text} placeholder="Start the projects early…" />
            </label>
            <div className="between"><Err k="text" /><span style={{ marginLeft: 'auto', font: '500 12px var(--font-mono)', color: 'var(--text-2)' }}>{f.text.length} / {COMMENT_MAX}</span></div>
          </div>
        </div>

        <div className="between" style={{ padding: 24, gap: 20 }}>
          <p style={{ margin: 0, fontSize: 14, lineHeight: '20px', color: 'var(--text-2)', maxWidth: 440 }}>By submitting you confirm you took this class. Reviews that name or attack people are removed.</p>
          <div className="row-wrap" style={{ gap: 12 }}>
            <Button variant="text" to={`/classes/${classId}`}>Cancel</Button>
            <Button size="lg" type="submit" disabled={busy}>{busy ? 'Submitting…' : editId ? 'Save changes' : 'Submit score'}</Button>
          </div>
        </div>
      </form>
    </main>
  );
}

/** Find a professor by full name (GET /professors) and pick one, or add them (POST /professors). */
function ProfessorPicker({ value, onChange }) {
  const [q, setQ] = useState({ name: value?.name || '', university: '' });
  const [found, setFound] = useState(null);
  const [error, setError] = useState('');
  const [missingUni, setMissingUni] = useState(false);
  const [adding, setAdding] = useState(false);
  const find = async () => {
    setError(''); setMissingUni(false);
    if (!q.name.trim()) { setError('Type the professor\'s full name.'); return; }
    try {
      const list = await professors.search({ name: q.name.trim(), university: q.university.trim() || undefined });
      setFound(list);
      if (list.length === 1) onChange(list[0]);
    } catch (e) { setError(e.message); }
  };
  const add = async (alsoUniversity = false) => {
    setError('');
    if (!q.university.trim()) { setError('Type the university they teach at, then add them.'); return; }
    setAdding(true);
    try {
      if (alsoUniversity) await universities.create({ name: q.university.trim() });
      const { id } = await professors.create({ name: q.name.trim(), university: q.university.trim() });
      setMissingUni(false);
      setFound([{ id, name: q.name.trim() }]);
      onChange({ id, name: q.name.trim() });
    } catch (e) {
      setError(e.message);
      setMissingUni(e.message === 'University does not exist');
    } finally { setAdding(false); }
  };
  return (
    <div className="stack-sm" style={{ gap: 12 }}>
      <p className="q-help">Type their full name the way the school lists it, then press Find.</p>
      <div className="grid cols-2" style={{ gap: 12 }}>
        <label className="field"><span className="rmc-label">Professor's full name</span>
          <input value={q.name} onChange={(e) => setQ({ ...q, name: e.target.value })} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); find(); } }} /></label>
        <label className="field"><span className="rmc-label">University (optional)</span>
          <input value={q.university} onChange={(e) => setQ({ ...q, university: e.target.value })} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); find(); } }} /></label>
      </div>
      <div><Button variant="outline" size="sm" onClick={find}>Find</Button></div>
      {error ? <p className="err" style={{ margin: 0 }}>{error}</p> : null}
      {found && found.length === 0 ? (
        <div className="stack-sm" style={{ gap: 8 }}>
          <p className="hint" style={{ margin: 0 }}>No professor with that exact name{q.university ? ' at that university' : ''}. Check the spelling, or add them.</p>
          <div><Button variant="outline" size="sm" disabled={adding} onClick={() => add(false)}>{adding ? 'Adding…' : `Add ${q.name.trim()}`}</Button></div>
        </div>
      ) : null}
      {missingUni ? (
        <div><Button variant="outline" size="sm" disabled={adding} onClick={() => add(true)}>Add “{q.university.trim()}” as a new university too</Button></div>
      ) : null}
      {found && found.length > 1 ? (
        <div className="row-wrap" style={{ gap: 8 }} role="radiogroup" aria-label="Pick the professor">
          {found.map((p) => <Tag key={p.id} selected={value?.id === p.id} onToggle={() => onChange(p)}>{p.name} · #{p.id}</Tag>)}
        </div>
      ) : null}
      {value ? <p className="hint" style={{ margin: 0 }}>Picked: <b>{value.name}</b></p> : null}
    </div>
  );
}
