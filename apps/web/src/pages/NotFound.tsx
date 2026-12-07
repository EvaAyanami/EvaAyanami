import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUp, Home, Pause, Play, RotateCcw } from 'lucide-react';
import Mascot, { type Mood } from '../components/Mascot';
import { t } from '../lib/i18n';

/* ------------------------------------------------------------------ */
/* Snake                                                               */
/* ------------------------------------------------------------------ */

const GRID = 18;
type Pt = { x: number; y: number };
type Dir = 'up' | 'down' | 'left' | 'right';
type Phase = 'ready' | 'playing' | 'paused' | 'over';

const DELTA: Record<Dir, Pt> = { up: { x: 0, y: -1 }, down: { x: 0, y: 1 }, left: { x: -1, y: 0 }, right: { x: 1, y: 0 } };
const OPPOSE: Record<Dir, Dir> = { up: 'down', down: 'up', left: 'right', right: 'left' };
const KEYS: Record<string, Dir> = {
  ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right',
  z: 'up', w: 'up', s: 'down', q: 'left', a: 'left', d: 'right',
};
/** Ce que mange le serpent : des morceaux de code. */
const SNACKS = ['{}', '</>', '()', ';', '[]', '=>', '#', '&&'];

function readBest() {
  try {
    return Number(localStorage.getItem('cm-snake-record')) || 0;
  } catch {
    return 0;
  }
}

function randomFood(snake: Pt[]): Pt & { s: string } {
  for (;;) {
    const p = { x: Math.floor(Math.random() * GRID), y: Math.floor(Math.random() * GRID) };
    if (!snake.some((c) => c.x === p.x && c.y === p.y)) return { ...p, s: SNACKS[Math.floor(Math.random() * SNACKS.length)] };
  }
}

function startSnake(): Pt[] {
  const m = Math.floor(GRID / 2);
  return [{ x: m, y: m }, { x: m - 1, y: m }, { x: m - 2, y: m }];
}

