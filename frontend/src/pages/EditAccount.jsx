import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { me } from '../api/index.js';
import { Button } from '../components/rmc/index.jsx';
import { useAuth } from '../auth/AuthContext.jsx';
import { useToast } from '../lib/toast.jsx';
import { useTitle } from '../lib/useApi.js';
import { EMAIL, PASSWORD, PASSWORD_HINT } from '../lib/rules.js';

const SECTIONS = [['login', 'EMAIL & PASSWORD'], ['delete', 'DELETE ACCOUNT']];

/** PATCH /me { old_password, new_password?, email? } and DELETE /me { password }. */
export default function EditAccount() {
  useTitle('Edit account');
  const { user, setUser, refresh } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
  const [f, setF] = useState({ email: user.email, current: '', next: '', confirm: '' });
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const [active, setActive] = useState('login');

  const set = (k, v) => { setF((x) => ({ ...x, [k]: v })); setErrors((e) => ({ ...e, [k]: undefined, form: undefined })); };

  const save = async (e) => {
    e.preventDefault();
    const newEmail = f.email.trim() !== user.email ? f.email.trim() : '';
    const errs = {};
    if (!newEmail && !f.next) errs.form = 'Change your email or enter a new password first.';
    if (newEmail && !EMAIL.test(newEmail)) errs.email = 'Enter a valid email address.';
    if (f.next && !PASSWORD.test(f.next)) errs.next = PASSWORD_HINT;
    if (f.next !== f.confirm) errs.confirm = "Passwords don't match.";
    if (!f.current) errs.current = 'Enter your current password to save changes.';
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy(true);
    try {
      await me.update({ oldPassword: f.current, newPassword: f.next, email: newEmail });
      await refresh();
      toast([newEmail ? 'Email updated' : null, f.next ? 'Password changed' : null].filter(Boolean).join('. '));
      nav('/account');
    } catch (err) {
      setErrors({ form: err.message });
    } finally { setBusy(false); }
  };

  const destroy = async () => {
    const password = window.prompt('Enter your password to permanently delete your account.');
    if (!password) return;
    try { await me.remove(password); setUser(null); nav('/'); toast('Your account was deleted.'); } catch (err) { toast(err.message); }
  };

  const Err = ({ k }) => (errors[k] ? <span className="err" role="alert">{errors[k]}</span> : null);

  return (
    <main id="main" className="page rmc-fade">
      <div className="rmc-label crumbs"><Link to="/account">Account</Link> / <span className="here">Edit</span></div>
      <h1 className="h-xl">Edit account</h1>

      <div className="split-nav" style={{ marginTop: 32 }}>
        <nav aria-label="Account sections" className="side-nav">
          {SECTIONS.map(([id, label]) => (
            <a key={id} href={`#${id}`} onClick={() => setActive(id)} className={[active === id ? 'active' : '', id === 'delete' ? 'danger' : ''].join(' ')}>{label}</a>
          ))}
        </nav>

        <form className="stack" style={{ gap: 20 }} onSubmit={save} noValidate>
          <section id="login" className="panel rmc-guides stack">
            <h2 className="h-panel">Email &amp; password</h2>
            {errors.form ? <p className="err" role="alert" style={{ margin: 0 }}>{errors.form}</p> : null}
            <div className="grid cols-2">
              <label className="field"><span className="rmc-label">Username</span>
                <input value={user.username} readOnly /><span className="hint">Usernames can't be changed.</span></label>
              <label className="field"><span className="rmc-label">Email</span>
                <input type="email" value={f.email} onChange={(e) => set('email', e.target.value)} autoComplete="email" aria-invalid={!!errors.email} /><Err k="email" /></label>
            </div>
            <div className="grid cols-2">
              <label className="field"><span className="rmc-label">New password</span>
                <input type="password" value={f.next} onChange={(e) => set('next', e.target.value)} autoComplete="new-password" aria-invalid={!!errors.next} />
                {errors.next ? <Err k="next" /> : <span className="hint">Leave blank to keep your password.</span>}</label>
              <label className="field"><span className="rmc-label">Confirm new password</span>
                <input type="password" value={f.confirm} onChange={(e) => set('confirm', e.target.value)} autoComplete="new-password" aria-invalid={!!errors.confirm} /><Err k="confirm" /></label>
            </div>
            <label className="field"><span className="rmc-label">Current password</span>
              <input type="password" value={f.current} onChange={(e) => set('current', e.target.value)} autoComplete="current-password" aria-invalid={!!errors.current} />
              {errors.current ? <Err k="current" /> : <span className="hint">Needed to save any change.</span>}</label>
          </section>

          <section id="delete" className="danger-zone">
            <div>
              <h2 style={{ margin: 0, fontSize: 22, fontWeight: 700, color: 'var(--blade-text)' }}>Delete account</h2>
              <p className="hint" style={{ margin: '6px 0 0', maxWidth: 520 }}>This can't be undone. You'll be asked for your password.</p>
            </div>
            <button type="button" className="btn-danger" onClick={destroy}>Delete account</button>
          </section>

          <div className="sticky-bar">
            <Button variant="outline" to="/account">Cancel</Button>
            <Button type="submit" disabled={busy}>{busy ? 'Saving…' : 'Save changes'}</Button>
          </div>
        </form>
      </div>
    </main>
  );
}
