import { MessageCircle, Sprout } from 'lucide-react';

export default function SiteFooter({go,nav,onOpenChat}) {
  return <footer><div className="footer-top"><a className="brand light" onClick={()=>go('home')}><span className="brand-mark"><Sprout size={19}/></span><span>Aushadi <b>Veda</b><small>BOTANICAL WELLNESS</small></span></a><p>Curiosity, care and a little more connection<br/>to the plants around us.</p><button className="chat-pill" onClick={onOpenChat}><MessageCircle size={16}/> Ask Veda</button></div><div className="footer-links"><span>© 2025 Aushadi Veda</span><div>{nav.map(([label,key])=><button key={key} onClick={()=>go(key)}>{label}</button>)}<button onClick={()=>go('account')}>Account</button></div></div><p className="disclaimer">Educational information only. This site does not provide medical diagnosis or replace advice from a qualified healthcare professional.</p></footer>;
}
