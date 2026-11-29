import { FormEvent, ReactNode, useCallback, useEffect, useState } from "react";
import { Link, NavLink, Route, Routes } from "react-router-dom";
import { ChefHat, CircleAlert, CookingPot, Heart, History, LayoutDashboard, ListChecks, LoaderCircle, PackageOpen, Plus, Search, Sparkles, Trash2 } from "lucide-react";
import { api, errorMessage, PantryItem, Recipe, ShoppingList } from "./api";
import GeneratorPage from "./GeneratorPage";
import "./workflow.css";

type Dashboard = { recipe_count: number; pantry_item_count: number; favorite_count: number; expiring_soon_count: number; dataset_available: boolean };
function App() {
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [notice, setNotice] = useState("");
  const refresh = useCallback(async () => {
    try { setDashboard((await api.get<Dashboard>("/dashboard")).data); }
    catch (e) { setNotice(errorMessage(e)); }
  }, []);
  useEffect(() => { void refresh(); }, [refresh]);
  const nav = [
    { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
    { to: "/recipes", label: "Discover recipes", icon: CookingPot },
    { to: "/generate", label: "AI recipe maker", icon: Sparkles },
    { to: "/pantry", label: "My pantry", icon: PackageOpen },
    { to: "/shopping", label: "Shopping list", icon: ListChecks },
    { to: "/favorites", label: "Favorites", icon: Heart },
    { to: "/history", label: "Cooking history", icon: History },
  ];
  return <div className="shell">
    <aside className="sidebar">
      <Link to="/" className="brand"><span className="brand-icon"><ChefHat size={20}/></span><span>pantry<span className="brand-light">pilot</span><small>COOK WITH WHAT YOU HAVE</small></span></Link>
      <p className="nav-caption">WORKSPACE</p>
      <nav>{nav.map(({to,label,icon:Icon,end}) => <NavLink key={to} to={to} end={end} className={({isActive}) => `nav-link ${isActive?"active":""}`}><Icon size={18}/>{label}</NavLink>)}</nav>
      <div className="sidebar-note"><div className="note-icon"><ChefHat size={17}/></div><b>Your kitchen, in sync.</b><span>Find something delicious in what you already have.</span></div>
      <div className="profile"><div className="avatar">P</div><div><b>Home kitchen</b><small>Local workspace</small></div></div>
    </aside>
    <main className="main">
      <header className="topbar"><span className="eyebrow">YOUR PERSONAL KITCHEN ASSISTANT</span><span className="local-badge"><i/> LOCAL DATABASE</span></header>
      {notice && <div role="alert" className="alert"><CircleAlert size={17}/>{notice}<button onClick={()=>setNotice("")} aria-label="Dismiss">×</button></div>}
      <Routes>
        <Route path="/" element={<DashboardPage data={dashboard}/>}/>
        <Route path="/recipes" element={<RecipesPage refresh={refresh}/>}/>
        <Route path="/generate" element={<GeneratorPage/>}/>
        <Route path="/pantry" element={<PantryPage refresh={refresh}/>}/>
        <Route path="/shopping" element={<ShoppingPage/>}/>
        <Route path="/favorites" element={<FavoritesPage/>}/>
        <Route path="/history" element={<HistoryPage/>}/>
        <Route path="*" element={<DashboardPage data={dashboard}/>}/>
      </Routes>
      <footer>PantryPilot · Your data stays on this device</footer>
    </main>
  </div>;
}

function PageTitle({eyebrow,title,subtitle,action}:{eyebrow:string;title:string;subtitle:string;action?:ReactNode}) {
  return <div className="page-title"><div><p className="eyebrow">{eyebrow}</p><h1>{title}</h1><p className="subtitle">{subtitle}</p></div>{action}</div>;
}
function DashboardPage({data}:{data:Dashboard|null}) {
  return <section><PageTitle eyebrow="YOUR KITCHEN, AT A GLANCE" title="Good things start here." subtitle="A little inspiration from what's already in your kitchen." action={<Link className="button primary" to="/recipes"><Search size={16}/> Find a recipe</Link>}/>
    <div className="metric-grid">
      <Metric label="Recipes to explore" value={data?.recipe_count} icon={<CookingPot/>} accent="mint"/>
      <Metric label="In your pantry" value={data?.pantry_item_count} icon={<PackageOpen/>} accent="peach"/>
      <Metric label="Saved favorites" value={data?.favorite_count} icon={<Heart/>} accent="lavender"/>
      <Metric label="Expiring soon" value={data?.expiring_soon_count} icon={<CircleAlert/>} accent="yellow"/>
    </div>
    {!data?.dataset_available && <div className="empty-panel"><div className="empty-icon"><ChefHat/></div><h2>Your recipe library is ready when you are.</h2><p>Import a RecipeNLG-compatible CSV dataset to discover recipes. No sample content is presented as real data.</p><Link className="button dark" to="/recipes">Explore library <span>→</span></Link></div>}
    <div className="section-heading"><div><p className="eyebrow">QUICK START</p><h2>Make your kitchen work for you</h2></div></div>
    <div className="quick-grid">
      <Link to="/pantry" className="quick-card"><span className="quick-icon mint"><PackageOpen/></span><b>Update your pantry</b><span>Add ingredients and keep expiry dates in view.</span><strong>Manage pantry →</strong></Link>
      <Link to="/recipes" className="quick-card"><span className="quick-icon peach"><Search/></span><b>Find your next meal</b><span>Search your imported recipe collection.</span><strong>Browse recipes →</strong></Link>
      <Link to="/shopping" className="quick-card"><span className="quick-icon lavender"><ListChecks/></span><b>Plan a shopping trip</b><span>Turn recipe ingredients into a list, less what's at home.</span><strong>View lists →</strong></Link>
    </div>
  </section>;
}
function Metric({label,value,icon,accent}:{label:string;value:number|undefined;icon:ReactNode;accent:string}) {
  return <div className="metric"><span className={`metric-icon ${accent}`}>{icon}</span><span className="metric-value">{value===undefined?<LoaderCircle className="spin"/>:value}</span><span className="metric-label">{label}</span></div>;
}
function RecipesPage({refresh}:{refresh:()=>void}) {
  const [rows,setRows]=useState<Recipe[]>([]), [q,setQ]=useState(""), [loading,setLoading]=useState(false), [error,setError]=useState(""), [pantryRank,setPantryRank]=useState(false);
  const [servings,setServings]=useState<Record<number,number>>({});
  const search=useCallback(async()=>{setLoading(true);setError("");try{setRows((await api.get<Recipe[]>("/recipes",{params:{q,limit:30,pantry_rank:pantryRank}})).data);}catch(e){setError(errorMessage(e));}finally{setLoading(false);}},[q,pantryRank]);
  useEffect(()=>{void search();},[search]);
  async function favorite(id:number){try{await api.put(`/favorites/${id}`);setError("Recipe saved to favorites.");}catch(e){setError(errorMessage(e));}}
  async function recordView(id:number){try{await api.get(`/recipes/${id}`);}catch(e){setError(errorMessage(e));}}
  async function makeList(id:number){try{await api.post("/shopping-lists/from-recipes",[id]);setError("Shopping list created with pantry quantities subtracted.");refresh();}catch(e){setError(errorMessage(e));}}
  return <section><PageTitle eyebrow="THE RECIPE LIBRARY" title="What's cooking?" subtitle="Find recipes in your imported collection, then scale and plan."/>
    <div className="search-row"><div className="searchbox"><Search size={17}/><input value={q} onChange={e=>setQ(e.target.value)} onKeyDown={e=>e.key==="Enter"&&void search()} placeholder="Search titles or ingredients…"/><button onClick={()=>void search()}>Search</button></div><label className="check-label"><input type="checkbox" checked={pantryRank} onChange={e=>setPantryRank(e.target.checked)}/> Match my pantry first</label></div>
    {error&&<p role="status" className="inline-notice">{error}</p>}
    {loading?<div className="loading"><LoaderCircle className="spin"/> Searching your local library…</div>:rows.length===0?<div className="empty-panel small"><div className="empty-icon"><CookingPot/></div><h2>No recipes found</h2><p>Your collection may be empty, or there are no title matches. Import a local CSV dataset to get started.</p></div>:
      <div className="recipe-grid">{rows.map(recipe=><article className="recipe-card" key={recipe.id}><div className="recipe-visual"><span>{recipe.is_sample?"SAMPLE":recipe.cuisine||"RECIPE"}</span><button aria-label={`Save ${recipe.title}`} onClick={()=>void favorite(recipe.id)}><Heart size={17}/></button><CookingPot size={44}/></div><div className="recipe-body"><div className="recipe-meta">{recipe.prep_minutes?`${recipe.prep_minutes} MIN`:"TIME UNKNOWN"} <i/> {recipe.servings} SERVINGS</div><h3>{recipe.title}</h3><p className="ingredient-preview">{recipe.ingredients.slice(0,4).map(x=>x.name).join(" · ")||"Ingredients not listed"}{recipe.ingredients.length>4?" …":""}</p>
      <details className="details" onToggle={(event)=>{if(event.currentTarget.open)void recordView(recipe.id);}}><summary>Ingredients & steps</summary><ul>{recipe.ingredients.map((i,n)=><li key={n}>{i.quantity??"—"} {i.unit} {i.name}</li>)}</ul>{recipe.instructions.length?<ol>{recipe.instructions.map((s,n)=><li key={n}>{s}</li>)}</ol>:<p>Instructions not supplied in dataset.</p>}
      <label>Scale servings <input aria-label="Target servings" type="number" min="1" max="100" value={servings[recipe.id]??recipe.servings} onChange={e=>setServings({...servings,[recipe.id]:Number(e.target.value)})}/></label>
      <ScaledIngredients recipeId={recipe.id} servings={servings[recipe.id]??recipe.servings}/></details>
      <button className="button outline full" onClick={()=>void makeList(recipe.id)}><Plus size={15}/> Add missing ingredients to list</button></div></article>)}</div>}
  </section>;
}
function ScaledIngredients({recipeId,servings}:{recipeId:number;servings:number}) {
  const [data,setData]=useState<{ingredients:{name:string;quantity:number|null;unit:string}[]}|null>(null),[error,setError]=useState("");
  useEffect(()=>{let active=true;setData(null);setError("");void api.get(`/recipes/${recipeId}/scale`,{params:{servings}}).then(r=>{if(active)setData(r.data);}).catch(e=>{if(active){setData(null);setError(errorMessage(e));}});return()=>{active=false;};},[recipeId,servings]);
  return error?<p role="alert" className="inline-notice">{error}</p>:data?<ul className="scaled-list">{data.ingredients.map((i,n)=><li key={n}>{i.quantity??"—"} {i.unit} {i.name}</li>)}</ul>:<p className="loading">Loading scaled quantities…</p>;
}
function PantryPage({refresh}:{refresh:()=>void}) {
  const [items,setItems]=useState<PantryItem[]>([]),[error,setError]=useState(""),[query,setQuery]=useState("");
  const [form,setForm]=useState({name:"",quantity:"1",unit:"item",category:"Other",expires_on:""});
  const [editingId,setEditingId]=useState<number|null>(null);
  const load=useCallback(async()=>{try{setItems((await api.get<PantryItem[]>("/pantry",{params:{q:query}})).data);setError("");}catch(e){setError(errorMessage(e));}},[query]);
  useEffect(()=>{void load();},[load]);
  function resetForm(){setEditingId(null);setForm({name:"",quantity:"1",unit:"item",category:"Other",expires_on:""});}
  function edit(item:PantryItem){setEditingId(item.id);setForm({name:item.name,quantity:String(item.quantity),unit:item.unit,category:item.category,expires_on:item.expires_on||""});}
  async function save(e:FormEvent){e.preventDefault();const payload={...form,quantity:Number(form.quantity),expires_on:form.expires_on||null};try{if(editingId===null)await api.post("/pantry",payload);else await api.patch(`/pantry/${editingId}`,payload);resetForm();await load();refresh();}catch(e){setError(errorMessage(e));}}
  async function remove(id:number){try{await api.delete(`/pantry/${id}`);await load();refresh();}catch(e){setError(errorMessage(e));}}
  return <section><PageTitle eyebrow="YOUR INGREDIENTS" title="The pantry" subtitle="Keep track of what you have, and what's best used soon."/>
    {error&&<p role="status" className="inline-notice">{error}</p>}
    <div className="pantry-layout"><form className="panel add-form" onSubmit={save}><h2><Plus size={18}/> {editingId===null?"Add an ingredient":"Edit pantry ingredient"}</h2><label>Ingredient name<input required value={form.name} onChange={e=>setForm({...form,name:e.target.value})} placeholder="e.g. chickpeas"/></label><div className="form-pair"><label>Quantity<input required type="number" min="0" step="any" value={form.quantity} onChange={e=>setForm({...form,quantity:e.target.value})}/></label><label>Unit<input value={form.unit} onChange={e=>setForm({...form,unit:e.target.value})} placeholder="item, g, cup…"/></label></div><div className="form-pair"><label>Category<select value={form.category} onChange={e=>setForm({...form,category:e.target.value})}>{["Other","Produce","Dairy","Pantry","Meat","Frozen","Bakery"].map(x=><option key={x}>{x}</option>)}</select></label><label>Best before<input type="date" value={form.expires_on} onChange={e=>setForm({...form,expires_on:e.target.value})}/></label></div><button className="button primary full"><Plus size={15}/>{editingId===null?"Add to pantry":"Save changes"}</button>{editingId!==null&&<button type="button" className="button outline full" onClick={resetForm}>Cancel editing</button>}</form>
    <div className="panel pantry-table"><div className="table-heading"><div><h2>Your ingredients <span className="count-pill">{items.length}</span></h2><p>Quantities are matched only across compatible units.</p></div><div className="mini-search"><Search size={15}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Filter pantry"/></div></div>
    {items.length===0?<div className="empty-inline"><PackageOpen/><b>Your pantry is empty</b><span>Add ingredients to see them here.</span></div>:<div className="item-list">{items.map(item=><div className="pantry-row" key={item.id}><span className="food-dot">{item.name.slice(0,1).toUpperCase()}</span><div className="pantry-name"><b>{item.name}</b><small>{item.category}{item.expires_on?` · Best before ${item.expires_on}`:""}</small></div><b className="qty">{item.quantity} {item.unit}</b><button className="icon-button" onClick={()=>edit(item)} aria-label={`Edit ${item.name}`}>Edit</button><button className="icon-button danger" onClick={()=>void remove(item.id)} aria-label={`Remove ${item.name}`}><Trash2 size={16}/></button></div>)}</div>}</div></div>
  </section>;
}
function ShoppingPage() {
  const [lists,setLists]=useState<ShoppingList[]>([]),[recipes,setRecipes]=useState<Recipe[]>([]),[selected,setSelected]=useState<number[]>([]),[error,setError]=useState("");
  const [itemForms,setItemForms]=useState<Record<number,{name:string;quantity:string;unit:string}>>({});
  const load=useCallback(async()=>{try{const [l,r]=await Promise.all([api.get<ShoppingList[]>("/shopping-lists"),api.get<Recipe[]>("/recipes",{params:{limit:100}})]);setLists(l.data);setRecipes(r.data);}catch(e){setError(errorMessage(e));}},[]);
  useEffect(()=>{void load();},[load]);
  async function create(){if(!selected.length){setError("Choose at least one recipe first.");return;}try{await api.post("/shopping-lists/from-recipes",selected);setSelected([]);setError("");await load();}catch(e){setError(errorMessage(e));}}
  async function check(id:number,checked:boolean){try{await api.patch(`/shopping-items/${id}`,null,{params:{checked}});await load();}catch(e){setError(errorMessage(e));}}
  async function addItem(event:FormEvent,listId:number){event.preventDefault();const form=itemForms[listId]||{name:"",quantity:"1",unit:"item"};try{await api.post(`/shopping-lists/${listId}/items`,{...form,quantity:Number(form.quantity)});setItemForms({...itemForms,[listId]:{name:"",quantity:"1",unit:"item"}});setError("");await load();}catch(e){setError(errorMessage(e));}}
  async function removeItem(itemId:number){try{await api.delete(`/shopping-items/${itemId}`);setError("");await load();}catch(e){setError(errorMessage(e));}}
  async function exportList(id:number){try{const response=await api.get(`/shopping-lists/${id}/export`,{responseType:"blob"});const url=URL.createObjectURL(response.data);const link=document.createElement("a");link.href=url;link.download=`shopping-list-${id}.csv`;link.click();URL.revokeObjectURL(url);}catch(e){setError(errorMessage(e));}}
  return <section><PageTitle eyebrow="SHOPPING, SIMPLIFIED" title="Your shopping list" subtitle="Build a list from recipes; pantry quantities are subtracted where units match."/>
    {error&&<p role="status" className="inline-notice">{error}</p>}
    <div className="panel create-list"><div><h2>Build from recipes</h2><p>Select recipes and we’ll add the ingredients you’re missing.</p></div><div className="recipe-select">{recipes.map(r=><label key={r.id}><input type="checkbox" checked={selected.includes(r.id)} onChange={e=>setSelected(e.target.checked?[...selected,r.id]:selected.filter(id=>id!==r.id))}/>{r.title}</label>)}{!recipes.length&&<span>No imported recipes yet. Import a dataset first.</span>}</div><button className="button primary" onClick={()=>void create()}><Plus size={15}/> Create list</button></div>
    {!lists.length?<div className="empty-panel small"><div className="empty-icon"><ListChecks/></div><h2>No lists yet</h2><p>Create a list from one or more recipes once your collection is imported.</p></div>:lists.map(list=><div className="panel shopping-list" key={list.id}><div className="list-heading"><div><p className="eyebrow">SAVED LIST</p><h2>{list.name}</h2><span>{list.items.length} ingredients · estimates unavailable unless locally configured</span></div><button className="button outline" onClick={()=>void exportList(list.id)}>Export CSV ↓</button></div>
      {list.items.length===0?<p className="empty-inline">No items in this list yet.</p>:list.items.map(item=><div className={`shopping-row ${item.checked?"checked":""}`} key={item.id}><label><input type="checkbox" checked={item.checked} onChange={e=>void check(item.id,e.target.checked)}/><span className="shopping-name">{item.name}</span></label><span>{item.quantity} {item.unit}</span><span>{item.estimated_cost===null?"—":`₹${item.estimated_cost.toFixed(2)} est.`}</span><button className="icon-button danger" aria-label={`Remove ${item.name}`} onClick={()=>void removeItem(item.id)}><Trash2 size={16}/></button></div>)}
      <form className="manual-shopping-item" onSubmit={event=>void addItem(event,list.id)}><label>Item<input required maxLength={200} value={(itemForms[list.id]||{name:"",quantity:"1",unit:"item"}).name} onChange={event=>setItemForms({...itemForms,[list.id]:{...(itemForms[list.id]||{name:"",quantity:"1",unit:"item"}),name:event.target.value}})}/></label><label>Quantity<input required type="number" min="0" step="any" value={(itemForms[list.id]||{name:"",quantity:"1",unit:"item"}).quantity} onChange={event=>setItemForms({...itemForms,[list.id]:{...(itemForms[list.id]||{name:"",quantity:"1",unit:"item"}),quantity:event.target.value}})}/></label><label>Unit<input required maxLength={40} value={(itemForms[list.id]||{name:"",quantity:"1",unit:"item"}).unit} onChange={event=>setItemForms({...itemForms,[list.id]:{...(itemForms[list.id]||{name:"",quantity:"1",unit:"item"}),unit:event.target.value}})}/></label><button className="button outline">Add item</button></form></div>)}
  </section>;
}
function FavoritesPage(){
  const [items,setItems]=useState<Recipe[]>([]),[error,setError]=useState("");
  const load=useCallback(()=>api.get<Recipe[]>("/favorites").then(r=>setItems(r.data)).catch(e=>setError(errorMessage(e))),[]);
  useEffect(()=>{void load();},[load]);
  async function remove(id:number){try{await api.delete(`/favorites/${id}`);await load();}catch(e){setError(errorMessage(e));}}
  return <section><PageTitle eyebrow="YOUR COLLECTION" title="Favorites" subtitle="Recipes you've saved for another day."/>{error&&<p role="status" className="inline-notice">{error}</p>}
    {!items.length?<div className="empty-panel small"><div className="empty-icon"><Heart/></div><h2>No saved recipes yet</h2><p>Tap the heart on a recipe to keep it close.</p><Link to="/recipes" className="button dark">Explore recipes →</Link></div>:<div className="recipe-grid">{items.map(r=><article className="recipe-card" key={r.id}><div className="recipe-visual"><span>{r.cuisine||"RECIPE"}</span><CookingPot size={42}/></div><div className="recipe-body"><h3>{r.title}</h3><p>{r.ingredients.length} ingredients · {r.servings} servings</p><button className="button outline full" onClick={()=>void remove(r.id)}><Heart size={15}/> Remove favorite</button></div></article>)}</div>}
  </section>;
}
function HistoryPage(){
  const [items,setItems]=useState<Recipe[]>([]),[error,setError]=useState("");
  const load=useCallback(()=>api.get<Recipe[]>("/history").then(r=>setItems(r.data)).catch(e=>setError(errorMessage(e))),[]);
  useEffect(()=>{void load();},[load]);
  return <section><PageTitle eyebrow="RECENTLY EXPLORED" title="Cooking history" subtitle="Recipes you've opened recently, including generated ideas."/>{error&&<p role="alert" className="inline-notice">{error}</p>}
    {!items.length?<div className="empty-panel small"><div className="empty-icon"><History/></div><h2>No cooking history yet</h2><p>Open a recipe or generate a new idea to start your history.</p><Link to="/recipes" className="button dark">Discover recipes →</Link></div>:<div className="recipe-grid">{items.map(r=><article className="recipe-card" key={r.id}><div className="recipe-visual"><span>{r.cuisine||"RECIPE"}</span><CookingPot size={42}/></div><div className="recipe-body"><h3>{r.title}</h3><p>{r.ingredients.length} ingredients · {r.servings} servings</p><Link className="button outline full" to="/recipes">Browse recipe</Link></div></article>)}</div>}
  </section>;
}
export default App;
