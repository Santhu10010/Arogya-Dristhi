import 'dotenv/config';
import crypto from 'node:crypto';
import path from 'node:path';
import express, { type NextFunction, type Request, type Response } from 'express';
import { createServer as createViteServer } from 'vite';
import { loadAllModules, getModuleByKey } from './src/server/modelRegistry.js';
import { parseUploadedReport } from './src/server/reportParser.js';
import { runPrediction } from './src/server/predictionService.js';
import {
  isSupabaseConfigured,
  revokeAccessToken,
  signInWithEmailPassword,
  verifyAccessToken,
} from './src/server/authService.js';

const PORT = Number(process.env.PORT || 3000);
const HOST = process.env.HOST || '0.0.0.0';
const MAX_UPLOAD_MB = Number(process.env.HEALTHINTEL_MAX_UPLOAD_MB || 10);

function sendProblem(
  res: Response,
  status: number,
  code: string,
  title: string,
  detail: string,
  instance: string,
  requestId: string,
) {
  res
    .status(status)
    .type('application/problem+json')
    .json({
      type: `https://arogyadristhi.invalid/problems/${code.toLowerCase()}`,
      title,
      status,
      detail,
      instance,
      code,
      request_id: requestId,
    });
}

async function startServer() {
  const app = express();
  app.disable('x-powered-by');
  app.use(express.json({ limit: `${MAX_UPLOAD_MB + 2}mb` }));

  // Attach request ID header without logging sensitive bodies
  app.use((req: Request, res: Response, next: NextFunction) => {
    const reqId = (req.headers['x-request-id'] as string) || `req_${crypto.randomUUID().slice(0, 12)}`;
    res.locals.requestId = reqId;
    res.setHeader('X-Request-ID', reqId);
    next();
  });

  app.get('/api/health', (_req: Request, res: Response) => {
    res.json({ status: 'ok', auth_mode: isSupabaseConfigured() ? 'supabase' : 'local' });
  });

  app.get('/api/auth/config', (_req: Request, res: Response) => {
    res.json({ auth_mode: isSupabaseConfigured() ? 'supabase' : 'local' });
  });

  app.post('/api/auth/signin', async (req: Request, res: Response) => {
    const reqId = res.locals.requestId;
    try {
      const { email, password } = (req.body || {}) as { email?: string; password?: string };
      if (!email || !password) {
        return sendProblem(
          res,
          400,
          'MISSING_CREDENTIALS',
          'Sign-in failed',
          'Please enter both your email address and password.',
          req.path,
          reqId,
        );
      }
      const session = await signInWithEmailPassword(email, password);
      return res.json(session);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Sign-in failed.';
      return sendProblem(res, 401, 'AUTHENTICATION_FAILED', 'Sign-in failed', msg, req.path, reqId);
    }
  });

  app.get('/api/auth/session', async (req: Request, res: Response) => {
    const reqId = res.locals.requestId;
    const authHeader = req.headers.authorization || '';
    const token = authHeader.startsWith('Bearer ') ? authHeader.slice(7).trim() : '';
    if (!token) {
      return sendProblem(
        res,
        401,
        'UNAUTHORIZED',
        'Session missing',
        'No access token found. Please sign in again.',
        req.path,
        reqId,
      );
    }
    try {
      const user = await verifyAccessToken(token);
      if (!user) {
        return sendProblem(
          res,
          401,
          'SESSION_EXPIRED',
          'Session expired',
          'Your session has expired or token verification failed. Please sign in again.',
          req.path,
          reqId,
        );
      }
      return res.json({ user });
    } catch {
      return sendProblem(
        res,
        503,
        'SESSION_VERIFICATION_UNAVAILABLE',
        'Session verification error',
        'Temporary network or service error verifying your session. Please retry.',
        req.path,
        reqId,
      );
    }
  });

  app.post('/api/auth/signout', (req: Request, res: Response) => {
    const authHeader = req.headers.authorization || '';
    const token = authHeader.startsWith('Bearer ') ? authHeader.slice(7).trim() : '';
    revokeAccessToken(token);
    res.json({ ok: true });
  });

  // Require valid session for domain/model/prediction APIs
  async function requireSession(req: Request, res: Response, next: NextFunction) {
    const reqId = res.locals.requestId;
    const authHeader = req.headers.authorization || '';
    const token = authHeader.startsWith('Bearer ') ? authHeader.slice(7).trim() : '';
    if (!token) {
      return sendProblem(
        res,
        401,
        'UNAUTHORIZED',
        'Authentication required',
        'Sign in to access Arogya Dristhi learning modules.',
        req.path,
        reqId,
      );
    }
    try {
      const user = await verifyAccessToken(token);
      if (!user) {
        return sendProblem(
          res,
          401,
          'SESSION_EXPIRED',
          'Session expired',
          'Your session has expired. Please sign in again.',
          req.path,
          reqId,
        );
      }
      res.locals.user = user;
      return next();
    } catch {
      return sendProblem(
        res,
        503,
        'SESSION_VERIFICATION_UNAVAILABLE',
        'Session verification unavailable',
        'Unable to verify session. Please retry.',
        req.path,
        reqId,
      );
    }
  }

  app.get('/api/v1/domains', requireSession, (_req: Request, res: Response) => {
    const modules = loadAllModules();
    res.json({
      items: modules,
      max_upload_mb: MAX_UPLOAD_MB,
    });
  });

  app.get('/api/v1/domains/:domainKey', requireSession, (req: Request, res: Response) => {
    const reqId = res.locals.requestId;
    const domainKey = String(req.params.domainKey);
    const mod = getModuleByKey(domainKey);
    if (!mod) {
      return sendProblem(
        res,
        404,
        'DOMAIN_NOT_FOUND',
        'Domain not found',
        `Unknown domain '${domainKey}'.`,
        req.path,
        reqId,
      );
    }
    return res.json(mod);
  });

  app.post('/api/v1/domains/:domainKey/report-extractions', requireSession, (req: Request, res: Response) => {
    const reqId = res.locals.requestId;
    const domainKey = String(req.params.domainKey);
    const mod = getModuleByKey(domainKey);
    if (!mod) {
      return sendProblem(
        res,
        404,
        'DOMAIN_NOT_FOUND',
        'Domain not found',
        'Unknown health domain.',
        req.path,
        reqId,
      );
    }
    if (!mod.is_available) {
      return sendProblem(
        res,
        409,
        'DOMAIN_NOT_AVAILABLE',
        'Module unavailable',
        'Report extraction is only enabled for available prediction modules.',
        req.path,
        reqId,
      );
    }

    const { fileName, content } = (req.body || {}) as { fileName?: string; content?: string };
    if (!fileName || typeof content !== 'string') {
      return sendProblem(
        res,
        400,
        'MALFORMED_UPLOAD',
        'Malformed upload',
        'Provide a structured CSV or JSON file.',
        req.path,
        reqId,
      );
    }

    try {
      const parsed = parseUploadedReport(content, fileName, domainKey);
      return res.json(parsed);
    } catch (err) {
      const detail = err instanceof Error ? err.message : 'Report extraction failed.';
      return sendProblem(res, 422, 'EXTRACTION_FAILED', 'Report extraction failed', detail, req.path, reqId);
    }
  });

  app.post('/api/v1/domains/:domainKey/predictions', requireSession, (req: Request, res: Response) => {
    const reqId = res.locals.requestId;
    const domainKey = String(req.params.domainKey);
    const mod = getModuleByKey(domainKey);
    if (!mod) {
      return sendProblem(
        res,
        404,
        'DOMAIN_NOT_FOUND',
        'Domain not found',
        'Unknown health domain.',
        req.path,
        reqId,
      );
    }
    if (!mod.is_available) {
      return sendProblem(
        res,
        409,
        'MODEL_UNAVAILABLE',
        'Prediction unavailable',
        'This module is currently in progress or in review and does not provide personal estimates.',
        req.path,
        reqId,
      );
    }

    const { inputs } = (req.body || {}) as { inputs?: Record<string, unknown> };
    if (!inputs || typeof inputs !== 'object') {
      return sendProblem(
        res,
        400,
        'MALFORMED_BODY',
        'Malformed request body',
        'Expected an inputs object.',
        req.path,
        reqId,
      );
    }

    try {
      const result = runPrediction(domainKey, inputs);
      return res.json(result);
    } catch (err) {
      const detail = err instanceof Error ? err.message : 'Prediction failed.';
      return sendProblem(res, 422, 'INPUT_VALIDATION_FAILED', 'Prediction failed', detail, req.path, reqId);
    }
  });

  if (process.env.NODE_ENV === 'production') {
    const distDir = path.resolve(process.cwd(), 'dist');
    app.use(express.static(distDir));
    app.get('*', (_req: Request, res: Response) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  } else {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  }

  app.listen(PORT, HOST, () => {
    console.log(`Arogya Dristhi server listening on http://${HOST}:${PORT}`);
  });
}

startServer().catch((err) => {
  console.error('Failed to start Arogya Dristhi server:', err);
  process.exit(1);
});
