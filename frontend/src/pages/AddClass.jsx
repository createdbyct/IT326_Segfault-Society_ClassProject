import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { classes, universities } from '../api/index.js';
import { Button, ScoreRuler } from '../components/rmc/index.jsx';
import { ErrorState, Loading } from '../components/States.jsx';
import { useAuth } from '../auth/AuthContext.jsx';
import { useToast } from '../lib/toast.jsx';
import { useDebounced, useTitle } from '../lib/useApi.js';

/** /classes/new: POST /classes. /classes/:id/edit: PUT /classes/:id (only for the account that added it).
 *  Both take { code, name, university }; the university has to exist already (or can be added here). */
export default function AddClass() {
  const { id: editId } = useParams();
  useTitle(editId ? 'Edit class' : 'Add a class');
  const nav = useNavigate();
  const toast = useToast();
  const { user } = useAuth();
  const [f, setF] = useState({ code: '', name: '', university: '' });
  const [loadState, setLoadState] = useState(editId ? 'loading' : 'ready');   // edit: fill the form from the class first
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const [existing, setExisting] = useState([]);
  const [missingUni, setMissingUni] = useState(false);

  const set = (k, v) => { setF((x) => ({ ...x, [k]: v })); setErrors((e) => ({ ...e, [k]: undefined, form: undefined })); setMissingUni(false); };
  const code = f.code.trim().toUpperCase();

  useEffect(() => {
    if (!editId) return;
    classes.get(editId).then((c) => {
      if (c.createdBy !== user?.id) { setLoadState({ message: 'Only the person who added this class can edit it.' }); return; }
      setF({ code: c.code, name: c.name || '', university: c.university || '' });
      setLoadState('ready');
    }).catch((e) => setLoadState(e));
  }, [editId, user]);

  // "Is it already here?": the same search the Find a class page uses (not when editing).
  const typed = useDebounced(code, 300);
  useEffect(() => {
    if (editId || typed.length < 2) { setExisting([]); return undefined; }
    let live = true;
    classes.search({ code: typed, university: f.university.trim() || undefined }).then((l) => { if (live) setExisting(l.slice(0, 6)); }).catch(() => setExisting([]));
    return () => { live = false; };
  }, [typed, f.university, editId]);

  // alsoUniversity: add the typed university first (POST /universities), after the backend said it doesn't exist
  const submit = async (e, alsoUniversity = false) => {
    e?.preventDefault();
    const errs = {};
    if (code.length < 3 || code.length > 10) errs.code = 'Use the course code, 3 to 10 characters (like IT326).';
    if (f.name.trim().length < 3 || f.name.trim().length > 100) errs.name = 'Add the class name, 3 to 100 characters (like Software Engineering).';
    if (!f.university.trim()) errs.university = 'Type the university name.';
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy(true);
    try {
      if (alsoUniversity) await universities.create({ name: f.university.trim() });
      const body = { code, name: f.name.trim(), university: f.university.trim() };
      if (editId) {
        await classes.update(editId, body);
        toast(`${code} saved`);
        nav(`/classes/${editId}`);
      } else {
        const created = await classes.create(body);
        toast(`${code} added. Score it while it's fresh.`);
        nav(`/classes/${created.id}`);
      }
    } catch (err) {
      setErrors({ form: err.message });
      setMissingUni(err.message === 'University does not exist');
    } finally { setBusy(false); }
  };

  const Err = ({ k }) => (errors[k] ? <span className="err" role="alert">{errors[k]}</span> : null);
  if (loadState === 'loading') return <main id="main" className="page rmc-fade"><Loading rows={2} height={160} /></main>;
  if (loadState !== 'ready') return <main id="main" className="page rmc-fade"><ErrorState error={loadState} /></main>;

  return (
    <main id="main" className="page rmc-fade">
      <div className="rmc-label eyebrow">{editId ? <Link to={`/classes/${editId}`}>Back to the class</Link> : 'Contribute'}</div>
      <h1 className="h-xl">{editId ? 'Edit class' : 'Add a class'}</h1>
      <p className="lede">{editId ? 'Fix the code, name or university. Reviews stay with the class.' : "Can't find your class? Add it once and every student after you can score it."}</p>

      <div className="split-aside" style={{ marginTop: 32, gap: 32 }}>
        <form className="panel rmc-guides stack" style={{ padding: 28, gap: 22 }} onSubmit={submit} noValidate>
          {errors.form ? <p className="err" role="alert" style={{ margin: 0 }}>{errors.form}</p> : null}
          {missingUni ? (
            <div className="row-wrap" style={{ gap: 12, alignItems: 'center' }}>
              <span className="hint">Check the spelling, or add it.</span>
              <Button variant="outline" size="sm" disabled={busy} onClick={() => submit(null, true)}>{editId ? `Add “${f.university.trim()}” and save` : <>Add “{f.university.trim()}” and this class</>}</Button>
            </div>
          ) : null}
          <label className="field"><span className="rmc-label">Course code</span>
            <input value={f.code} onChange={(e) => set('code', e.target.value)} placeholder="IT326" aria-invalid={!!errors.code} autoCapitalize="characters" />
            {errors.code ? <Err k="code" /> : <span className="hint">3 to 10 characters, the way the catalog writes it.</span>}</label>
          <label className="field"><span className="rmc-label">Class name</span>
            <input value={f.name} onChange={(e) => set('name', e.target.value)} placeholder="Software Engineering" aria-invalid={!!errors.name} />
            {errors.name ? <Err k="name" /> : <span className="hint">The title from the course catalog.</span>}</label>
          <label className="field"><span className="rmc-label">University</span>
            <input value={f.university} onChange={(e) => set('university', e.target.value)} placeholder="Illinois State University" aria-invalid={!!errors.university} />
            {errors.university ? <Err k="university" /> : <span className="hint">The full name. If it's not in Rate My Classes yet, you can add it.</span>}</label>
          <div className="form-actions">
            <span className="hint" style={{ maxWidth: 360 }}>{editId ? 'Only you can edit this class, because you added it.' : 'You can score it right after adding it. Only you will be able to edit or delete it.'}</span>
            <div className="row-wrap" style={{ gap: 12 }}>
              <Button variant="outline" to={editId ? `/classes/${editId}` : '/search'}>Cancel</Button>
              <Button type="submit" disabled={busy}>{busy ? 'Saving…' : editId ? 'Save changes' : 'Add class'}</Button>
            </div>
          </div>
        </form>

        <aside className="stack">
          {existing.length ? (
            <div className="panel panel-tight" style={{ borderColor: 'var(--ruler)' }}>
              <div className="rmc-label eyebrow" style={{ marginBottom: 10 }}>Is it already here?</div>
              <p style={{ margin: '0 0 12px', fontSize: 15, lineHeight: '22px' }}>These match <strong>{typed}</strong>:</p>
              {existing.map((s) => (
                <Link key={s.id} to={`/classes/${s.id}`} className="divider-top" style={{ display: 'flex', justifyContent: 'space-between', gap: 12, padding: '10px 0', color: 'var(--text)', textDecoration: 'none' }}>
                  <span><b>{s.code}</b> {s.name}</span><span style={{ font: '500 13px var(--font-mono)', color: 'var(--text-2)', textAlign: 'right' }}>{s.university} →</span>
                </Link>
              ))}
            </div>
          ) : null}
          <div className="panel panel-tight">
            <div className="rmc-label" style={{ marginBottom: 10 }}>Before you add</div>
            <ol style={{ margin: 0, paddingLeft: 20, fontSize: 15, lineHeight: '23px', color: 'var(--text-2)' }}>
              <li>Search first. Cross-listed classes share one page.</li>
              <li>Use the official course code.</li>
            </ol>
          </div>
          <div className="panel panel-tight rmc-guides">
            <div className="rmc-label" style={{ marginBottom: 12 }}>Preview</div>
            <div style={{ fontWeight: 700, fontSize: 34, letterSpacing: '-0.04em', lineHeight: 1 }}>{code || 'IT000'}</div>
            <div style={{ fontSize: 16, color: 'var(--text-2)', margin: '4px 0 14px' }}>{f.name.trim() || 'Class name'}</div>
            <ScoreRuler score={null} size="sm" />
          </div>
        </aside>
      </div>
    </main>
  );
}
