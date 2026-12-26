import React, {useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';

async function request(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'მოთხოვნა ვერ შესრულდა. სცადე ხელახლა.');
  return data;
}

function App() {
  const [doc,setDoc]=useState(null), [question,setQuestion]=useState('');
  const [history,setHistory]=useState([]), [busy,setBusy]=useState(false), [error,setError]=useState('');
  const input=useRef(null);
  const [status,setStatus]=useState({semantic_ready:false,generation_configured:false});
  const [mode,setMode]=useState('keyword'), [generate,setGenerate]=useState(false);
  useEffect(()=>{request('/api/status').then(s=>{setStatus(s);if(s.semantic_ready)setMode('semantic');}).catch(()=>setError('სერვერთან კავშირი ვერ დამყარდა.'));},[]);
  async function upload(file) {
    if(!file || busy) return;
    setError('');
    if(file.size>10*1024*1024){setError('ფაილი 10 MB-ზე ნაკლები უნდა იყოს.');return;}
    setBusy(true);
    try {
      const data=new FormData();data.append('file',file);
      const next=await request('/api/documents',{method:'POST',body:data});
      if(doc) await request(`/api/documents/${doc.id}`,{method:'DELETE'}).catch(()=>{});
      setDoc(next);setHistory([]);setQuestion('');
    } catch(e){setError(e.message);} finally {setBusy(false);if(input.current) input.current.value='';}
  }
  async function demo(){await upload(new File(['სასწავლო ბიბლიოთეკის წესები\n\nბიბლიოთეკა მუშაობს ორშაბათიდან პარასკევის ჩათვლით, 09:00-დან 18:00-მდე.\nწიგნის გატანა შესაძლებელია 14 დღით. ვადის გაგრძელება ერთხელ, დამატებით 7 დღით არის შესაძლებელი.\nრეგისტრაციისთვის საჭიროა სტუდენტური ბარათი.\nეს არის გამოგონილი სასწავლო დოკუმენტი.'], 'ბიბლიოთეკა.txt',{type:'text/plain'}));}
  async function ask(e){
    e.preventDefault();if(!doc||!question.trim()||busy)return;
    const q=question.trim();setBusy(true);setError('');
    try{const answer=await request('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({document_id:doc.id,question:q,mode,generate_answer:generate})});setHistory(h=>[...h,{question:q,...answer}]);setQuestion('');}
    catch(e){setError(e.message);}finally{setBusy(false);}
  }
  async function reset(){setBusy(true);setError('');try{await request(`/api/documents/${doc.id}`,{method:'DELETE'});setDoc(null);setHistory([]);}catch(e){setError(e.message);}finally{setBusy(false);}}
  return <div className="app">
    <aside><a className="brand" href="/">s<span>◈</span>urce<span className="dot">.</span></a><p className="eyebrow">DOCUMENT WORKSPACE</p>
      <div className="nav">▤ <span>შენი დოკუმენტები</span><b>{doc?1:0}</b></div>
      <div className="upload" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();upload(e.dataTransfer.files[0]);}}>
        <div className="upload-icon">↥</div><h3>დაამატე დოკუმენტი</h3><p>ჩააგდე ფაილი აქ ან აირჩიე კომპიუტერიდან</p>
        <input ref={input} id="file" type="file" accept=".pdf,.txt" onChange={e=>upload(e.target.files[0])} disabled={busy}/>
        <button className="secondary" disabled={busy} onClick={()=>input.current.click()}>ფაილის არჩევა</button><small>PDF ან TXT · მაქს. 10 MB</small>
      </div>
      {doc&&<div className="document"><span>▤</span><div><strong>{doc.name}</strong><small>{doc.pages} გვერდი · {doc.chunks} ფრაგმენტი</small></div><button aria-label="დოკუმენტის წაშლა" disabled={busy} onClick={reset}>×</button></div>}
      <div className="privacy"><span>◉ ლოკალური დამუშავება</span><p>ფაილები გარე AI სერვისში არ იგზავნება. ტექსტი ინახება სერვერის მეხსიერებაში სესიის განმავლობაში.</p></div>
    </aside>
    <main><header><span>სამუშაო სივრცე <i>/</i> დოკუმენტის ასისტენტი</span><span className="badge">სასწავლო პროექტი · v0.2</span></header>
      <section className="content"><div className="intro"><p className="eyebrow">პასუხი იწყება წყაროთი</p><h1>შენი დოკუმენტი.<br/><em>მეტი სიცხადე.</em></h1><p>იპოვე შესაბამისი ამონარიდები და გადაამოწმე ინფორმაცია უშუალოდ წყაროში.</p></div>
      <div className="mode"><span>⌕</span><div><strong>{mode==='semantic'?'მნიშვნელობით ძებნა':'საკვანძო სიტყვებით ძებნა'}</strong><p>{mode==='semantic'?'ლოკალური მრავალენოვანი მოდელი პოულობს მსგავს აზრს. შედეგი გადაამოწმე წყაროში.':'ზუსტი სიტყვების დამთხვევა — სწრაფი საწყისი მეთოდი.'}</p></div></div>
      <div className="controls"><label>ძებნის მეთოდი <select aria-label="ძებნის მეთოდი" value={mode} disabled={busy} onChange={e=>setMode(e.target.value)}><option value="keyword">სიტყვებით</option><option value="semantic" disabled={!status.semantic_ready}>მნიშვნელობით {!status.semantic_ready?'(მოდელი არ არის მზად)':''}</option></select></label><label><input type="checkbox" checked={generate} disabled={busy||!status.generation_configured} onChange={e=>setGenerate(e.target.checked)}/> AI პასუხი წყაროებით</label></div>
      {!status.generation_configured&&<p className="hint">გენერაციული პასუხი გამორთულია — Ollama მოდელი არ არის გამართული. ძებნა დამოუკიდებლად მუშაობს.</p>}
      {!doc&&<div className="empty"><div className="sheet">≡</div><h2>რით დავიწყოთ?</h2><p>ატვირთე ტექსტური დოკუმენტი ან სცადე გამოგონილი ბიბლიოთეკის წესები.</p><button className="secondary" disabled={busy} onClick={demo}>სცადე მაგალითი ↗</button></div>}
      {doc&&!history.length&&<div className="ready"><h2>დოკუმენტი მზადაა</h2><p>შეიყვანე კითხვა. პირველ სემანტიკურ ძებნას შეიძლება მეტი დრო დასჭირდეს — მოდელი დოკუმენტს ამუშავებს.</p>{doc.name==='ბიბლიოთეკა.txt'&&<div className="suggestions">{['რამდენ ხანს შემიძლია წიგნის დატოვება?','როდის იკეტება ბიბლიოთეკა?','როგორ დავრეგისტრირდე?'].map(q=><button key={q} disabled={busy} onClick={()=>setQuestion(q)}>{q} ↗</button>)}</div>}</div>}
      <div className="answers" aria-live="polite">{history.map((item,i)=><article key={i}><div className="question">{item.question}</div><small>{item.mode==='semantic'?'მნიშვნელობით ძებნა':'სიტყვებით ძებნა'}</small>{item.answer&&<div className="generated"><h3>AI პასუხი</h3><p>{item.answer}</p><small>წყაროები: {item.citations.map(id=>`[${id}]`).join(' ')} · AI პასუხიც საჭიროებს გადამოწმებას.</small></div>}{item.abstained&&<p>AI მოდელმა წყაროებში საკმარისი პასუხი ვერ იპოვა.</p>}{item.warning&&<p className="error">{item.warning}</p>}<h3>{item.found?'შესაბამისი ამონარიდები':'შედეგი ვერ მოიძებნა'}</h3><p>{item.message}</p>{item.sources.map((s,j)=><blockquote key={j}><div className="source-label">[{j+1}] {doc.name} <span>გვერდი {s.page}</span></div><p>{s.text}</p>{s.similarity!==undefined&&<small>მსგავსება: {s.similarity.toFixed(3)} — ეს სანდოობის ალბათობა არ არის.</small>}</blockquote>)}</article>)}</div>
      {error&&<div className="error" role="alert">{error}</div>}
      <form onSubmit={ask}><label htmlFor="question">შეკითხვა დოკუმენტზე</label><div className="composer"><input id="question" value={question} maxLength={1000} onChange={e=>setQuestion(e.target.value)} disabled={!doc||busy} placeholder={doc?'მაგალითად: წიგნის გატანა':'ჯერ დაამატე დოკუმენტი…'}/><button disabled={!doc||busy||!question.trim()} aria-label="ძიება">{busy?'…':'↑'}</button></div><small>{busy?'მუშავდება…':'პასუხის სისწორე ყოველთვის გადაამოწმე ნაჩვენებ წყაროში.'}</small></form>
      </section><footer>BUILT TO LEARN. DESIGNED TO VERIFY.<span>React + Python</span></footer>
    </main>
  </div>;
}
createRoot(document.getElementById('root')).render(<App/>);
