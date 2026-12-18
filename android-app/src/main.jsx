import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { createWorker } from 'tesseract.js';
import * as pdfjsLib from 'pdfjs-dist';
import pdfWorker from 'pdfjs-dist/build/pdf.worker.min.mjs?url';
import './style.css';

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorker;
const STORAGE_KEY = 'iranian-ocr-history-v1';

function App() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState('');
  const [text, setText] = useState('');
  const [status, setStatus] = useState('');
  const [progress, setProgress] = useState(0);
  const [busy, setBusy] = useState(false);
  const [language, setLanguage] = useState('fas+eng');
  const [history, setHistory] = useState(() => {
    try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]'); } catch { return []; }
  });

  useEffect(() => { localStorage.setItem(STORAGE_KEY, JSON.stringify(history)); }, [history]);
  useEffect(() => () => { if (preview.startsWith('blob:')) URL.revokeObjectURL(preview); }, [preview]);

  const acceptFile = (f) => {
    if (!f) return;
    const allowed = ['image/png','image/jpeg','image/webp','image/bmp','image/tiff','application/pdf'];
    if (!allowed.includes(f.type) && !/\.(png|jpe?g|webp|bmp|tiff?|pdf)$/i.test(f.name)) {
      setStatus('فرمت فایل پشتیبانی نمی‌شود. تصویر یا PDF انتخاب کنید.'); return;
    }
    setFile(f); setText(''); setProgress(0); setStatus('فایل آماده پردازش است.');
    setPreview(f.type === 'application/pdf' || f.name.toLowerCase().endsWith('.pdf') ? '' : URL.createObjectURL(f));
  };

  async function fileToImages(f) {
    if (f.type !== 'application/pdf' && !f.name.toLowerCase().endsWith('.pdf')) return [f];
    const data = new Uint8Array(await f.arrayBuffer());
    const pdf = await pdfjsLib.getDocument({ data }).promise;
    const pages = [];
    for (let n = 1; n <= pdf.numPages; n++) {
      setStatus(`در حال آماده‌سازی صفحه ${n} از ${pdf.numPages} ...`);
      const page = await pdf.getPage(n);
      const viewport = page.getViewport({ scale: 2 });
      const canvas = document.createElement('canvas');
      canvas.width = viewport.width; canvas.height = viewport.height;
      await page.render({ canvasContext: canvas.getContext('2d'), viewport }).promise;
      pages.push(await new Promise(resolve => canvas.toBlob(resolve, 'image/png')));
    }
    return pages;
  }

  async function runOcr() {
    if (!file || busy) return;
    setBusy(true); setText(''); setProgress(0);
    let worker;
    try {
      const images = await fileToImages(file);
      worker = await createWorker(language, 1, { logger: m => {
        if (m.status === 'recognizing text') setProgress(Math.round(m.progress * 100));
        if (m.status) setStatus(m.status === 'recognizing text' ? 'در حال تشخیص متن...' : 'در حال راه‌اندازی موتور OCR...');
      }});
      let result = '';
      for (let i = 0; i < images.length; i++) {
        setStatus(images.length > 1 ? `در حال خواندن صفحه ${i+1} از ${images.length} ...` : 'در حال خواندن متن...');
        const { data } = await worker.recognize(images[i]);
        result += (images.length > 1 ? `\n--- صفحه ${i+1} ---\n` : '') + data.text;
        setText(result);
      }
      const cleaned = result.trim();
      const entry = { id: Date.now(), name: file.name, date: new Date().toISOString(), text: cleaned };
      setHistory(old => [entry, ...old].slice(0, 100));
      setText(cleaned); setProgress(100); setStatus('استخراج متن با موفقیت انجام شد.');
    } catch (err) {
      console.error(err); setStatus('خطا در پردازش فایل. اتصال اینترنت و فرمت فایل را بررسی کنید.');
    } finally {
      if (worker) await worker.terminate();
      setBusy(false);
    }
  }

  function downloadText(value = text, name = file?.name || 'ocr-result') {
    const blob = new Blob([value], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob); const a = document.createElement('a');
    a.href = url; a.download = `${name.replace(/\.[^.]+$/, '')}.txt`; a.click(); URL.revokeObjectURL(url);
  }
  function copyText(value = text) { navigator.clipboard?.writeText(value).then(() => setStatus('متن کپی شد.')).catch(() => setStatus('کپی خودکار ممکن نیست؛ متن را دستی انتخاب کنید.')); }
  function loadEntry(item) { setFile(null); setPreview(''); setText(item.text); setStatus(`متن ذخیره‌شده از «${item.name}» نمایش داده شد.`); }
  function removeEntry(id) { setHistory(old => old.filter(x => x.id !== id)); }

  return <main className="shell">
    <header className="top"><div className="logo">ع</div><div><h1>ایران OCR</h1><p>استخراج متن فارسی و انگلیسی از تصویر و PDF</p></div><span className="tag">نسخه آزمایشی</span></header>
    <section className="intro"><div><span className="eyebrow">ابزار تشخیص متن</span><h2>تصویر یا PDF را به متن تبدیل کنید</h2><p>فایل خود را انتخاب کنید، زبان تشخیص را مشخص کنید و متن استخراج‌شده را ذخیره کنید.</p></div><div className="big-icon">文</div></section>
    <div className="columns">
      <section className="panel work">
        <h3>۱. انتخاب فایل</h3>
        <label className="drop" htmlFor="file"><span className="upload">↑</span><b>برای انتخاب فایل کلیک کنید</b><small>PNG، JPG، WEBP یا PDF</small><input id="file" type="file" accept="image/*,application/pdf,.pdf" onChange={e => acceptFile(e.target.files?.[0])}/></label>
        {file && <div className="fileline"><span>📄</span><div><b>{file.name}</b><small>{(file.size/1024/1024).toFixed(2)} مگابایت</small></div><button className="quiet" onClick={() => {setFile(null);setPreview('');setText('');setStatus('');}}>حذف</button></div>}
        {preview && <img className="preview" src={preview} alt="پیش‌نمایش فایل انتخاب‌شده"/>}
        <label className="field-label" htmlFor="lang">زبان تشخیص متن</label>
        <select id="lang" value={language} onChange={e => setLanguage(e.target.value)} disabled={busy}><option value="fas+eng">فارسی + انگلیسی</option><option value="fas">فقط فارسی</option><option value="eng">فقط انگلیسی</option><option value="ara+eng">عربی + انگلیسی</option></select>
        <button className="primary" disabled={!file || busy} onClick={runOcr}>{busy ? 'در حال پردازش...' : 'شروع استخراج متن'}</button>
        {(busy || progress > 0) && <div className="progress-wrap"><div className="progress"><span style={{width:`${progress}%`}}/></div><small>{progress}٪</small></div>}
        <p className="status" aria-live="polite">{status || 'فایل‌ها در مرورگر شما پردازش می‌شوند؛ برای بارگذاری زبان OCR به اینترنت نیاز است.'}</p>
      </section>
      <section className="panel output">
        <div className="section-head"><h3>۲. متن استخراج‌شده</h3><div className="actions"><button className="secondary" disabled={!text} onClick={() => copyText()}>کپی</button><button className="secondary" disabled={!text} onClick={() => downloadText()}>دانلود TXT</button></div></div>
        <textarea value={text} onChange={e => setText(e.target.value)} placeholder="متن شناسایی‌شده اینجا نمایش داده می‌شود..." spellCheck="false" />
        <small className="hint">می‌توانید متن خروجی را همین‌جا ویرایش کنید.</small>
      </section>
    </div>
    <section className="panel history">
      <div className="section-head"><div><h3>تاریخچه پردازش‌ها</h3><p>نتایج OCR روی همین مرورگر ذخیره می‌شوند.</p></div><button className="quiet danger" disabled={!history.length} onClick={() => {if(confirm('تمام تاریخچه پاک شود؟')) setHistory([]);}}>پاک کردن تاریخچه</button></div>
      {!history.length ? <div className="empty">هنوز سابقه‌ای ثبت نشده است.</div> : <div className="history-list">{history.map(item => <article className="history-item" key={item.id}><div className="doc">TXT</div><div className="hist-info"><b>{item.name}</b><small>{new Date(item.date).toLocaleString('fa-IR')} · {item.text.length.toLocaleString('fa-IR')} نویسه</small><p>{item.text.slice(0,130) || 'متنی شناسایی نشد.'}</p></div><div className="hist-actions"><button className="secondary" onClick={() => loadEntry(item)}>مشاهده</button><button className="quiet" onClick={() => downloadText(item.text,item.name)}>دانلود</button><button className="quiet danger" onClick={() => removeEntry(item.id)}>حذف</button></div></article>)}</div>}
    </section>
    <footer>ایران OCR · ذخیره تاریخچه فقط در حافظه محلی مرورگر انجام می‌شود.</footer>
  </main>;
}

createRoot(document.getElementById('root')).render(<App />);
