/**
 * « Le Dico de Kiri » : dictionnaire interactif de l'informatique, présenté comme un vrai livre.
 * Couverture, doubles pages qui tournent, mots-repères en tête de page (comme un dictionnaire papier),
 * onglets alphabétiques, recherche instantanée, filtres par langage et par thème, renvois cliquables
 * et liens automatiques vers les termes cités dans les définitions.
 */
import { Fragment, useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import clsx from 'clsx';
import { BookOpen, ChevronLeft, ChevronRight, Dices, Search, Undo2, X, BookMarked, Sparkles } from 'lucide-react';
import { LANG_META } from '../lib/api';
import { useApi } from '../lib/hooks';
import Mascot, { type Mood } from './Mascot';
import { Loading, ErrorBox } from './ui';
import { t } from '../lib/i18n';

export interface DictEntry {
  term: string;
  full?: string;
  origin: string;
  fr?: string;
  category: string;
  definition: string;
  example?: string;
  see: string[];
  tracks: string[];
  letter: string;
}
interface DictData {
  categories: Record<string, string>;
  entries: DictEntry[];
}

const ORIGIN: Record<string, string> = { en: 'EN', fr: 'FR', la: 'LA' };
const ORIGIN_TITLE: Record<string, string> = { en: 'Terme anglais', fr: 'Terme français', la: 'Terme latin' };
const CAT_COLOR: Record<string, string> = {
  prog: 'bg-sky-100 text-sky-700 dark:bg-sky-500/15 dark:text-sky-300',
  poo: 'bg-violet-100 text-violet-700 dark:bg-violet-500/15 dark:text-violet-300',
  langages: 'bg-orange-100 text-orange-700 dark:bg-orange-500/15 dark:text-orange-300',
  algo: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300',
  donnees: 'bg-teal-100 text-teal-700 dark:bg-teal-500/15 dark:text-teal-300',
  web: 'bg-pink-100 text-pink-700 dark:bg-pink-500/15 dark:text-pink-300',
  reseau: 'bg-cyan-100 text-cyan-700 dark:bg-cyan-500/15 dark:text-cyan-300',
  systeme: 'bg-slate-200 text-slate-700 dark:bg-slate-500/20 dark:text-slate-300',
  hardware: 'bg-amber-100 text-amber-800 dark:bg-amber-500/15 dark:text-amber-300',
  graphique: 'bg-fuchsia-100 text-fuchsia-700 dark:bg-fuchsia-500/15 dark:text-fuchsia-300',
  securite: 'bg-rose-100 text-rose-700 dark:bg-rose-500/15 dark:text-rose-300',
  cloud: 'bg-indigo-100 text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300',
  outils: 'bg-lime-100 text-lime-800 dark:bg-lime-500/15 dark:text-lime-300',
  genie: 'bg-blue-100 text-blue-700 dark:bg-blue-500/15 dark:text-blue-300',
  methodes: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-500/15 dark:text-yellow-300',
  ia: 'bg-purple-100 text-purple-700 dark:bg-purple-500/15 dark:text-purple-300',
  maths: 'bg-red-100 text-red-700 dark:bg-red-500/15 dark:text-red-300',
  jargon: 'bg-ink-100 text-ink-600 dark:bg-ink-700 dark:text-ink-200',
};
const ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('');
/** Hauteur « utile » d'une page, en lignes estimées. */
const PAGE_BUDGET = 25;

const norm = (s: string) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/œ/g, 'oe');
const escapeRe = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

function entryCost(e: DictEntry) {
  const defLines = Math.ceil(e.definition.length / 58);
  const exLines = e.example ? e.example.split('\n').reduce((a, l) => a + Math.max(1, Math.ceil(l.length / 52)), 0) + 1 : 0;
  return 2 + (e.fr || e.full ? 1 : 0) + defLines + exLines + (e.see.length ? 1 : 0) + 1;
}

/** Découpe en pages, en ajoutant une lettrine au début de chaque lettre. */
function paginate(entries: DictEntry[]) {
  const pages: { items: DictEntry[]; letters: string[] }[] = [];
  let cur: DictEntry[] = [];
  let used = 0;
  let lastLetter = '';
  let curLetters: string[] = [];
  for (const e of entries) {
    const newLetter = e.letter !== lastLetter;
    const cost = entryCost(e) + (newLetter ? 3 : 0);
    if (cur.length && used + cost > PAGE_BUDGET) {
      pages.push({ items: cur, letters: curLetters });
      cur = [];
      curLetters = [];
      used = 0;
    }
    if (newLetter) curLetters.push(e.letter);
    cur.push(e);
    used += cost;
    lastLetter = e.letter;
  }
  if (cur.length) pages.push({ items: cur, letters: curLetters });
  return pages;
}