function Snake({ onMood }: { onMood: (m: Mood) => void }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const state = useRef({ snake: startSnake(), dir: 'right' as Dir, queue: [] as Dir[], food: randomFood(startSnake()) });
  const [phase, setPhase] = useState<Phase>('ready');
  const [score, setScore] = useState(0);
  const [best, setBest] = useState(readBest);
  const touch = useRef<Pt | null>(null);

  const draw = useCallback(() => {
    const c = canvas.current;
    if (!c) return;
    const size = c.clientWidth;
    const dpr = window.devicePixelRatio || 1;
    if (c.width !== size * dpr) {
      c.width = size * dpr;
      c.height = size * dpr;
    }
    const g = c.getContext('2d')!;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const cell = size / GRID;
    const dark = document.documentElement.classList.contains('dark');
    g.fillStyle = dark ? '#0f172a' : '#f8fafc';
    g.fillRect(0, 0, size, size);
    // Damier discret
    g.fillStyle = dark ? '#162033' : '#eef2ff';
    for (let y = 0; y < GRID; y++) for (let x = (y % 2); x < GRID; x += 2) g.fillRect(x * cell, y * cell, cell, cell);
    // Nourriture
    const { snake, food, dir } = state.current;
    g.fillStyle = '#f59e0b';
    g.beginPath();
    g.roundRect(food.x * cell + 1.5, food.y * cell + 1.5, cell - 3, cell - 3, cell * 0.3);
    g.fill();
    g.fillStyle = '#ffffff';
    g.font = `800 ${Math.max(8, cell * (food.s.length > 2 ? 0.36 : 0.5))}px ui-monospace, monospace`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText(food.s, food.x * cell + cell / 2, food.y * cell + cell / 2 + 1);
    // Serpent : dégradé de la tête (violet) à la queue (cyan)
    snake.forEach((p, i) => {
      const k = i / Math.max(1, snake.length - 1);
      g.fillStyle = `hsl(${250 - k * 60} 85% ${58 + k * 6}%)`;
      g.beginPath();
      g.roundRect(p.x * cell + 1, p.y * cell + 1, cell - 2, cell - 2, i === 0 ? cell * 0.4 : cell * 0.25);
      g.fill();
    });
    // Yeux de la tête
    const h = snake[0];
    const d = DELTA[dir];
    g.fillStyle = '#fff';
    for (const s of [-1, 1]) {
      const ex = h.x * cell + cell / 2 + d.x * cell * 0.18 + (d.y !== 0 ? s * cell * 0.18 : 0);
      const ey = h.y * cell + cell / 2 + d.y * cell * 0.18 + (d.x !== 0 ? s * cell * 0.18 : 0);
      g.beginPath();
      g.arc(ex, ey, cell * 0.12, 0, Math.PI * 2);
      g.fill();
    }
  }, []);

  const reset = useCallback(() => {
    const snake = startSnake();
    state.current = { snake, dir: 'right', queue: [], food: randomFood(snake) };
    setScore(0);
    setPhase('playing');
    onMood('coding');
    box.current?.focus();
  }, [onMood]);

  const turn = useCallback(
    (d: Dir) => {
      if (phase === 'ready' || phase === 'over') reset();
      const st = state.current;
      const last = st.queue[st.queue.length - 1] ?? st.dir;
      if (d !== last && d !== OPPOSE[last] && st.queue.length < 3) st.queue.push(d);
    },
    [phase, reset],
  );

  // Boucle de jeu : plus le serpent est long, plus il va vite.
  useEffect(() => {
    if (phase !== 'playing') return;
    const speed = Math.max(65, 150 - score * 4);
    const id = window.setInterval(() => {
      const st = state.current;
      if (st.queue.length) st.dir = st.queue.shift()!;
      const d = DELTA[st.dir];
      const head = { x: st.snake[0].x + d.x, y: st.snake[0].y + d.y };
      const eats = head.x === st.food.x && head.y === st.food.y;
      const body = eats ? st.snake : st.snake.slice(0, -1);
      if (head.x < 0 || head.y < 0 || head.x >= GRID || head.y >= GRID || body.some((p) => p.x === head.x && p.y === head.y)) {
        setPhase('over');
        onMood('sad');
        setBest((b) => {
          const nb = Math.max(b, score);
          try {
            localStorage.setItem('cm-snake-record', String(nb));
          } catch {
            /* stockage indisponible */
          }
          return nb;
        });
        return;
      }
      st.snake = [head, ...body];
      if (eats) {
        st.food = randomFood(st.snake);
        setScore((s) => s + 1);
        onMood('celebrate');
        window.setTimeout(() => onMood('coding'), 600);
      }
      draw();
    }, speed);
    return () => window.clearInterval(id);
  }, [phase, score, draw, onMood]);

  useEffect(() => {
    draw();
    const ro = new ResizeObserver(draw);
    if (canvas.current) ro.observe(canvas.current);
    return () => ro.disconnect();
  }, [draw]);

  const onKey = (e: KeyboardEvent | React.KeyboardEvent) => {
    const d = KEYS[e.key] ?? KEYS[e.key.toLowerCase()];
    if (d) {
      e.preventDefault();
      turn(d);
    } else if (e.key === ' ' || e.key === 'Enter') {
      e.preventDefault();
      if (phase === 'playing') setPhase('paused');
      else if (phase === 'paused') setPhase('playing');
      else reset();
    }
  };

  // Clavier actif sur toute la page (sauf dans un champ de saisie)
  const keyRef = useRef(onKey);
  keyRef.current = onKey;
  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (el.closest('input, textarea, select, [contenteditable="true"]') || el === box.current) return;
      keyRef.current(e);
    };
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  }, []);

  // Glisser du doigt sur mobile
  const onTouchStart = (e: React.TouchEvent) => {
    touch.current = { x: e.touches[0].clientX, y: e.touches[0].clientY };
  };
  const onTouchEnd = (e: React.TouchEvent) => {
    const s = touch.current;
    touch.current = null;
    if (!s) return;
    const dx = e.changedTouches[0].clientX - s.x;
    const dy = e.changedTouches[0].clientY - s.y;
    if (Math.max(Math.abs(dx), Math.abs(dy)) < 20) {
      if (phase !== 'playing') reset();
      return;
    }
    turn(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'right' : 'left') : dy > 0 ? 'down' : 'up');
  };

  const pad = (d: Dir, Icon: typeof ArrowUp, cls: string) => (
    <button type="button" aria-label={d} className={`btn-outline !p-0 h-12 w-12 ${cls}`} onClick={() => turn(d)}>
      <Icon size={20} />
    </button>
  );

  return (
    <div className="w-full max-w-sm">
      <div className="mb-2 flex items-center justify-between text-sm font-bold">
        <span>
          {t('Score')} : <span className="text-brand-500">{score}</span>
        </span>
        <span className="muted">
          {t('Record')} : {Math.max(best, score)}
        </span>
      </div>
      <div
        ref={box}
        tabIndex={0}
        onKeyDown={onKey}
        onTouchStart={onTouchStart}
        onTouchEnd={onTouchEnd}
        className="relative touch-none overflow-hidden rounded-3xl border-2 border-ink-200 shadow-lg outline-none focus-visible:ring-4 focus-visible:ring-brand-300 dark:border-ink-700"
        aria-label={t('Jeu du serpent : flèches ou ZQSD pour diriger, Espace pour pause')}
      >
        <canvas ref={canvas} className="block aspect-square w-full" />
        {phase !== 'playing' && (
          <button
            type="button"
            onClick={() => (phase === 'paused' ? (setPhase('playing'), box.current?.focus()) : reset())}
            className="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-white/70 backdrop-blur-sm dark:bg-ink-950/70"
          >
            {phase === 'over' && <div className="text-2xl font-black">{t('Perdu !')} {score > 0 && `${score} 🍬`}</div>}
            {phase === 'over' && score > 0 && score >= best && <div className="font-bold text-amber-500">{t('Nouveau record !')}</div>}
            <span className="btn-primary">
              {phase === 'paused' ? <Play size={18} /> : phase === 'over' ? <RotateCcw size={18} /> : <Play size={18} />}
              {phase === 'paused' ? t('Reprendre') : phase === 'over' ? t('Rejouer') : t('Jouer')}
            </span>
            <span className="muted px-6 text-center text-xs">{t('Flèches ou ZQSD (ou glisse le doigt) · Espace : pause')}</span>
          </button>
        )}
      </div>
      {/* Croix directionnelle (mobile) */}
      <div className="mt-4 grid grid-cols-3 justify-items-center gap-2 sm:hidden">
        <span />
        {pad('up', ArrowUp, '')}
        <span />
        {pad('left', ArrowLeft, '')}
        <button type="button" className="btn-ghost !p-0 h-12 w-12" aria-label={t('Pause')} onClick={() => setPhase((p) => (p === 'playing' ? 'paused' : p === 'paused' ? 'playing' : p))}>
          <Pause size={18} />
        </button>
        {pad('right', ArrowRight, '')}
        <span />
        {pad('down', ArrowDown, '')}
        <span />
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Kiri qui danse                                                      */
/* ------------------------------------------------------------------ */

const NOTES = ['♪', '♫', '♬', '♩'];

function DancingKiri({ mood }: { mood: Mood }) {
  const dancing = mood !== 'sad';
  return (
    <div className="relative h-64 w-56">
      {dancing &&
        NOTES.map((n, i) => (
          <motion.span
            key={i}
            className="pointer-events-none absolute text-2xl font-black text-brand-400"
            style={{ left: `${15 + i * 22}%`, bottom: '55%' }}
            animate={{ y: [0, -70], x: [0, i % 2 ? 14 : -14], opacity: [0, 1, 0], rotate: [0, i % 2 ? 20 : -20] }}
            transition={{ duration: 2.2, repeat: Infinity, delay: i * 0.55, ease: 'easeOut' }}
          >
            {n}
          </motion.span>
        ))}
      <motion.div
        className="absolute inset-x-0 bottom-4 flex justify-center"
        animate={
          dancing
            ? { rotate: [0, -10, 0, 10, 0], y: [0, -18, 0, -18, 0], x: [0, -10, 0, 10, 0], scaleX: [1, 1, -1, -1, 1] }
            : { rotate: 0, y: 0, x: 0, scaleX: 1 }
        }
        transition={dancing ? { duration: 1.6, repeat: Infinity, ease: 'easeInOut' } : { duration: 0.3 }}
      >
        <Mascot mood={mood} size={190} animate={false} />
      </motion.div>
    </div>
  );
}

/* ------------------------------------------------------------------ */

export default function NotFound() {
  const [mood, setMood] = useState<Mood>('celebrate');
  const onMood = useCallback((m: Mood) => setMood(m === 'coding' ? 'celebrate' : m), []);

  return (
    <div className="mx-auto flex max-w-5xl flex-col items-center gap-10 py-6 lg:flex-row lg:items-start lg:justify-center">
      <div className="flex flex-col items-center text-center lg:sticky lg:top-24 lg:max-w-sm">
        <div className="flex select-none text-8xl font-black tracking-tight">
          {['4', '0', '4'].map((c, i) => (
            <motion.span
              key={i}
              className="bg-gradient-to-b from-brand-400 to-violet-600 bg-clip-text text-transparent"
              animate={{ y: [0, -14, 0] }}
              transition={{ duration: 0.8, repeat: Infinity, delay: i * 0.15, ease: 'easeInOut' }}
            >
              {c}
            </motion.span>
          ))}
        </div>
        <DancingKiri mood={mood} />
        <h1 className="mt-2 text-2xl font-black">{t('Page introuvable')}</h1>
        <p className="muted mt-1">{t('Cette page n’existe pas (ou plus). Kiri en profite pour danser… et toi, tu peux faire une partie de serpent !')}</p>
        <Link to="/" className="btn-primary mt-5">
          <Home size={18} /> {t('Retour à l’accueil')}
        </Link>
      </div>
      <Snake onMood={onMood} />
    </div>
  );
}
