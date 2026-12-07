import { timingSafeEqual } from 'node:crypto';
import { prisma } from '../db.js';
import { config } from '../config.js';
import { getSettings, type Settings } from './settings.js';
import { extendPremium } from './plan.js';
import { newKey } from './stripe.js';
import { sendKofiKey, sendKofiThanks } from './mail.js';

/**
 * Ko-fi envoie un POST application/x-www-form-urlencoded avec un champ « data » (JSON) :
 * https://help.ko-fi.com/hc/en-us/articles/360004162298
 */
export interface KofiData {
  verification_token?: string;
  message_id?: string;
  kofi_transaction_id?: string;
  type?: string; // Donation | Subscription | Commission | Shop Order
  from_name?: string | null;
  message?: string | null;
  amount?: string;
  email?: string | null;
  currency?: string;
  is_subscription_payment?: boolean;
  is_first_subscription_payment?: boolean;
  tier_name?: string | null;
}

export const kofiConfigured = () => !!config.kofi.verificationToken;

export function kofiTokenValid(token: unknown) {
  const expected = Buffer.from(config.kofi.verificationToken);
  const got = Buffer.from(typeof token === 'string' ? token : '');
  return expected.length > 0 && got.length === expected.length && timingSafeEqual(got, expected);
}

/** Liens publics vers la page Ko-fi (adhésions et boutique). */
export function kofiLinks() {
  const base = config.kofi.url.replace(/\/+$/, '');
  if (!base) return null;
  return { page: base, tiers: `${base}/tiers`, shop: `${base}/shop` };
}

/**
 * Jours de Premium accordés pour un paiement Ko-fi, calculés sur la grille de la boutique
 * (par défaut 4,99 € = 30 j, 9,98 € = 60 j, 12,50 € = 90 j), quel que soit le type de paiement :
 * on prend d'abord les offres les plus avantageuses (12,50 € → 90 j…), puis le reste au prorata
 * du prix d'un mois. Ex. : 25 € → 180 j, 20 € → 90 + 30 + 15 = 135 j, 2,50 € → 15 j.
 * Abonnement : + `kofiSubscriptionGraceDays` (1 j) pour éviter une coupure entre deux mensualités.
 */
export function kofiDays(
  p: { type: string; amountCents: number; subscription: boolean },
  s: Pick<Settings, 'shopOffers' | 'kofiSubscriptionGraceDays' | 'kofiDonationsGivePremium'>,
) {
  if (p.amountCents <= 0) return 0;
  const subscription = p.subscription || p.type === 'Subscription';
  if (p.type === 'Donation' && !subscription && !s.kofiDonationsGivePremium) return 0;
  const month = s.shopOffers.find((o) => o.months === 1) ?? { priceCents: 499, days: 30 };
  // Offres de la meilleure à la moins bonne valeur (jours par centime)
  const offers = [...s.shopOffers].filter((o) => o.priceCents > 0).sort((a, b) => b.days / b.priceCents - a.days / a.priceCents || b.priceCents - a.priceCents);
  let rest = p.amountCents;
  let days = 0;
  for (const o of offers) {
    // Tolérance d'un centime (arrondis des moyens de paiement)
    const n = Math.floor((rest + 1) / o.priceCents);
    if (n > 0) {
      days += n * o.days;
      rest = Math.max(0, rest - n * o.priceCents);
    }
  }
  days += Math.floor((rest * month.days) / month.priceCents);
  if (days > 0 && subscription) days += s.kofiSubscriptionGraceDays;
  return days;
}

/**
 * Cherche le compte Codemori du payeur, sans deviner : `pseudo#1234` ou `@pseudo` dans le message
 * (ou le nom Ko-fi), un message réduit au seul pseudo, sinon la même adresse e-mail.
 */
export async function findKofiUser(d: Pick<KofiData, 'message' | 'from_name' | 'email'>) {
  const byName = (username: string, discriminator?: string) =>
    prisma.user.findFirst({ where: { username: { equals: username, mode: 'insensitive' }, ...(discriminator ? { discriminator } : {}) } });
  for (const text of [d.message ?? '', d.from_name ?? '']) {
    for (const m of text.matchAll(/([A-Za-z0-9_.-]{3,32})#(\d{4})/g)) {
      const u = await byName(m[1], m[2]);
      if (u) return u;
    }
    for (const m of text.matchAll(/(?:^|\s)@([A-Za-z0-9_.-]{3,32})/g)) {
      const u = await byName(m[1]);
      if (u) return u;
    }
    const alone = text.trim();
    if (/^[A-Za-z0-9_.-]{3,32}$/.test(alone)) {
      const u = await byName(alone);
      if (u) return u;
    }
  }
  const email = d.email?.trim().toLowerCase();
  if (email) return prisma.user.findFirst({ where: { email: { equals: email, mode: 'insensitive' } } });
  return null;
}

/** Traite un paiement Ko-fi (idempotent). */
export async function handleKofi(d: KofiData) {
  const transactionId = (d.kofi_transaction_id || d.message_id || '').trim();
  if (!transactionId) return { status: 'ignored' as const };
  const already = await prisma.kofiPayment.findUnique({ where: { transactionId } });
  if (already) return { status: 'duplicate' as const, payment: already };

  const s = await getSettings();
  const type = d.type ?? 'Donation';
  const amountCents = Math.round(parseFloat(String(d.amount ?? '0').replace(',', '.')) * 100) || 0;
  const days = kofiDays({ type, amountCents, subscription: !!d.is_subscription_payment }, s);
  const user = days > 0 ? await findKofiUser(d) : null;
  const base = {
    transactionId, type, amountCents, currency: (d.currency ?? 'EUR').toUpperCase(),
    email: d.email?.trim().toLowerCase() || null, fromName: d.from_name ?? null,
    message: d.message?.slice(0, 500) ?? null, tierName: d.tier_name ?? null, days,
  };

  // Réserver la transaction avant d'accorder quoi que ce soit (deux webhooks simultanés).
  let payment;
  try {
    payment = await prisma.kofiPayment.create({ data: { ...base, status: days > 0 ? 'processing' : 'thanks', userId: user?.id ?? null } });
  } catch {
    return { status: 'duplicate' as const };
  }
  if (days <= 0) return { status: 'thanks' as const, payment };

  const note = `Ko-fi : ${type === 'Subscription' || d.is_subscription_payment ? `abonnement${d.tier_name ? ` « ${d.tier_name} »` : ''}` : type === 'Shop Order' ? 'boutique' : 'don'} (${(amountCents / 100).toFixed(2)} ${base.currency})`;
  if (user) {
    await extendPremium(user.id, days, 'kofi', note);
    payment = await prisma.kofiPayment.update({ where: { id: payment.id }, data: { status: 'applied' } });
    sendKofiThanks(user.email, user.username, days).catch((e) => console.warn('[ko-fi] e-mail de remerciement non envoyé', e));
    return { status: 'applied' as const, payment };
  }

  // Compte introuvable : une clé à activer, envoyée à l'adresse du paiement.
  const key = await prisma.premiumCode.create({ data: { code: newKey(), days, maxUses: 1, offer: 'kofi', amountCents, purchaseRef: `kofi:${transactionId}`, note } });
  payment = await prisma.kofiPayment.update({ where: { id: payment.id }, data: { status: 'key', code: key.code } });
  if (base.email) sendKofiKey(base.email, key.code, days).catch((e) => console.warn('[ko-fi] e-mail de clé non envoyé', e));
  return { status: 'key' as const, payment };
}
