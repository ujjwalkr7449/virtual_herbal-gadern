import { useState } from 'react';
import { ArrowRight } from 'lucide-react';

export default function Account({onAuth,session,onSignOut,go}) {
  const [mode,setMode]=useState('signup'),[role,setRole]=useState('buyer'),[error,setError]=useState(''),[ok,setOk]=useState('');
  async function submit(e){
    e.preventDefault();setError('');setOk('');
    const payload=Object.fromEntries(new FormData(e.currentTarget).entries());
    try {
      const r=await fetch(`/api/auth/${mode}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
      const d=await r.json();
      if(!r.ok)throw Error(d.detail||'Could not complete request.');
      onAuth(d);setOk(d.message||'Success');
    } catch(err) {
      setError(err.message==='Failed to fetch'?'Account service is unavailable. Start the FastAPI server and PostgreSQL, then try again.':err.message);
    }
  }
  if(session)return <div className="account-card"><div className="section-kicker">SIGNED IN · {session.user?.role==='seller'?'SELLER':'BUYER'}</div><h2 className="serif-heading">Welcome, {session.user?.first_name||'friend'}.</h2><p>Your account is ready. Personal notes and saved recipe notes can sync to your account.</p>{session.user?.role==='seller'&&<button className="primary account-seller-button" onClick={()=>go('seller')}>Open seller dashboard <ArrowRight size={15}/></button>}<button className="text-link" onClick={onSignOut}>Sign out</button></div>;
  return <div className="account-card"><div className="account-tabs"><button type="button" className={mode==='signup'?'selected':''} onClick={()=>setMode('signup')}>Create account</button><button type="button" className={mode==='login'?'selected':''} onClick={()=>setMode('login')}>Sign in</button></div><form onSubmit={submit}>{mode==='signup'&&<><label>First name<input name="first_name" required autoComplete="given-name"/></label><label>Last name<input name="last_name" required autoComplete="family-name"/></label></>}<label>{mode==='signup'?'Account type':'Sign in as'}<select name="role" value={role} onChange={e=>setRole(e.target.value)}><option value="buyer">Buyer / user</option><option value="seller">Seller / grower</option></select></label><label>Email address<input name="email" type="email" required autoComplete="email"/></label><label>Password<input name="password" type="password" minLength="8" required autoComplete={mode==='login'?'current-password':'new-password'}/></label>{mode==='signup'&&<p className="account-hint">Buyer and seller accounts are separate. Use a different email and password for each account.</p>}{error&&<p className="form-error" role="alert">{error}</p>}{ok&&<p className="form-success" role="status">{ok}</p>}<button className="primary" type="submit">{mode==='login'?'Sign in':'Create account'} <ArrowRight size={16}/></button></form></div>;
}
