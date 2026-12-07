import { useState } from 'react';
import { Link } from 'react-router-dom';
import clsx from 'clsx';
import { motion } from 'framer-motion';
import { useApi } from '../lib/hooks';
import { LANG_META, langMeta, LEVEL_NAMES, levelName } from '../lib/api';
import { PageTitle, Loading, ErrorBox, ProgressBar, MascotSays } from '../components/ui';
import { t } from '../lib/i18n';
import { AdCard } from '../lib/plan';

interface P {
  slug: string;
  title: string;
  summary: string;
  level: number;
  levelName: string;
  languages: string[];
  track: string | null;
  steps: number;
  progress: { language: string; stepsDone: number; completed: boolean }[];
}

export default function Projects() {
  const { data, error, loading, reload } = useApi<P[]>('/projects');
  const [filtre, setFiltre] = useState<string>(() => {
    try {
      return localStorage.getItem('cm-projets-filtre') ?? 'tous';
    } catch {
      return 'tous';
    }
  });
  const choisir = (f: string) => {
    setFiltre(f);
    try {
      localStorage.setItem('cm-projets-filtre', f);
    } catch {
      /* stockage indisponible */
    }
  };
  if (loading && !data) return <Loading />;
  if (error || !data) return <ErrorBox message={error ?? 'Erreur'} onRetry={reload} />;
  return (
    <div>
      <PageTitle title={t("Projets")} subtitle={t("Des projets progressifs pour mettre en pratique : cahier des charges, étapes, contraintes et tests automatisés.")} />
      <MascotSays mood="coding" className="mb-4">
        {t("Choisis une piste, puis un projet : la plupart se réalisent dans plusieurs langages. Avance étape par étape !")}
      </MascotSays>
      {(() => {
        const pistes = Array.from(new Set(data.flatMap((p) => (p.track ? [p.track] : p.languages)))).sort((a, b) => Object.keys(LANG_META).indexOf(a) - Object.keys(LANG_META).indexOf(b));
        return (
          <div className="scrollbar-thin mb-6 flex gap-2 overflow-x-auto pb-1">
            {['tous', ...pistes].map((f) => (
              <button key={f} onClick={() => choisir(f)} className={clsx('chip shrink-0 cursor-pointer px-3 py-1.5 text-sm', filtre === f && 'bg-brand-500 text-white')}>
                {f === 'tous' ? `✨ ${t('Tous')}` : `${langMeta(f).icon} ${langMeta(f).name}`} <span className="opacity-70">· {f === 'tous' ? data.length : data.filter((p) => p.track === f || (!p.track && p.languages.includes(f))).length}</span>
              </button>
            ))}
          </div>
        );
      })()}
      {[1, 2, 3, 4, 5].map((lv) => {
        const list = data.filter((p) => p.level === lv && (filtre === 'tous' || p.track === filtre || (!p.track && p.languages.includes(filtre))));
        if (!list.length) return null;
        return (
          <section key={lv} className="mb-8">
            <h2 className="section-title mb-3">{levelName(lv)}</h2>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {list.map((p, i) => {
                const best = Math.max(0, ...p.progress.map((x) => x.stepsDone));
                return (
                  <motion.div key={p.slug} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }}>
                    <Link to={`/projets/${p.slug}`} className="card block h-full transition hover:-translate-y-0.5 hover:shadow-lg">
                      <div className="flex items-start justify-between gap-2">
                        <h3 className="text-lg font-black">{p.title}</h3>
                        {p.progress.some((x) => x.completed) && <span className="text-xl">🏁</span>}
                      </div>
                      <p className="muted mt-1 text-sm">{p.summary}</p>
                      {p.track && <div className="mt-2 text-xs font-black text-brand-500">{langMeta(p.track).icon} {t('Projet de la piste')} {langMeta(p.track).name}</div>}
                      <div className="mt-3 flex flex-wrap gap-1">
                        {p.languages.map((l) => {
                          const done = p.progress.find((x) => x.language === l)?.completed;
                          return (
                            <span key={l} className={`chip ${done ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300' : ''}`}>
                              {langMeta(l).icon} {langMeta(l).name}
                            </span>
                          );
                        })}
                      </div>
                      <ProgressBar value={best / p.steps} className="mt-3 h-2" />
                      <div className="muted mt-1 text-xs font-bold">{p.steps} {t('étapes')}</div>
                    </Link>
                  </motion.div>
                );
              })}
            </div>
          </section>
        );
      })}
      <AdCard placement="projets" />
    </div>
  );
}
