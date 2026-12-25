import { ArrowRight, Search } from 'lucide-react';

export default function PlantsPage({plants,query,setQuery,openPlant}) {
  const shown=plants.filter(p=>(p.name+' '+p.type+' '+p.benefit).toLowerCase().includes(query.toLowerCase()));
  return <main className="inner-page"><div className="page-heading"><div className="section-kicker">THE BOTANICAL NOTEBOOK</div><h1>Meet your <em>plant allies.</em></h1><p>Explore the parts, traditions and everyday uses of familiar medicinal plants.</p></div><label className="search"><Search size={18}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search plants, types, or uses…"/></label><div className="plant-grid">{shown.map(p=><article className="plant-card" key={p.name}><div className="plant-image"><img src={p.img} alt={p.name}/><span>{p.tag}</span></div><div className="plant-info"><div className="plant-type">{p.type} <i/> {p.latin}</div><h2>{p.name}</h2><p>{p.benefit}</p><button onClick={()=>openPlant(p)}>Full plant profile<ArrowRight size={15}/></button></div></article>)}</div>{shown.length===0&&<p className="empty">No plants match that search. Try a different word.</p>}</main>;
}
