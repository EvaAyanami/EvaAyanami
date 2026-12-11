import { createHash } from 'node:crypto';
import type { FastifyInstance } from 'fastify';
import { prisma } from '../db.js';
import { requireUser } from '../lib/auth.js';
import type { Dictionary } from '../lib/content.js';

let cache: { at: number; body: string; etag: string } | null = null;

/** Dictionnaire complet (≈ 1 500 termes), mis en cache et servi avec un ETag. */
async function dictionaryJson() {
  if (cache && Date.now() - cache.at < 60_000) return cache;
  const row = await prisma.setting.findUnique({ where: { key: 'dictionary' } });
  const dict = (row?.value as unknown as Dictionary | undefined) ?? { categories: {}, entries: [] };
  const body = JSON.stringify(dict);
  cache = { at: Date.now(), body, etag: `"${createHash('sha1').update(body).digest('hex').slice(0, 16)}"` };
  return cache;
}

export default async function dictionaryRoutes(app: FastifyInstance) {
  app.get('/dictionary', async (req, reply) => {
    requireUser(req);
    const d = await dictionaryJson();
    reply.header('ETag', d.etag).header('Cache-Control', 'private, max-age=300');
    if (req.headers['if-none-match'] === d.etag) return reply.code(304).send();
    return reply.type('application/json; charset=utf-8').send(d.body);
  });
}
