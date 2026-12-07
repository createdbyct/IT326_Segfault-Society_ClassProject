import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Button } from '../components/rmc/index.jsx';
import { useAuth } from '../auth/AuthContext.jsx';
import { useTitle } from '../lib/useApi.js';
import { EMAIL, PASSWORD, PASSWORD_HINT, USERNAME, USERNAME_HINT } from '../lib/rules.js';

const POINTS = [
  ['Anonymous reviews.', 'Your username never appears next to a score.'],
  ['Like what helps.', 'Like or dislike reviews so the useful ones rise.'],
  ['Favorites.', 'Save classes and come back to them when you register.'],
];

export default function SignUp() {
  useTitle('Create an account');
  const { signUp } = useAuth();
  const nav = useNavigate();
  const [f, setF] = useState({ username: '', email: '', password: '' });
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const set = (k, v) => { setF((x) => ({ ...x, [k]: v })); setErrors((e) => ({ ...e, [k]: undefined, form: undefined })); };

  const submit = async (e) => {
    e.preventDefault();
    const errs = {};
    if (!USERNAME.test(f.username.trim())) errs.username = USERNAME_HINT;
    if (!EMAIL.test(f.email.trim())) errs.email = 'Enter a valid email address.';
    if (!PASSWORD.test(f.password)) errs.password = PASSWORD_HINT;
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy(true);
    try {
      await signUp({ username: f.username.trim(), email: f.email.trim(), password: f.password });
      nav('/account');
    } catch (err) {
      setErrors({ form: err.message });
    } finally { setBusy(false); }
  };

  const Err = ({ k }) => (errors[k] ? <span className="err" role="alert">{errors[k]}</span> : null);

  return (
    <main id="main" className="page rmc-fade split-aside" style={{ gridTemplateColumns: 'minmax(0, 1fr) minmax(0, 520px)', gap: 64, paddingTop: 56 }}>
      <div>
        <div className="rmc-label eyebrow">Create an account · free</div>
        <h1 className="h-xxl" style={{ fontSize: 'clamp(48px, 7vw, 84px)' }}>JOIN RATE MY CLASSES</h1>
        <p className="lede" style={{ maxWidth: 480, marginTop: 18 }}>Score the classes you've taken, save the ones you're eyeing, and see what's worth your next semester.</p>
        <ol style={{ listStyle: 'none', margin: '32px 0 0', padding: 0, maxWidth: 480 }} className="stack-sm">
          {POINTS.map(([a, b], i) => (
            <li key={a} className="panel" style={{ display: 'grid', gridTemplateColumns: '48px minmax(0, 1fr)', gap: 12, alignItems: 'baseline', padding: 16 }}>
              <span style={{ font: '700 18px var(--font-mono)', color: 'var(--ruler)' }}>0{i + 1}</span>
              <span><strong>{a}</strong> <span style={{ color: 'var(--text-2)' }}>{b}</span></span>
            </li>
          ))}
        </ol>
      </div>

      <form className="panel rmc-guides stack" style={{ padding: 28, gap: 18 }} onSubmit={submit} noValidate>
        <h2 className="h-panel" style={{ fontSize: 28 }}>Create your account</h2>
        {errors.form ? <p className="err" role="alert" style={{ margin: 0 }}>{errors.form}</p> : null}
        <label className="field"><span className="rmc-label">Username</span>
          <input value={f.username} onChange={(e) => set('username', e.target.value)} autoComplete="username" autoCapitalize="none" aria-invalid={!!errors.username} />
          {errors.username ? <Err k="username" /> : <span className="hint">You sign in with this. It's never shown on reviews.</span>}</label>
        <label className="field"><span className="rmc-label">Email</span>
          <input type="email" value={f.email} onChange={(e) => set('email', e.target.value)} placeholder="you@school.edu" autoComplete="email" aria-invalid={!!errors.email} />
          <Err k="email" /></label>
        <label className="field"><span className="rmc-label">Password</span>
          <input type="password" value={f.password} onChange={(e) => set('password', e.target.value)} autoComplete="new-password" aria-invalid={!!errors.password} />
          {errors.password ? <Err k="password" /> : <span className="hint">{PASSWORD_HINT}</span>}</label>
        <Button size="lg" type="submit" disabled={busy}>{busy ? 'Creating account…' : 'Create account'}</Button>
        <p style={{ margin: 0, textAlign: 'center', font: '700 12px var(--font-mono)', letterSpacing: '0.1em', color: 'var(--text-2)' }}>HAVE AN ACCOUNT? <Link to="/signin">SIGN IN</Link></p>
      </form>
    </main>
  );
}