function useIsWide() {
  const q = '(min-width: 1024px)';
  const [wide, setWide] = useState(() => typeof window !== 'undefined' && window.matchMedia(q).matches);
  useEffect(() => {
    const m = window.matchMedia(q);
    const on = () => setWide(m.matches);
    m.addEventListener('change', on);
    return () => m.removeEventListener('change', on);
  }, []);
  return wide;
}

function readLS(key: string) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
function writeLS(key: string, v: string) {
  try {
    localStorage.setItem(key, v);
  } catch {
    /* stockage indisponible */
  }
}

/* ------------------------------------------------------------------ */

export default function Dictionary() {
  const { data, error, loading, reload } = useApi<DictData>('/dictionary');
  if (loading && !data) return <Loading text={t('Kiri ouvre le dictionnaire…')} />;
  if (error || !data) return <ErrorBox message={error ?? t('Dictionnaire indisponible')} onRetry={reload} />;
  if (!data.entries.length) return <ErrorBox message={t('Le dictionnaire est vide : importe le contenu depuis l’administration.')} />;
  return <Book data={data} />;
}

function Book({ data }: { data: DictData }) {
  const wide = useIsWide();
  const perSpread = wide ? 2 : 1;
  const [open, setOpen] = useState(() => readLS('cm-dico-ouvert') === '1');
  const [track, setTrack] = useState<string>(() => readLS('cm-dico-piste') ?? '');
  const [category, setCategory] = useState<string>('');
  const [page, setPage] = useState(() => Number(readLS('cm-dico-page')) || 0);
  const [dir, setDir] = useState(1);
  const [highlight, setHighlight] = useState<string | null>(null);
  const [history, setHistory] = useState<number[]>([]);
  const [mood, setMood] = useState<Mood>('happy');
  const touch = useRef<number | null>(null);

  const byTerm = useMemo(() => new Map(data.entries.map((e) => [e.term, e])), [data]);
  const filtered = useMemo(
    () => data.entries.filter((e) => (!track || e.tracks.includes(track)) && (!category || e.category === category)),
    [data, track, category],
  );
  const pages = useMemo(() => paginate(filtered), [filtered]);
  const pageOf = useMemo(() => {
    const m = new Map<string, number>();
    pages.forEach((p, i) => p.items.forEach((e) => m.set(e.term, i)));
    return m;
  }, [pages]);
  const letterPage = useMemo(() => {
    const m = new Map<string, number>();
    pages.forEach((p, i) => p.items.forEach((e) => !m.has(e.letter) && m.set(e.letter, i)));
    return m;
  }, [pages]);

  const spreadStart = Math.max(0, Math.min(pages.length - 1, page - (page % perSpread)));
  useEffect(() => {
    if (page > pages.length - 1) setPage(Math.max(0, pages.length - 1));
  }, [pages.length, page]);
  useEffect(() => writeLS('cm-dico-page', String(spreadStart)), [spreadStart]);
  useEffect(() => writeLS('cm-dico-piste', track), [track]);
  useEffect(() => writeLS('cm-dico-ouvert', open ? '1' : '0'), [open]);

  const flash = useCallback((m: Mood, ms = 1400) => {
    setMood(m);
    window.setTimeout(() => setMood('happy'), ms);
  }, []);

  const goTo = useCallback(
    (p: number, opts: { remember?: boolean } = {}) => {
      const target = Math.max(0, Math.min(pages.length - 1, p));
      const targetSpread = target - (target % perSpread);
      if (targetSpread === spreadStart) return;
      if (opts.remember) setHistory((h) => [...h.slice(-19), spreadStart]);
      setDir(targetSpread > spreadStart ? 1 : -1);
      setPage(targetSpread);
    },
    [pages.length, perSpread, spreadStart],
  );

  /** Ouvre la fiche d'un terme (recherche, renvoi, lien dans une définition). */
  const show = useCallback(
    (term: string, remember = true) => {
      let p = pageOf.get(term);
      if (p === undefined) {
        // Terme masqué par les filtres : on les retire pour le montrer.
        setTrack('');
        setCategory('');
        const all = paginate(data.entries);
        p = all.findIndex((pg) => pg.items.some((e) => e.term === term));
        if (p < 0) return;
        setDir(1);
        setPage(p - (p % perSpread));
      } else {
        goTo(p, { remember });
      }
      setOpen(true);
      setHighlight(term);
      flash('celebrate', 900);
      window.setTimeout(() => setHighlight((h) => (h === term ? null : h)), 2600);
    },
    [pageOf, goTo, data.entries, perSpread, flash],
  );

  const back = () => {
    const last = history[history.length - 1];
    if (last === undefined) return;
    setHistory((h) => h.slice(0, -1));
    setDir(last > spreadStart ? 1 : -1);
    setPage(last);
  };

  const next = () => goTo(spreadStart + perSpread);
  const prev = () => goTo(spreadStart - perSpread);

  // Flèches du clavier pour tourner les pages
  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (!open || el.closest('input, textarea, select, [contenteditable="true"]')) return;
      if (e.key === 'ArrowRight') next();
      else if (e.key === 'ArrowLeft') prev();
    };
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  });

  // Liens automatiques : tout terme du dictionnaire cité dans une définition devient cliquable.
  const linker = useMemo(() => {
    const names = new Map<string, string>();
    const forms = new Set<string>();
    const add = (form: string, term: string) => {
      const k = norm(form);
      if (names.has(k)) return;
      names.set(k, term);
      forms.add(form.toLowerCase());
    };
    for (const e of data.entries) {
      const base = e.term.replace(/\s*\(.*\)$/, '');
      if (base.length >= 3) add(base, e.term);
    }
    for (const e of data.entries) if (e.fr && e.fr.length >= 5) add(e.fr, e.term);
    const alts = [...forms].sort((a, b) => b.length - a.length).map(escapeRe);
    const re = new RegExp(`(?<![\\p{L}\\p{N}_])(${alts.join('|')})(?![\\p{L}\\p{N}_])`, 'giu');
    return { re, names };
  }, [data]);

  const randomTerm = () => {
    const pool = filtered.length ? filtered : data.entries;
    show(pool[Math.floor(Math.random() * pool.length)].term);
  };

  const wordOfTheDay = useMemo(() => {
    const d = new Date();
    const seed = d.getFullYear() * 400 + d.getMonth() * 32 + d.getDate();
    return data.entries[(seed * 2654435761) % data.entries.length];
  }, [data]);

  const spread = pages.slice(spreadStart, spreadStart + perSpread);
  const tracks = Object.entries(LANG_META);

  return (
    <div className="space-y-4">
      {/* Barre d'outils : recherche + filtres */}
      <div className="card flex flex-col gap-3 !p-3 md:flex-row md:items-center">
        <QuickSearch entries={data.entries} onPick={(term) => show(term)} onEmpty={() => flash('thinking', 1600)} />
        <div className="flex flex-wrap items-center gap-2">
          <select className="input !w-auto !py-2 text-sm" value={track} onChange={(e) => { setTrack(e.target.value); setPage(0); }} aria-label={t('Langage')}>
            <option value="">{t('Tous les langages')}</option>
            {tracks.map(([id, m]) => (
              <option key={id} value={id}>{m.icon} {m.name}</option>
            ))}
          </select>
          <select className="input !w-auto !py-2 text-sm" value={category} onChange={(e) => { setCategory(e.target.value); setPage(0); }} aria-label={t('Thème')}>
            <option value="">{t('Tous les thèmes')}</option>
            {Object.entries(data.categories).map(([id, label]) => (
              <option key={id} value={id}>{t(label)}</option>
            ))}
          </select>
          <button className="btn-outline btn-sm" onClick={randomTerm} title={t('Un mot au hasard')}>
            <Dices size={16} /> <span className="hidden sm:inline">{t('Au hasard')}</span>
          </button>
        </div>
      </div>

      <div className="relative" style={{ perspective: 2200 }}>
        <AnimatePresence mode="wait" initial={false}>
          {!open ? (
            <Cover key="cover" count={data.entries.length} word={wordOfTheDay} onOpen={() => { setOpen(true); flash('celebrate', 1200); }} onWord={() => show(wordOfTheDay.term, false)} />
          ) : (
            <motion.div
              key="book"
              initial={{ rotateY: -12, opacity: 0, scale: 0.97 }}
              animate={{ rotateY: 0, opacity: 1, scale: 1 }}
              exit={{ rotateY: -20, opacity: 0 }}
              transition={{ duration: 0.45, ease: 'easeOut' }}
              className="relative"
            >
              <div className="flex flex-col gap-2 lg:flex-row-reverse lg:items-start">
              {/* Onglets alphabétiques sur la tranche */}
              <div className="flex flex-wrap justify-center gap-1 lg:mt-6 lg:w-9 lg:shrink-0 lg:flex-col lg:flex-nowrap">
                {ALPHABET.map((l) => {
                  const p = letterPage.get(l);
                  const active = spread.some((pg) => pg.items.some((e) => e.letter === l));
                  return (
                    <button
                      key={l}
                      disabled={p === undefined}
                      onClick={() => p !== undefined && goTo(p, { remember: true })}
                      className={clsx(
                        'h-7 w-7 rounded-lg text-xs font-black transition lg:h-6 lg:w-9 lg:rounded-l-none lg:rounded-r-lg',
                        active ? 'bg-brand-500 text-white shadow' : 'bg-white text-ink-500 hover:bg-brand-50 hover:text-brand-600 dark:bg-ink-800 dark:text-ink-300',
                        p === undefined && 'opacity-30',
                      )}
                    >
                      {l}
                    </button>
                  );
                })}
              </div>

              <div
                className="relative min-w-0 flex-1 overflow-hidden rounded-[2rem] border-4 border-brand-500/80 bg-gradient-to-br from-brand-500 to-violet-600 p-2 shadow-2xl sm:p-3"
                onTouchStart={(e) => (touch.current = e.touches[0].clientX)}
                onTouchEnd={(e) => {
                  if (touch.current === null) return;
                  const dx = e.changedTouches[0].clientX - touch.current;
                  touch.current = null;
                  if (Math.abs(dx) > 50) (dx < 0 ? next : prev)();
                }}
              >
                {pages.length === 0 ? (
                  <div className="flex min-h-[420px] flex-col items-center justify-center gap-3 rounded-3xl bg-[#fffdf7] p-8 text-center dark:bg-ink-900">
                    <Mascot mood="thinking" size={110} />
                    <p className="font-bold">{t('Aucun terme pour ces filtres.')}</p>
                    <button className="btn-outline btn-sm" onClick={() => { setTrack(''); setCategory(''); }}>{t('Retirer les filtres')}</button>
                  </div>
                ) : (
                  <div className={clsx('relative grid gap-0', wide ? 'grid-cols-2' : 'grid-cols-1')} style={{ transformStyle: 'preserve-3d' }}>
                    {wide && <div className="pointer-events-none absolute inset-y-0 left-1/2 z-10 w-8 -translate-x-1/2 bg-gradient-to-r from-transparent via-black/15 to-transparent" />}
                    <AnimatePresence mode="popLayout" initial={false} custom={dir}>
                      {spread.map((pg, i) => {
                        const index = spreadStart + i;
                        const turning = wide ? (dir > 0 ? i === 1 : i === 0) : true;
                        return (
                          <motion.div
                            key={`${index}-${track}-${category}`}
                            custom={dir}
                            initial={turning ? { rotateY: dir > 0 ? 75 : -75, opacity: 0 } : { opacity: 0 }}
                            animate={{ rotateY: 0, opacity: 1 }}
                            exit={turning ? { rotateY: dir > 0 ? -75 : 75, opacity: 0 } : { opacity: 0 }}
                            transition={{ duration: 0.42, ease: [0.3, 0.7, 0.4, 1] }}
                            style={{ transformOrigin: wide ? (i === 0 ? 'right center' : 'left center') : dir > 0 ? 'left center' : 'right center', backfaceVisibility: 'hidden' }}
                          >
                            <Page
                              page={pg}
                              index={index}
                              total={pages.length}
                              side={wide ? (i === 0 ? 'left' : 'right') : 'single'}
                              highlight={highlight}
                              categories={data.categories}
                              linker={linker}
                              byTerm={byTerm}
                              onShow={(term) => show(term)}
                            />
                          </motion.div>
                        );
                      })}
                    </AnimatePresence>
                  </div>
                )}
              </div>
              </div>

              {/* Navigation */}
              <div className="mt-3 flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <button className="btn-outline btn-sm" onClick={() => setOpen(false)} title={t('Refermer le dictionnaire')}>
                    <BookMarked size={16} /> <span className="hidden sm:inline">{t('Couverture')}</span>
                  </button>
                  {history.length > 0 && (
                    <button className="btn-ghost btn-sm" onClick={back}>
                      <Undo2 size={16} /> {t('Retour')}
                    </button>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <button className="btn-outline !px-3" onClick={prev} disabled={spreadStart === 0} aria-label={t('Page précédente')}>
                    <ChevronLeft size={20} />
                  </button>
                  <span className="min-w-[90px] text-center text-sm font-bold tabular-nums">
                    {pages.length ? `${spreadStart + 1}${perSpread === 2 && spreadStart + 1 < pages.length ? `–${spreadStart + 2}` : ''} / ${pages.length}` : '—'}
                  </span>
                  <button className="btn-outline !px-3" onClick={next} disabled={spreadStart + perSpread >= pages.length} aria-label={t('Page suivante')}>
                    <ChevronRight size={20} />
                  </button>
                </div>
                <motion.div key={mood} initial={{ scale: 0.8, rotate: -6 }} animate={{ scale: 1, rotate: 0 }} className="hidden sm:block">
                  <Mascot mood={mood} size={56} />
                </motion.div>
              </div>
              <p className="muted mt-1 text-center text-xs">
                {filtered.length} {t('termes')} · {t('← → pour tourner les pages · clique sur un mot souligné pour ouvrir sa définition')}
              </p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Couverture                                                          */
/* ------------------------------------------------------------------ */

function Cover({ count, word, onOpen, onWord }: { count: number; word: DictEntry; onOpen: () => void; onWord: () => void }) {
  return (
    <motion.div
      initial={{ rotateY: 30, opacity: 0, scale: 0.95 }}
      animate={{ rotateY: 0, opacity: 1, scale: 1 }}
      exit={{ rotateY: -100, opacity: 0, transition: { duration: 0.5, ease: 'easeIn' } }}
      transition={{ duration: 0.5 }}
      style={{ transformOrigin: 'left center' }}
      className="relative mx-auto max-w-3xl"
    >
      <div className="relative overflow-hidden rounded-[2rem] rounded-l-xl bg-gradient-to-br from-brand-500 via-violet-600 to-indigo-800 p-8 text-white shadow-2xl sm:p-12">
        {/* Reliure */}
        <div className="absolute inset-y-0 left-0 w-6 bg-gradient-to-r from-black/30 to-transparent" />
        <div className="absolute inset-y-0 left-6 w-px bg-white/20" />
        {/* Étoiles qui scintillent */}
        {[...Array(14)].map((_, i) => (
          <motion.span
            key={i}
            className="pointer-events-none absolute text-white/70"
            style={{ left: `${(i * 37) % 95}%`, top: `${(i * 53) % 90}%`, fontSize: 10 + ((i * 7) % 14) }}
            animate={{ opacity: [0.15, 0.9, 0.15], scale: [0.8, 1.15, 0.8] }}
            transition={{ duration: 2.4 + (i % 4) * 0.6, repeat: Infinity, delay: i * 0.25 }}
          >
            ✦
          </motion.span>
        ))}
        {/* Code qui défile en filigrane */}
        <div className="pointer-events-none absolute -right-6 top-0 select-none font-mono text-xs leading-5 text-white/10">
          {['fn main() {', '  let kiri = "♥";', '}', '<html lang="fr">', 'SELECT * FROM mots;', 'ping 8.8.8.8', 'git commit -m "dico"', 'vkQueueSubmit(…)', 'print("Bonjour")', '$x = 42;'].map((l, i) => (
            <motion.div key={i} animate={{ x: [0, -12, 0] }} transition={{ duration: 6 + i, repeat: Infinity }}>{l}</motion.div>
          ))}
        </div>

        <div className="relative flex flex-col items-center gap-6 text-center md:flex-row md:text-left">
          <motion.div animate={{ y: [0, -8, 0], rotate: [0, -2, 0, 2, 0] }} transition={{ duration: 4, repeat: Infinity, ease: 'easeInOut' }} className="shrink-0">
            <Mascot mood="explain" size={170} />
          </motion.div>
          <div className="flex-1">
            <div className="text-xs font-black uppercase tracking-[0.3em] text-white/70">Codemori</div>
            <h2 className="mt-1 font-serif text-4xl font-black leading-tight sm:text-5xl">{t('Le Dico de Kiri')}</h2>
            <p className="mt-2 text-lg text-white/85">{t('Le dictionnaire de l’informatique, du bit à l’IA')}</p>
            <div className="mt-3 inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-sm font-bold backdrop-blur">
              <Sparkles size={14} /> {count.toLocaleString('fr-FR')} {t('termes · langue d’origine + traduction française')}
            </div>
            <div className="mt-6 flex flex-wrap justify-center gap-3 md:justify-start">
              <motion.button whileHover={{ scale: 1.04 }} whileTap={{ scale: 0.97 }} className="rounded-2xl bg-white px-5 py-3 font-black text-brand-600 shadow-lg" onClick={onOpen}>
                <BookOpen size={18} className="mr-2 inline" /> {t('Ouvrir le dictionnaire')}
              </motion.button>
            </div>
          </div>
        </div>

        <motion.button
          whileHover={{ y: -3 }}
          onClick={onWord}
          className="relative mt-8 block w-full rounded-2xl bg-white/10 p-4 text-left backdrop-blur transition hover:bg-white/15"
        >
          <div className="text-xs font-black uppercase tracking-widest text-amber-200">{t('Mot du jour')}</div>
          <div className="mt-1 text-xl font-black">
            {word.term} {word.fr && <span className="text-base font-bold text-white/70">· {word.fr}</span>}
          </div>
          <div className="mt-1 line-clamp-2 text-sm text-white/80">{word.definition.replace(/`/g, '')}</div>
        </motion.button>
      </div>
    </motion.div>
  );
}

/* ------------------------------------------------------------------ */
/* Page                                                                */
/* ------------------------------------------------------------------ */

function Page({
  page, index, total, side, highlight, categories, linker, byTerm, onShow,
}: {
  page: { items: DictEntry[] };
  index: number;
  total: number;
  side: 'left' | 'right' | 'single';
  highlight: string | null;
  categories: Record<string, string>;
  linker: { re: RegExp; names: Map<string, string> };
  byTerm: Map<string, DictEntry>;
  onShow: (term: string) => void;
}) {
  const first = page.items[0];
  const last = page.items[page.items.length - 1];
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!highlight) return;
    ref.current?.querySelector(`[data-term="${CSS.escape(highlight)}"]`)?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }, [highlight]);
  let lastLetter = '';
  return (
    <div
      ref={ref}
      className={clsx(
        'relative flex h-full min-h-[560px] flex-col bg-[#fffdf7] px-5 pb-10 pt-4 text-ink-800 dark:bg-ink-900 dark:text-ink-100 sm:px-7 lg:h-[680px] lg:overflow-y-auto',
        side === 'left' ? 'rounded-l-3xl' : side === 'right' ? 'rounded-r-3xl' : 'rounded-3xl',
      )}
      style={{ backgroundImage: 'radial-gradient(circle at 1px 1px, rgba(59,108,246,0.06) 1px, transparent 0)', backgroundSize: '18px 18px' }}
    >
      {/* Mots-repères, comme dans un dictionnaire papier */}
      <div className="mb-3 flex items-center gap-2 border-b-2 border-brand-200 pb-1 text-xs font-black uppercase tracking-wider text-brand-600 dark:border-brand-500/40 dark:text-brand-300" title={t('Premier et dernier mot de la page')}>
        <span className="truncate">{first.term}</span>
        <span className="flex-1 border-t border-dashed border-brand-200 dark:border-brand-500/30" />
        <span className="truncate">{last.term}</span>
      </div>

      <div className="space-y-3 lg:columns-1">
        {page.items.map((e) => {
          const newLetter = e.letter !== lastLetter;
          lastLetter = e.letter;
          return (
            <Fragment key={e.term}>
              {newLetter && (
                <motion.div initial={{ scale: 0.8, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="flex items-center gap-3 pt-1">
                  <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-500 to-violet-600 font-serif text-2xl font-black text-white shadow">{e.letter}</span>
                  <span className="h-0.5 flex-1 rounded bg-gradient-to-r from-brand-300 to-transparent" />
                </motion.div>
              )}
              <EntryView e={e} highlight={highlight === e.term} categories={categories} linker={linker} byTerm={byTerm} onShow={onShow} />
            </Fragment>
          );
        })}
      </div>

      <div className={clsx('absolute bottom-3 text-xs font-bold text-ink-400', side === 'left' ? 'left-6' : side === 'right' ? 'right-6' : 'left-1/2 -translate-x-1/2')}>
        — {index + 1} / {total} —
      </div>
    </div>
  );
}

function EntryView({
  e, highlight, categories, linker, byTerm, onShow,
}: {
  e: DictEntry;
  highlight: boolean;
  categories: Record<string, string>;
  linker: { re: RegExp; names: Map<string, string> };
  byTerm: Map<string, DictEntry>;
  onShow: (term: string) => void;
}) {
  return (
    <motion.article
      data-term={e.term}
      animate={highlight ? { backgroundColor: ['rgba(250,204,21,0)', 'rgba(250,204,21,0.35)', 'rgba(250,204,21,0.12)'], scale: [1, 1.015, 1] } : { backgroundColor: 'rgba(250,204,21,0)' }}
      transition={{ duration: 1.2 }}
      className="break-inside-avoid rounded-xl px-2 py-1"
    >
      <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
        <h3 className="font-serif text-lg font-black text-ink-900 dark:text-white">{e.term}</h3>
        <span className="rounded bg-ink-100 px-1.5 text-[10px] font-black text-ink-500 dark:bg-ink-800 dark:text-ink-300" title={t(ORIGIN_TITLE[e.origin] ?? 'Langue d’origine')}>
          {ORIGIN[e.origin] ?? e.origin.toUpperCase()}
        </span>
        <span className={clsx('rounded-full px-2 text-[10px] font-bold', CAT_COLOR[e.category] ?? CAT_COLOR.jargon)}>{t(categories[e.category] ?? e.category)}</span>
      </div>
      {(e.full || e.fr) && (
        <div className="text-sm italic text-ink-500 dark:text-ink-400">
          {e.full && <span>{e.full}</span>}
          {e.full && e.fr && ' · '}
          {e.fr && (
            <span>
              <span className="not-italic font-bold text-violet-600 dark:text-violet-300">fr.</span> {e.fr}
            </span>
          )}
        </div>
      )}
      <p className="mt-0.5 text-[15px] leading-relaxed">
        <RichText text={e.definition} self={e.term} linker={linker} onShow={onShow} />
      </p>
      {e.example && (
        <pre className="mt-1.5 overflow-x-auto rounded-xl bg-ink-900 px-3 py-2 font-mono text-xs leading-5 text-emerald-200 dark:bg-black/40">{e.example}</pre>
      )}
      {e.see.length > 0 && (
        <div className="mt-1 flex flex-wrap items-center gap-1 text-xs">
          <span className="font-black text-ink-400">→ {t('voir aussi')}</span>
          {e.see.map((s) => (
            <button key={s} className="rounded-full bg-brand-50 px-2 py-0.5 font-bold text-brand-700 transition hover:bg-brand-100 dark:bg-brand-500/15 dark:text-brand-200" onClick={() => onShow(s)} title={byTerm.get(s)?.fr}>
              {s}
            </button>
          ))}
        </div>
      )}
    </motion.article>
  );
}

/** Texte de définition : `code` en police à chasse fixe, **gras**, et termes du dictionnaire cliquables (une fois chacun). */
function RichText({ text, self, linker, onShow }: { text: string; self: string; linker: { re: RegExp; names: Map<string, string> }; onShow: (term: string) => void }) {
  const out: ReactNode[] = [];
  const used = new Set<string>([self]);
  const parts = text.split(/(`[^`]+`|\*\*[^*]+\*\*)/g);
  parts.forEach((part, i) => {
    if (part.startsWith('`') && part.endsWith('`') && part.length > 1) {
      out.push(<code key={i} className="rounded bg-brand-50 px-1 font-mono text-[13px] text-brand-700 dark:bg-brand-500/15 dark:text-brand-200">{part.slice(1, -1)}</code>);
      return;
    }
    const bold = part.startsWith('**') && part.endsWith('**');
    const raw = bold ? part.slice(2, -2) : part;
    const nodes: ReactNode[] = [];
    let lastIndex = 0;
    linker.re.lastIndex = 0;
    for (const m of raw.matchAll(linker.re)) {
      const term = linker.names.get(norm(m[0]));
      if (!term || used.has(term) || m.index === undefined) continue;
      used.add(term);
      nodes.push(raw.slice(lastIndex, m.index));
      nodes.push(
        <button key={`${i}-${m.index}`} className="font-semibold text-brand-600 underline decoration-brand-300 decoration-dotted decoration-2 underline-offset-2 transition hover:text-violet-600 hover:decoration-violet-400 dark:text-brand-300" onClick={() => onShow(term)} title={term}>
          {m[0]}
        </button>,
      );
      lastIndex = m.index + m[0].length;
    }
    nodes.push(raw.slice(lastIndex));
    out.push(bold ? <strong key={i}>{nodes}</strong> : <Fragment key={i}>{nodes}</Fragment>);
  });
  return <>{out}</>;
}

/* ------------------------------------------------------------------ */
/* Recherche rapide                                                    */
/* ------------------------------------------------------------------ */

function QuickSearch({ entries, onPick, onEmpty }: { entries: DictEntry[]; onPick: (term: string) => void; onEmpty: () => void }) {
  const [q, setQ] = useState('');
  const [focus, setFocus] = useState(false);
  const [active, setActive] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const index = useMemo(() => entries.map((e) => ({ e, k: norm(`${e.term} ${e.fr ?? ''} ${e.full ?? ''}`), d: norm(e.definition) })), [entries]);

  const results = useMemo(() => {
    const n = norm(q.trim());
    if (!n) return [];
    const scored: { e: DictEntry; s: number }[] = [];
    for (const { e, k, d } of index) {
      const term = norm(e.term);
      const fr = norm(e.fr ?? '');
      let s = 0;
      if (term === n || fr === n) s = 100;
      else if (term.startsWith(n) || fr.startsWith(n)) s = 80;
      else if (k.split(/\s+/).some((w) => w.startsWith(n))) s = 60;
      else if (k.includes(n)) s = 40;
      else if (n.length >= 4 && d.includes(n)) s = 10;
      if (s) scored.push({ e, s: s - term.length / 100 });
    }
    return scored.sort((a, b) => b.s - a.s).slice(0, 8).map((x) => x.e);
  }, [q, index]);

  useEffect(() => setActive(0), [q]);
  useEffect(() => {
    if (q.trim().length >= 2 && results.length === 0) onEmpty();
  }, [q, results.length]); // eslint-disable-line react-hooks/exhaustive-deps

  // « / » pour aller dans la recherche
  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (e.key === '/' && !el.closest('input, textarea, select, [contenteditable="true"]')) {
        e.preventDefault();
        input.current?.focus();
      }
    };
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  }, []);

  const pick = (e: DictEntry) => {
    onPick(e.term);
    setQ('');
    input.current?.blur();
  };

  return (
    <div className="relative flex-1">
      <Search size={18} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-400" />
      <input
        ref={input}
        className="input !pl-10 !pr-16"
        placeholder={t('Chercher un mot (anglais ou français)…')}
        value={q}
        onChange={(e) => setQ(e.target.value)}
        onFocus={() => setFocus(true)}
        onBlur={() => window.setTimeout(() => setFocus(false), 150)}
        onKeyDown={(e) => {
          if (e.key === 'ArrowDown') { e.preventDefault(); setActive((a) => Math.min(results.length - 1, a + 1)); }
          else if (e.key === 'ArrowUp') { e.preventDefault(); setActive((a) => Math.max(0, a - 1)); }
          else if (e.key === 'Enter' && results[active]) pick(results[active]);
          else if (e.key === 'Escape') { setQ(''); input.current?.blur(); }
        }}
        aria-label={t('Rechercher dans le dictionnaire')}
      />
      {q ? (
        <button className="absolute right-3 top-1/2 -translate-y-1/2 rounded-full p-1 text-ink-400 hover:bg-ink-100 dark:hover:bg-ink-800" onClick={() => setQ('')} aria-label={t('Effacer')}>
          <X size={16} />
        </button>
      ) : (
        <kbd className="absolute right-3 top-1/2 hidden -translate-y-1/2 rounded-md border border-ink-200 px-1.5 text-xs font-bold text-ink-400 dark:border-ink-700 sm:block">/</kbd>
      )}
      <AnimatePresence>
        {focus && q.trim() && (
          <motion.ul
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            className="absolute inset-x-0 top-full z-30 mt-2 max-h-96 overflow-y-auto rounded-2xl border border-ink-200 bg-white p-1 shadow-2xl dark:border-ink-700 dark:bg-ink-900"
          >
            {results.length === 0 ? (
              <li className="flex items-center gap-3 p-3 text-sm">
                <Mascot mood="thinking" size={40} /> {t('Kiri ne trouve pas ce mot… Essaie en anglais ou avec un autre mot.')}
              </li>
            ) : (
              results.map((e, i) => (
                <li key={e.term}>
                  <button
                    onMouseDown={(ev) => ev.preventDefault()}
                    onClick={() => pick(e)}
                    onMouseEnter={() => setActive(i)}
                    className={clsx('w-full rounded-xl px-3 py-2 text-left transition', i === active ? 'bg-brand-50 dark:bg-brand-500/15' : '')}
                  >
                    <div className="flex items-baseline gap-2">
                      <span className="font-black">{e.term}</span>
                      {e.fr && <span className="text-sm text-violet-600 dark:text-violet-300">{e.fr}</span>}
                      <span className="ml-auto text-[10px] font-black uppercase text-ink-400">{e.letter}</span>
                    </div>
                    <div className="muted line-clamp-1 text-xs">{e.definition.replace(/`/g, '')}</div>
                  </button>
                </li>
              ))
            )}
          </motion.ul>
        )}
      </AnimatePresence>
    </div>
  );
}
